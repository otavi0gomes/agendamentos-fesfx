from datetime import datetime, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Count, Q
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from ..config import horarios_em_uso, regras
from ..dias import dias_fechados_js, dias_sem_aula, horario_passou, motivo_fechado, proximo_dia_aberto
from ..forms import AgendamentoForm
from ..models import Agendamento, Ambiente, HistoricoReserva, Horario, Segmento
from ..permissoes import pode_agendar, pode_alterar, pode_criar_recorrencia, pode_excluir, pode_ver_todos
from ..services import avisos, historico
from ..services.recorrencia import criar_agendamentos
from ..usuarios import nome_exibicao
from ..utils import normalizar_texto, requisicao_ajax


def _escopo(request):
    """Agendamentos visíveis: os do próprio usuário ou, para a coordenação, os de todos.

    ?todos=1 mostra todos e ?todos=0 só os próprios. Sem o parâmetro, o
    superusuário começa vendo todos e a coordenação começa vendo os seus.
    """
    escolha = request.GET.get('todos')
    if escolha in ('0', '1'):
        ver_todos = escolha == '1'
    else:
        ver_todos = request.user.is_superuser
    ver_todos = ver_todos and pode_ver_todos(request.user)
    queryset = Agendamento.objects.com_relacionados()
    if not ver_todos:
        queryset = queryset.filter(usuario=request.user)
    return queryset, ver_todos


def _paginar(request, queryset, por_pagina=10):
    return Paginator(queryset, por_pagina).get_page(request.GET.get('page'))


def _proxima_semana(data):
    """Mesmo dia da semana, depois de hoje, num dia em que a escola abre"""
    hoje = timezone.localdate()
    while data <= hoje:
        data += timedelta(days=7)
    for _ in range(10):
        if not motivo_fechado(data):
            return data
        data += timedelta(days=7)
    return data


def _dados_para_repetir(original):
    return {
        'data': _proxima_semana(original.data),
        'ambiente': original.ambiente_id,
        'horario': original.horario_id,
        'turma': original.turma_id,
        'aula': original.aula,
    }


def _horarios_extras_da_serie(original):
    """Os outros horários do mesmo dia, quando a reserva foi feita com "+ Adicionar horário" """
    if not original.serie:
        return []
    return list(Agendamento.objects.filter(serie=original.serie, data=original.data)
                .exclude(pk=original.pk).order_by('horario__inicio').values_list('horario_id', flat=True))


def _parse_data(valor):
    try:
        return datetime.strptime(valor, '%Y-%m-%d').date()
    except (TypeError, ValueError):
        return None


def _aplicar_filtros(request, queryset):
    filtros = {
        'busca': request.GET.get('busca', '').strip(),
        'data': request.GET.get('data_filtro', '').strip(),
        'turno': request.GET.get('turno_filtro', '').strip(),
        'ambiente': request.GET.get('ambiente_filtro', '').strip(),
        'segmento': request.GET.get('segmento_filtro', '').strip(),
    }

    if filtros['busca']:
        termo = normalizar_texto(filtros['busca'])
        ambientes = [a.pk for a in Ambiente.objects.all() if termo in normalizar_texto(a.nome)]
        turnos = [valor for valor, rotulo in Horario.TURNO_CHOICES if termo in normalizar_texto(rotulo)]
        queryset = queryset.filter(
            Q(turma__nome__icontains=filtros['busca'])
            | Q(turma__segmento__nome__icontains=filtros['busca'])
            | Q(aula__icontains=filtros['busca'])
            | Q(professor__icontains=filtros['busca'])
            | Q(ambiente__in=ambientes)
            | Q(horario__turno__in=turnos)
        )

    if filtros['data']:
        data = _parse_data(filtros['data'])
        if data:
            queryset = queryset.filter(data=data)
        else:
            messages.warning(request, 'Data de filtro inválida.')
            filtros['data'] = ''

    if filtros['turno'] in dict(Horario.TURNO_CHOICES):
        queryset = queryset.filter(horario__turno=filtros['turno'])
    else:
        filtros['turno'] = ''

    if filtros['ambiente'] and Ambiente.objects.filter(codigo=filtros['ambiente']).exists():
        queryset = queryset.filter(ambiente__codigo=filtros['ambiente'])
    else:
        filtros['ambiente'] = ''

    if filtros['segmento'].isdigit():
        queryset = queryset.filter(turma__segmento_id=filtros['segmento'])
    else:
        filtros['segmento'] = ''

    return queryset, filtros




