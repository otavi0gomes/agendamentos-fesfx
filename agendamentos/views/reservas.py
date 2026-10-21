"""Página "Reservas" (endereço /): lista, card "Hoje", nova reserva, editar, excluir e desfazer"""

from datetime import datetime, timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from ..config import horarios_em_uso, regras
from ..dias import em_andamento, horario_passou, motivo_ambiente_bloqueado, motivo_fechado, proximo_dia_aberto
from ..forms import AgendamentoForm
from ..models import Agendamento, Ambiente, HistoricoReserva, Horario, InteresseHorario, Segmento
from ..permissoes import pode_agendar, pode_alterar, pode_excluir
from ..services import avisos, historico
from ..usuarios import nome_exibicao
from ..utils import requisicao_ajax

from .comum import _aplicar_filtros, _criar, _escopo, _paginar, _parse_data, _voltar_seguro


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
    fechado = motivo_fechado(hoje) or motivo_ambiente_bloqueado(hoje, ambiente)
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
            # Livres cuja aula já começou (só acontece com o bloqueio no início desligado)
            'em_andamento': {h.pk for h in mostrar if em_andamento(h, agora.time())},
        })
    return {'fechado': None, 'turnos': turnos}


PARAMETROS_DA_LISTA = ('busca', 'data_filtro', 'turno_filtro', 'ambiente_filtro', 'segmento_filtro', 'filtrar', 'todos', 'page')


def _card_de_hoje(request):
    """Ambiente do card (o padrão das Configurações, ou o escolhido na lista) e a situação de hoje"""
    ambientes = list(Ambiente.objects.filter(ativo=True))
    escolhido = request.GET.get('ambiente_hoje', '')
    ambiente = (next((a for a in ambientes if str(a.pk) == escolhido), None)
                or next((a for a in ambientes if a.codigo == regras().ambiente_padrao), None)
                or (ambientes[0] if ambientes else None))
    # A troca de ambiente mantém só os filtros e a página da lista. O resto (novo=1, repetir=...)
    # abriria a janela de nova reserva de novo a cada troca.
    manter = [(chave, valor) for chave, valor in request.GET.items() if chave in PARAMETROS_DA_LISTA]
    endereco = request.path + ('?' + urlencode(manter + [('ambiente_hoje', ambiente.pk)]) if ambiente else '')
    hoje = timezone.localdate()
    # Turnos em que a pessoa já pediu "Avise-me se liberar"
    avisos = set(InteresseHorario.objects.filter(usuario=request.user, data=hoje, ambiente=ambiente)
                 .values_list('turno', flat=True)) if ambiente else set()
    return {'ambiente': ambiente, 'ambientes': ambientes, 'manter': manter, 'endereco': endereco, 'avisos': avisos,
            'data': hoje, **situacao_do_dia(ambiente)}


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
    # ?parcial=1: a página Reservas pede só o conteúdo da janela de edição
    parcial = request.GET.get('parcial') == '1'
    if agendamento.ja_passou:
        if parcial:
            return JsonResponse({'erro': 'Agendamentos que já aconteceram não podem ser editados.'}, status=409)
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
            if parcial:
                return JsonResponse({'ok': True})
            return redirect(voltar)
        # Os erros aparecem junto dos campos; aqui só um aviso geral no topo (na janela, ele vem nela)
        if not parcial:
            messages.error(request, 'Não foi possível salvar. Confira os campos destacados.')

    contexto = {
        'form': form, 'agendamento': agendamento, 'resumo': resumo, 'voltar': voltar,
        'historico': agendamento.historico.all()[:20],
    }
    if parcial:
        resposta = render(request, 'agendamentos/partials/editar_janela.html', contexto,
                          status=400 if request.method == 'POST' else 200)
        resposta['X-Janela-Editar'] = '1'
        return resposta
    return render(request, 'agendamentos/editar.html', contexto)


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