def _criar(request, form, destino='home'):
    """Processa o formulário de nova reserva. Devolve um redirect (para destino), ou None para reexibir o formulário."""
    if not pode_agendar(request.user):
        messages.error(request, 'Sua conta ainda não foi liberada para agendar. Fale com a coordenação.')
        return redirect(destino)

    if not form.is_valid():
        # Os erros aparecem dentro do modal, junto dos campos
        return None

    dados = form.cleaned_data
    if dados['recorrencia'] != Agendamento.NENHUMA and not pode_criar_recorrencia(request.user):
        messages.error(request, 'Somente administradores podem criar agendamentos recorrentes.')
        return redirect(destino)

    # O administrador pode reservar em nome de outro professor
    dono = dados.get('para') or request.user
    resultado = criar_agendamentos(dados, dono, ignorar_conflitos=dados.get('ignorar_conflitos'))
    if resultado.bloqueado_por_conflito:
        # Os conflitos são listados dentro do modal; com várias reservas, dá para pular os ocupados
        form.conflitos = resultado.conflitos
        form.pode_pular_conflitos = dados['quantidade'] > 1 or len(dados['horarios']) > 1
        return None

    em_nome = f' em nome de {nome_exibicao(dono)}' if dono.pk != request.user.pk else ''
    historico.registrar(resultado.criados, HistoricoReserva.CRIADA, request.user,
                        f'Em nome de {nome_exibicao(dono)}' if em_nome else '')
    if len(resultado.criados) == 1:
        messages.success(request, f'Agendamento criado com sucesso{em_nome}!')
    elif resultado.criados:
        msg = f'{len(resultado.criados)} agendamentos criados{em_nome}.'
        if resultado.conflitos:
            msg += f' {len(resultado.conflitos)} horário(s) já ocupado(s) foram pulados.'
        messages.success(request, msg)
    else:
        messages.warning(request, 'Nenhum horário livre: nada foi criado.')
    if dono.pk != request.user.pk:
        avisos.avisar_criacao(dono, resultado.criados, request.user)
    else:
        avisos.avisar_serie(request.user, resultado.criados)
    return redirect(destino)


# Card "Hoje no ambiente" da página Reservas
POUCOS_OCUPADOS = 2      # até quantos horários ocupados no turno ainda mostra todos os livres
ALGUNS_LIVRES = 3        # quantos livres mostra quando o turno já está mais cheio


def situacao_do_dia(ambiente, agora=None):
    """Como está o dia de hoje no ambiente, turno por turno.

    Devolve {'fechado': motivo ou None, 'turnos': [...]}. Cada turno traz 'situacao':
    'livres' (até 2 ocupados: todos os livres), 'alguns' (mais de 2: alguns livres),
    'cheio' (nenhum livre) ou 'encerrado' (os horários do turno já passaram hoje).
    """
    agora = agora or timezone.localtime()
    hoje = agora.date()
    fechado = motivo_fechado(hoje)
    if fechado or ambiente is None:
        return {'fechado': fechado, 'turnos': []}

    ocupados = set(Agendamento.objects.filter(data=hoje, ambiente=ambiente).values_list('horario_id', flat=True))
    bloquear = regras().horario_bloqueia_ao_iniciar
    nomes = dict(Horario.TURNO_CHOICES)
    grupos = {}
    for horario in horarios_em_uso():
        grupos.setdefault(horario.turno, []).append(horario)

    turnos = []
    for codigo, _nome in Horario.TURNO_CHOICES:
        horarios = grupos.get(codigo)
        if not horarios:
            continue  # turno sem horários (ex.: noite desligada)
        ocupados_turno = sum(1 for h in horarios if h.pk in ocupados)
        por_vir = [h for h in horarios if not horario_passou(h, agora.time(), bloquear)]
        livres = [h for h in por_vir if h.pk not in ocupados]
        if not por_vir:
            situacao = 'encerrado'
        elif not livres:
            situacao = 'cheio'
        else:
            situacao = 'livres' if ocupados_turno <= POUCOS_OCUPADOS else 'alguns'
        mostrar = livres if situacao == 'livres' else livres[:ALGUNS_LIVRES]
        turnos.append({
            'codigo': codigo, 'nome': nomes[codigo], 'situacao': situacao,
            'livres': mostrar, 'mais_livres': len(livres) - len(mostrar),
            'ocupados': ocupados_turno, 'total': len(horarios),
        })
    return {'fechado': None, 'turnos': turnos}


def _card_de_hoje(request):
    """Ambiente do card (o padrão das Configurações, ou o escolhido na lista) e a situação de hoje"""
    ambientes = list(Ambiente.objects.filter(ativo=True))
    escolhido = request.GET.get('ambiente_hoje', '')
    ambiente = (next((a for a in ambientes if str(a.pk) == escolhido), None)
                or next((a for a in ambientes if a.codigo == regras().ambiente_padrao), None)
                or (ambientes[0] if ambientes else None))
    # A troca de ambiente mantém os filtros e a página da lista
    manter = [(chave, valor) for chave, valor in request.GET.items() if chave != 'ambiente_hoje']
    return {'ambiente': ambiente, 'ambientes': ambientes, 'manter': manter,
            'data': timezone.localdate(), **situacao_do_dia(ambiente)}


@login_required
def home_agendamento(request):
    """Página "Reservas" (endereço /): próximos agendamentos, filtros e criação de reserva"""
    # A nova reserva já começa hoje (ou no próximo dia aberto, se hoje for domingo)
    form = AgendamentoForm(request.POST or None, usuario=request.user,
                           initial={'data': proximo_dia_aberto(timezone.localdate())})
    abrir_modal = False

    if request.method == 'POST':
        resposta = _criar(request, form)
        if resposta:
            return resposta
        abrir_modal = True
    elif request.GET.get('repetir', '').isdigit():
        # "Repetir": a mesma reserva (ambiente, turma, aula e horários) na próxima semana
        original = Agendamento.objects.filter(pk=request.GET['repetir']).select_related('horario').first()
        if original and pode_alterar(request.user, original):
            form = AgendamentoForm(initial=_dados_para_repetir(original), usuario=request.user)
            form.extras_iniciais = _horarios_extras_da_serie(original)
            abrir_modal = pode_agendar(request.user)
            messages.info(request, 'Reserva repetida para a próxima semana. Confira a data e confirme.')
    elif request.GET.get('novo') == '1':
        # Atalho vindo da grade de disponibilidade, já com data/ambiente/horário escolhidos
        inicial = {'data': _parse_data(request.GET.get('data')) or timezone.localdate()}
        horario = Horario.objects.filter(pk=request.GET.get('horario') or 0).first()
        if horario:
            inicial['horario'] = horario
        ambiente = Ambiente.objects.filter(pk=request.GET.get('ambiente') or 0).first()
        if ambiente:
            inicial['ambiente'] = ambiente
        form = AgendamentoForm(initial=inicial, usuario=request.user)
        abrir_modal = pode_agendar(request.user)

    base, ver_todos = _escopo(request)
    if request.GET.get('filtrar') == '1' and not any(
        request.GET.get(c, '').strip() for c in ('busca', 'data_filtro', 'turno_filtro', 'ambiente_filtro', 'segmento_filtro')
    ):
        messages.warning(request, 'Preencha ao menos um campo para filtrar.')

    agendamentos, filtros = _aplicar_filtros(request, base)
    filtros_ativos = any(filtros.values())
    # Sem filtro mostra só o que ainda vai acontecer; com filtro busca também no histórico
    if not filtros_ativos:
        agendamentos = agendamentos.futuros()

    hoje = timezone.localdate()
    futuros = base.futuros()
    # Os três números do resumo saem de uma consulta só
    totais = futuros.aggregate(
        total_futuros=Count('pk'),
        total_hoje=Count('pk', filter=Q(data=hoje)),
        total_semana=Count('pk', filter=Q(data__lte=hoje + timedelta(days=7))),
    )
    contexto = {
        'form': form,
        'abrir_modal': abrir_modal,
        'conflitos': getattr(form, 'conflitos', []),
        'pode_pular_conflitos': getattr(form, 'pode_pular_conflitos', False),
        'agendamentos': _paginar(request, agendamentos),
        'proximos': futuros.filter(data__lte=hoje + timedelta(days=1))[:5],
        'ultima_reserva': (Agendamento.objects.filter(usuario=request.user).com_relacionados()
                           .order_by('-criado_em', '-pk').first() if pode_agendar(request.user) else None),
        **totais,
        'filtros': filtros,
        'filtros_ativos': filtros_ativos,
        'ver_todos': ver_todos,
        'ambientes': Ambiente.objects.all(),
        'segmentos': Segmento.objects.all(),
        'turnos': Horario.TURNO_CHOICES,
        'card_hoje': _card_de_hoje(request),
    }
    return render(request, 'agendamentos/home.html', contexto)


@login_required
def historico_alteracoes(request):
    """Todas as alterações de reservas, para a coordenação e o administrador"""
    if not pode_ver_todos(request.user):
        raise PermissionDenied('Só a coordenação e o administrador veem o histórico de alterações.')
    linhas = HistoricoReserva.objects.select_related('agendamento')
    acao = request.GET.get('acao', '')
    if acao in dict(HistoricoReserva.ACOES):
        linhas = linhas.filter(acao=acao)
    else:
        acao = ''
    busca = request.GET.get('busca', '').strip()
    if busca:
        linhas = linhas.filter(Q(reserva__icontains=busca) | Q(autor_nome__icontains=busca) | Q(detalhes__icontains=busca))
    return render(request, 'agendamentos/historico_alteracoes.html', {
        'pagina': _paginar(request, linhas, por_pagina=30),
        'acoes': HistoricoReserva.ACOES, 'acao': acao, 'busca': busca,
    })


# ----- Desfazer exclusão -----

SESSAO_DESFAZER = 'desfazer_exclusao'
MINUTOS_PARA_DESFAZER = 10
_CAMPOS_RESERVA = ('data', 'ambiente_id', 'horario_id', 'turma_id', 'aula', 'professor', 'usuario_id', 'recorrencia')


def _guardar_para_desfazer(request, agendamentos):
    """Guarda na sessão o que foi excluído, para o botão "Desfazer" recriar por alguns minutos"""
    itens = []
    for a in agendamentos:
        item = {campo: getattr(a, campo) for campo in _CAMPOS_RESERVA}
        item['data'] = a.data.isoformat()
        item['serie'] = str(a.serie) if a.serie else None
        itens.append(item)
    request.session[SESSAO_DESFAZER] = {
        'expira': (timezone.now() + timedelta(minutes=MINUTOS_PARA_DESFAZER)).isoformat(),
        'itens': itens,
    }


def _voltar_seguro(request, padrao):
    voltar = request.POST.get('voltar') or request.META.get('HTTP_REFERER', '')
    if voltar and url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return voltar
    return reverse(padrao)


@login_required
@require_POST
def desfazer_exclusao(request):
    guardado = request.session.pop(SESSAO_DESFAZER, None)
    if not guardado or timezone.now() > datetime.fromisoformat(guardado['expira']):
        messages.warning(request, 'Não dá mais para desfazer: o prazo de alguns minutos acabou.')
        return redirect(_voltar_seguro(request, 'home'))

    agora = timezone.localtime()
    restaurados, perdidos = [], 0
    for item in guardado['itens']:
        dados = dict(item, data=datetime.strptime(item['data'], '%Y-%m-%d').date())
        ocupado = Agendamento.objects.filter(
            data=dados['data'], ambiente_id=dados['ambiente_id'], horario_id=dados['horario_id'],
        ).exists()
        horario = Horario.objects.filter(pk=dados['horario_id']).first()
        passou = horario is None or dados['data'] < agora.date() or (
            dados['data'] == agora.date() and horario_passou(horario, agora.time()))
        if ocupado or passou:
            perdidos += 1
            continue
        try:
            restaurados.append(Agendamento.objects.create(**dados))
        except IntegrityError:
            perdidos += 1  # alguém reservou o mesmo horário agora há pouco

    if restaurados:
        historico.registrar(Agendamento.objects.com_relacionados().filter(pk__in=[a.pk for a in restaurados]),
                            HistoricoReserva.RESTAURADA, request.user, 'Exclusão desfeita')
        texto = 'Reserva restaurada.' if len(restaurados) == 1 else f'{len(restaurados)} reservas restauradas.'
        if perdidos:
            texto += f' {perdidos} não puderam voltar: o horário foi ocupado por outra pessoa ou já passou.'
        messages.success(request, texto)
        avisos.avisar_restauracao(restaurados, request.user)
    else:
        messages.warning(request, 'Não foi possível desfazer: o horário foi ocupado por outra pessoa ou já passou.')
    return redirect(_voltar_seguro(request, 'home'))


@login_required
def editar_agendamento(request, pk):
    agendamento = get_object_or_404(Agendamento.objects.com_relacionados(), pk=pk)
    if not pode_alterar(request.user, agendamento):
        raise PermissionDenied('Você não tem permissão para editar esta reserva.')
    if agendamento.ja_passou:
        messages.warning(request, 'Agendamentos que já aconteceram não podem ser editados.')
        return redirect('historico')

    # Resumo guardado antes da validação, que altera a instância com os dados enviados
    resumo = {
        'data': agendamento.data,
        'horario': str(agendamento.horario),
        'ambiente': agendamento.ambiente.nome,
        'professor': agendamento.professor,
    }
    # De onde a pessoa veio (ex.: a grade de disponibilidade), para voltar depois de salvar
    voltar = request.GET.get('voltar', '')
    if not url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        voltar = reverse('home')

    antes = avisos.descrever(agendamento)
    retrato_antes = historico.retrato(agendamento)
    dono_antes = agendamento.usuario
    form = AgendamentoForm(request.POST or None, instance=agendamento, usuario=request.user)
    if request.method == 'POST':
        if form.is_valid():
            salvo = form.save(commit=False)
            novo_dono = form.cleaned_data.get('para')
            if novo_dono and novo_dono != dono_antes:
                # O administrador passou a reserva para outro professor
                salvo.usuario = novo_dono
                salvo.professor = nome_exibicao(novo_dono)
            salvo.save()
            salvo = Agendamento.objects.com_relacionados().get(pk=salvo.pk)
            mudancas = historico.diferencas(retrato_antes, historico.retrato(salvo))
            transferida = novo_dono and novo_dono != dono_antes
            if mudancas or transferida:
                historico.registrar([salvo], HistoricoReserva.TRANSFERIDA if transferida else HistoricoReserva.ALTERADA,
                                    request.user, mudancas)
            if novo_dono and novo_dono != dono_antes:
                avisos.avisar_transferencia(dono_antes, salvo, request.user)
                avisos.avisar_criacao(novo_dono, [salvo], request.user)
            else:
                avisos.avisar_alteracao(salvo.usuario, antes, salvo, request.user)
            messages.success(request, 'Agendamento atualizado.')
            return redirect(voltar)
        # Os erros aparecem junto dos campos; aqui só um aviso geral no topo
        messages.error(request, 'Não foi possível salvar. Confira os campos destacados.')

    return render(request, 'agendamentos/editar.html', {
        'form': form, 'agendamento': agendamento, 'resumo': resumo, 'voltar': voltar,
        'historico': agendamento.historico.all()[:20],
    })


@login_required
def deletar_agendamento(request, pk):
    agendamento = get_object_or_404(Agendamento.objects.com_relacionados(), pk=pk)
    if not pode_alterar(request.user, agendamento):
        raise PermissionDenied('Você não tem permissão para excluir esta reserva.')
    if not pode_excluir(request.user, agendamento):
        raise PermissionDenied('Reservas que já aconteceram fazem parte do histórico e só a coordenação pode excluí-las.')

    restantes_serie = Agendamento.objects.none()
    if agendamento.serie:
        # A série nunca leva junto o que já aconteceu: só a reserva escolhida e as futuras
        restantes_serie = Agendamento.objects.com_relacionados().filter(
            serie=agendamento.serie, data__gte=agendamento.data,
        ).futuros() | Agendamento.objects.com_relacionados().filter(pk=agendamento.pk)

    if request.method == 'POST':
        if request.POST.get('serie') == '1' and agendamento.serie:
            excluidos = list(restantes_serie.distinct())
            mensagem = f'{len(excluidos)} agendamento(s) da série excluídos.'
        else:
            excluidos = [agendamento]
            mensagem = 'Agendamento excluído.'
        _guardar_para_desfazer(request, excluidos)
        historico.registrar(excluidos, HistoricoReserva.EXCLUIDA, request.user,
                            'Série a partir desta data' if len(excluidos) > 1 else '')
        Agendamento.objects.filter(pk__in=[a.pk for a in excluidos]).delete()
        avisos.avisar_exclusao(excluidos, request.user)
        if requisicao_ajax(request):
            return JsonResponse({'status': 'success', 'message': mensagem})
        # A mensagem traz o botão "Desfazer" (ver partials/mensagens.html)
        messages.success(request, mensagem, extra_tags='desfazer')
        return redirect(_voltar_seguro(request, 'home'))

    return render(request, 'agendamentos/confirmar_exclusao.html', {
        'agendamento': agendamento,
        'total_serie': restantes_serie.distinct().count(),
    })


@login_required
def historico_agendamentos(request):
    base, ver_todos = _escopo(request)
    agendamentos = base.passados().order_by('-data', '-horario__inicio')
    return render(request, 'agendamentos/historico.html', {
        'agendamentos': _paginar(request, agendamentos, 15),
        'ver_todos': ver_todos,
    })


@login_required
def calendario(request):
    """Calendário mensal. A página já vem com o mês exibido; os outros meses
    são buscados em api_calendario conforme a pessoa navega."""
    # O "+ Reservar" de cada dia abre a janela de nova reserva aqui mesmo; depois de salvar, volta ao mês
    hoje = timezone.localdate()
    form = AgendamentoForm(request.POST or None, usuario=request.user, initial={'data': proximo_dia_aberto(hoje)})
    abrir_modal = False
    if request.method == 'POST':
        resposta = _criar(request, form, destino=request.get_full_path())
        if resposta:
            return resposta
        abrir_modal = True

    base, ver_todos = _escopo(request)
    mes = _parse_mes(request.GET.get('mes')) or hoje.replace(day=1)
    pode_reservar = pode_agendar(request.user)
    return render(request, 'agendamentos/calendario.html', {
        'agendamentos_dados': {
            'mes': mes.strftime('%Y-%m'), 'dias': _dias_do_mes(base, mes), 'fechados': dias_fechados_js(),
            'sem_aula': _sem_aula_do_mes(mes),
            # Para o botão "+ Reservar": de hoje até o limite de antecedência da pessoa
            'reservar': {'hoje': hoje.isoformat(),
                         'ate': form.limite_data.isoformat() if form.limite_data else None} if pode_reservar else None,
        },
        **base.aggregate(total_geral=Count('pk'), total_hoje=Count('pk', filter=Q(data=hoje))),
        'ver_todos': ver_todos,
        'form': form,
        'abrir_modal': abrir_modal,
        'conflitos': getattr(form, 'conflitos', []),
        'pode_pular_conflitos': getattr(form, 'pode_pular_conflitos', False),
    })


@login_required
@require_GET
def api_calendario(request):
    """Reservas de um mês (?mes=AAAA-MM), no mesmo escopo Meus/Todos da página"""
    mes = _parse_mes(request.GET.get('mes'))
    if not mes:
        return JsonResponse({'erro': 'Mês inválido. Use AAAA-MM.'}, status=400)
    base, _ = _escopo(request)
    return JsonResponse({'mes': mes.strftime('%Y-%m'), 'dias': _dias_do_mes(base, mes), 'sem_aula': _sem_aula_do_mes(mes)})


def _parse_mes(valor):
    try:
        return datetime.strptime(valor, '%Y-%m').date()
    except (TypeError, ValueError):
        return None


def _ambiente_preferido(usuario, ambientes):
    """O ambiente que a pessoa mais reserva (ou o padrão), para a grade do celular já abrir nele"""
    ativos = {a.pk for a in ambientes}
    mais_usado = (Agendamento.objects.filter(usuario=usuario, ambiente__in=ativos)
                  .values('ambiente').annotate(n=Count('pk')).order_by('-n').first())
    if mais_usado:
        return mais_usado['ambiente']
    return next((a.pk for a in ambientes if a.codigo == regras().ambiente_padrao), None)


def _sem_aula_do_mes(mes):
    """Feriados e recessos do mês, {AAAA-MM-DD: descrição}"""
    proximo = (mes + timedelta(days=32)).replace(day=1)
    return {d.isoformat(): texto for d, texto in dias_sem_aula(mes, proximo - timedelta(days=1)).items()}


def _dias_do_mes(base, mes):
    proximo = (mes + timedelta(days=32)).replace(day=1)
    dias = {}
    for agendamento in base.filter(data__gte=mes, data__lt=proximo):
        dias.setdefault(agendamento.data.isoformat(), []).append({
            'horario': str(agendamento.horario),
            'turma': agendamento.turma.nome,
            'aula': agendamento.aula,
            'turno': agendamento.get_turno_display(),
            'ambiente': agendamento.ambiente.nome,
            'professor': agendamento.professor,
        })
    return dias


@login_required
def disponibilidade(request):
    """Página "Agenda" (endereço /disponibilidade/): grade do dia com todos os ambientes e horários"""
    data = _parse_data(request.GET.get('data')) or timezone.localdate()

    # A janela de nova reserva abre aqui mesmo ao clicar em "Livre"; depois de salvar, volta para esta grade
    form = AgendamentoForm(request.POST or None, usuario=request.user, initial={'data': data})
    abrir_modal = False
    if request.method == 'POST':
        resposta = _criar(request, form, destino=request.get_full_path())
        if resposta:
            return resposta
        abrir_modal = True

    grade = montar_grade(request, data)
    return render(request, 'agendamentos/disponibilidade.html', {
        **grade,
        'form': form,
        'abrir_modal': abrir_modal,
        'conflitos': getattr(form, 'conflitos', []),
        'pode_pular_conflitos': getattr(form, 'pode_pular_conflitos', False),
        'ambiente_preferido': _ambiente_preferido(request.user, grade['todos_ambientes']),
    })


def montar_grade(request, data, so_ocupacao=False):
    """Linhas (horários) × colunas (ambientes) de um dia, para a Agenda e para a Agenda pública.

    so_ocupacao=True (página sem login): cada célula diz só se está ocupada. Os dados da
    reserva (turma, aula, professor) nem são carregados, então não há como aparecerem.
    """
    todos_ambientes = list(Ambiente.objects.filter(ativo=True))
    horarios = list(horarios_em_uso())

    # No celular a grade com todos os ambientes não cabe: dá para ver um ambiente só
    escolhido = request.GET.get('ambiente', '')
    ambiente_escolhido = next((a for a in todos_ambientes if str(a.pk) == escolhido), None)
    ambientes = [ambiente_escolhido] if ambiente_escolhido else todos_ambientes

    reservas = Agendamento.objects.filter(data=data, ambiente__in=ambientes)
    if so_ocupacao:
        ocupados = {par: True for par in reservas.values_list('ambiente_id', 'horario_id')}
    else:
        ocupados = {(a.ambiente_id, a.horario_id): a for a in reservas.select_related('usuario')}
    agora = timezone.localtime()
    bloquear = regras().horario_bloqueia_ao_iniciar
    linhas = []
    for horario in horarios:
        encerrado = data < agora.date() or (data == agora.date() and horario_passou(horario, agora.time(), bloquear))
        celulas = []
        for amb in ambientes:
            ocupado = ocupados.get((amb.pk, horario.pk))
            celulas.append({'ambiente': amb, 'ocupado': bool(ocupado),
                            'agendamento': None if so_ocupacao else ocupado})
        linhas.append({'horario': horario, 'encerrado': encerrado, 'celulas': celulas})

    return {
        'data': data,
        'anterior': data - timedelta(days=1),
        'proximo': data + timedelta(days=1),
        'ambientes': ambientes,
        'todos_ambientes': todos_ambientes,
        'ambiente_escolhido': ambiente_escolhido,
        'linhas': linhas,
        'turnos': dict(Horario.TURNO_CHOICES),
        'fechado': motivo_fechado(data),
    }


@login_required
@require_GET
def api_horarios_ocupados(request):
    """IDs dos horários já reservados num ambiente e data (usado pelo formulário)"""
    data = _parse_data(request.GET.get('data'))
    if not data or not request.GET.get('ambiente', '').isdigit():
        return JsonResponse({'ocupados': []})
    ocupados = Agendamento.objects.filter(data=data, ambiente_id=request.GET['ambiente'])
    ignorar = request.GET.get('ignorar', '')
    if ignorar.isdigit():
        ocupados = ocupados.exclude(pk=ignorar)
    return JsonResponse({'ocupados': list(ocupados.values_list('horario_id', flat=True))})
