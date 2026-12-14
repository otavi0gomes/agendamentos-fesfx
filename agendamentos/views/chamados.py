"""Chamados das salas de aula (ver docs/REGRAS.md, "Chamados das salas de aula").

- /s/CODIGO/: formulário aberto pelo QR de cada sala, com ou sem login;
- /chamados/: a lista (a equipe e o administrador atendem; a coordenação só vê; o professor vê os seus);
- Configurações → Salas de aula: o cadastro das salas, o QR de cada uma e a folha com todas as placas.
"""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_POST

from ..forms_chamados import ChamadoForm, NovasSalasForm, RegistrarAtendimentoForm, SalaForm
from ..models import Agendamento, Chamado, EventoSeguranca, HistoricoChamado, RedeBloqueada, SalaDeAula, Segmento, ordem_natural, turma_unica_da_sala, turmas_das_salas
from ..permissoes import pode_atender_chamados, pode_ver_chamados
from ..services import chamados as servico
from ..services import pedidos as pedidos_servico
from ..services import seguranca
from ..services import sla
from ..usuarios import nome_exibicao
from ..utils import exibir_erros_formulario, plural, requisicao_ajax
from .usuarios import superusuario_obrigatorio

TAMANHO_TEXTO = 2000


# ----- Formulário pelo QR da sala (sem login) -----

def _tipos_em_aberto(sala):
    """Os tipos dos chamados abertos da sala, para o aviso do formulário (sem quem abriu nem o texto)"""
    tipos = dict(Chamado.TIPOS)
    contagem = (sala.chamados.filter(situacao__in=Chamado.EM_ABERTO)
                .values('tipo').annotate(total=Count('pk')).order_by('tipo'))
    return [(tipos.get(item['tipo'], item['tipo']), item['total']) for item in contagem]


def abrir_chamado(request, codigo):
    sala = SalaDeAula.objects.filter(codigo=codigo).first()
    if sala is None:
        return render(request, 'agendamentos/chamados/qr_indisponivel.html', {'motivo': 'desconhecido'}, status=404)
    if not sala.ativa:
        return render(request, 'agendamentos/chamados/qr_indisponivel.html', {'motivo': 'desativada', 'sala': sala})

    logado = request.user.is_authenticated
    inicial = {'professor': request.user.get_full_name() or request.user.first_name} if logado else {}
    form = ChamadoForm(request.POST or None, initial=inicial)
    recusa = None
    if request.method == 'POST':
        if form.robo:
            # Robô: responde como se tivesse dado certo, sem gravar nada
            return render(request, 'agendamentos/chamados/enviado.html', {'sala': sala, 'chamado': None})
        rede = servico.rede_embaralhada(request)
        recusa = servico.motivo_para_recusar(rede)
        if recusa is None and form.is_valid():
            with transaction.atomic():
                chamado = form.save(commit=False)
                chamado.sala = sala
                chamado.turma = turma_unica_da_sala(sala)
                chamado.rede = rede
                chamado.aberto_por = request.user if logado else None
                chamado.save()
                HistoricoChamado.objects.create(chamado=chamado, autor=chamado.aberto_por,
                                                situacao=Chamado.ABERTO, texto='Chamado aberto pelo QR da sala.')
                servico.avisar_novo(chamado)
            return render(request, 'agendamentos/chamados/enviado.html', {'sala': sala, 'chamado': chamado})
    return render(request, 'agendamentos/chamados/abrir.html', {
        'sala': sala, 'form': form, 'recusa': recusa, 'em_aberto': _tipos_em_aberto(sala),
    })


# ----- Lista e atendimento -----

FILTROS_SITUACAO = {
    'abertos': ('Em aberto', Chamado.EM_ABERTO),
    'resolvidos': ('Resolvidos', (Chamado.RESOLVIDO,)),
    'fechados': ('Fechados sem resolver', (Chamado.FECHADO,)),
    'todos': ('Todos', None),
}

# Indicadores do topo do Painel (11/12/2026): clicar num número mostra só aqueles chamados (?estado=...)
ESTADOS_DO_PAINEL = ('aberto', 'atendimento', 'aguardando', 'atrasados', 'impedem', 'hoje')


def _pode_ver(usuario, chamado):
    return pode_ver_chamados(usuario) or bool(chamado.aberto_por_id and chamado.aberto_por_id == usuario.id)


@login_required
def lista_chamados(request):
    """Professor: os chamados que abriu com login. Quem vê todos vai para o Painel de controle."""
    if pode_ver_chamados(request.user):
        destino = reverse('painel_controle')
        return redirect(f'{destino}?{request.GET.urlencode()}' if request.GET else destino)
    return render(request, 'agendamentos/chamados/lista.html', _contexto_da_lista(request, ver_todos=False))


@login_required
def painel_controle(request):
    """Painel de controle: os chamados das salas, com resumo e atualização automática (painel_controle.js).

    Com o cabeçalho X-Painel-Parcial, devolve só o resumo e a tabela, que o script troca na página a
    cada 20 segundos (cabeçalho, e não parâmetro, para os links da paginação não o levarem junto).
    """
    if not pode_ver_chamados(request.user):
        raise PermissionDenied('O Painel de controle é da equipe de Tecnologia Educacional e da coordenação.')
    contexto = _contexto_da_lista(request, ver_todos=True)
    contexto['resumo'] = _resumo()
    contexto['agora'] = timezone.localtime()
    # Embaixo da lista: os resolvidos hoje (de toda a equipe) e, com a fila vazia, quando chegou o último chamado
    contexto['resolvidos_hoje_painel'] = list(_filtrar_pelo_estado(
        Chamado.objects.select_related('sala__segmento', 'responsavel'), 'hoje').order_by('-concluido_em')[:10])
    contexto['ultimo_chamado'] = Chamado.objects.select_related('sala__segmento').order_by('-aberto_em').first()
    # Reservas para aprovação (do professor depois do prazo): um card acima dos chamados; a página própria responde
    pedidos_servico.expirar_vencidos()
    contexto['pedidos'] = list(pedidos_servico.pendentes())
    contexto['pode_aprovar'] = pedidos_servico.pode_aprovar(request.user)
    if request.headers.get('X-Painel-Parcial'):
        contexto['parcial'] = True
        return render(request, 'agendamentos/chamados/painel_parcial.html', contexto)
    return render(request, 'agendamentos/chamados/painel_controle.html', contexto)


# Registrar atendimento: quantos equipamentos aparecem antes do "Mostrar mais" (até o Amplificador de Áudio)
EQUIPAMENTOS_A_VISTA = 6


@login_required
def registrar_atendimento(request):
    """Atendimento presencial já feito (como a planilha antiga de suporte): o chamado nasce resolvido, com o horário
    informado, sem avisos por e-mail ou push. Equipe de Tecnologia Educacional e administrador."""
    if not pode_atender_chamados(request.user):
        raise PermissionDenied('Só a equipe de Tecnologia Educacional registra atendimentos.')
    from ..sugestoes_chamados import professores_sugeridos, sugestoes
    administrador = request.user.is_superuser
    form = RegistrarAtendimentoForm(request.POST or None, administrador=administrador, initial=_inicial_registrar(request))
    if request.method == 'POST' and form.is_valid():
        dados, eu = form.cleaned_data, request.user
        quando = dados['quando']
        with transaction.atomic():
            # Prazos no próprio horário: atendido na hora, conta como no prazo no relatório
            chamado = Chamado.objects.create(
                sala=dados['sala'], turma=dados.get('turma'), tipo=dados['tipo'], descricao=dados['descricao'], professor=dados['professor'],
                impede_aula=False, aberto_por=eu, situacao=Chamado.RESOLVIDO, responsavel=eu, solucao=dados['solucao'],
                incidente=dados.get('incidente', ''), prazo_assumir=quando, prazo_resolver=quando,
                assumido_em=quando, concluido_em=quando)
            Chamado.objects.filter(pk=chamado.pk).update(aberto_em=quando)
            _mudar(chamado, eu, Chamado.ABERTO, f'Atendimento presencial registrado por {nome_exibicao(eu)}.')
            _mudar(chamado, eu, Chamado.RESOLVIDO, dados['solucao'])
            chamado.historico.update(quando=quando)  # o histórico também no horário do atendimento
        messages.success(request, f'Atendimento registrado: chamado nº {chamado.pk} ({dados["sala"].nome_com_segmento}, resolvido).')
        if request.POST.get('outro'):
            # O próximo já vem com a mesma data e hora (quem lança vários do mesmo período de uma vez)
            return redirect(f"{reverse('registrar_atendimento')}?quando={timezone.localtime(quando):%Y-%m-%dT%H:%M}")
        return redirect('detalhe_chamado', pk=chamado.pk)
    # Os equipamentos a partir de "Interface de áudio" ficam atrás de "Mostrar mais", a não ser que um deles já esteja escolhido
    extras = [valor for valor, _ in Chamado.TIPOS_ATUAIS[EQUIPAMENTOS_A_VISTA:]]
    return render(request, 'agendamentos/chamados/registrar_atendimento.html', {
        'form': form, 'sugestoes': sugestoes(), 'professores_sugeridos': professores_sugeridos(),
        'equipamentos_a_vista': EQUIPAMENTOS_A_VISTA,
        'mostrar_todos_equipamentos': str(form['tipo'].value() or '') in extras,
        **_resolvidos_hoje(request.user),
    })


def _resolvidos_hoje(usuario, limite=10):
    """Ao lado do Registrar atendimento: os chamados que a pessoa concluiu hoje (os lançados aqui e os do QR),
    para conferir o que já entrou. Intervalo de horário, e não __date, para não depender do fuso no MySQL."""
    from datetime import datetime, time, timedelta
    inicio = timezone.make_aware(datetime.combine(timezone.localdate(), time.min))
    hoje = Chamado.objects.filter(
        responsavel=usuario, situacao__in=(Chamado.RESOLVIDO, Chamado.FECHADO),
        concluido_em__gte=inicio, concluido_em__lt=inicio + timedelta(days=1))
    return {
        'resolvidos_hoje': list(hoje.select_related('sala__segmento').order_by('-concluido_em')[:limite]),
        'total_resolvidos_hoje': hoje.count(),
    }


def _inicial_registrar(request):
    """Sala (vindo do QR da sala) e data e hora (vindo do "Registrar e lançar outro") pelo endereço"""
    from datetime import datetime
    inicial = {}
    sala = request.GET.get('sala', '')
    if sala.isdigit():
        inicial['sala'] = SalaDeAula.objects.filter(pk=int(sala), ativa=True).values_list('pk', flat=True).first()
    try:
        inicial['quando'] = timezone.make_aware(datetime.strptime(request.GET.get('quando', ''), '%Y-%m-%dT%H:%M'))
    except ValueError:
        pass
    return {chave: valor for chave, valor in inicial.items() if valor}


@login_required
def reservas_para_aprovacao(request):
    """Reservas para aprovação: as do professor depois do prazo, que a Tecnologia Educacional ou o
    administrador aprova ou recusa (a coordenação vê, sem os botões)"""
    if not pode_ver_chamados(request.user):
        raise PermissionDenied('As reservas para aprovação são da equipe de Tecnologia Educacional e da coordenação.')
    pedidos_servico.expirar_vencidos()
    return render(request, 'agendamentos/chamados/reservas_aprovacao.html', {
        'pedidos': list(pedidos_servico.pendentes()),
        'pode_aprovar': pedidos_servico.pode_aprovar(request.user),
    })


@login_required
@require_POST
def responder_pedido(request, pk):
    """Aprovar ou recusar um pedido de reserva (Tecnologia Educacional e administrador)"""
    if not pedidos_servico.pode_aprovar(request.user):
        raise PermissionDenied('Só a equipe de Tecnologia Educacional responde os pedidos de reserva.')
    pedido = Agendamento.objects.com_relacionados().filter(pk=pk, aguardando_aprovacao=True).first()
    if pedido is None:
        messages.info(request, 'Esse pedido já foi respondido (ou a aula já acabou).')
        return redirect(_voltar_do_pedido(request))
    if request.POST.get('acao') == 'aprovar':
        pedidos_servico.aprovar(pedido, request.user)
        messages.success(request, f'Reserva de {pedido.professor} aprovada.')
    elif request.POST.get('acao') == 'recusar':
        motivo = ' '.join(request.POST.get('motivo', '').split())[:300]
        pedidos_servico.recusar(pedido, request.user, motivo)
        messages.success(request, f'Pedido de {pedido.professor} recusado. O horário ficou livre.')
    return redirect(_voltar_do_pedido(request))


def _voltar_do_pedido(request):
    """Respondido na Agenda, volta para a mesma Agenda; senão, para a página Reservas para aprovação"""
    from django.utils.http import url_has_allowed_host_and_scheme
    voltar = request.POST.get('voltar', '')
    if voltar and url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return voltar
    return reverse('reservas_para_aprovacao')


@login_required
def api_chamados_novos(request):
    """Para o aviso em todas as páginas (chamados_alerta.js): quantos estão em aberto e os que chegaram
    depois do maior número que o navegador já viu (?desde=N). Sem ?desde, só os números."""
    from django.db.models import Max
    from django.http import JsonResponse
    if not pode_ver_chamados(request.user):
        raise PermissionDenied('Só quem acompanha os chamados.')
    _verificar_atrasos_de_vez_em_quando()
    _expirar_pedidos_de_vez_em_quando()
    desde = request.GET.get('desde', '')
    em_aberto = Chamado.objects.filter(situacao__in=Chamado.EM_ABERTO)
    novos = []
    if desde.isdigit():
        novos = [{'numero': c.pk, 'aviso': c.resumo_curto, 'urgente': c.impede_aula}
                 for c in em_aberto.filter(pk__gt=int(desde)).select_related('sala__segmento').order_by('pk')[:5]]
    # Reservas para aprovação: contam no número do botão "Painel" e tocam o som, para quem responde
    pedidos = {'pedidos': 0, 'maior_pedido': 0, 'pedidos_novos': []}
    if pedidos_servico.pode_aprovar(request.user):
        esperando = Agendamento.objects.filter(aguardando_aprovacao=True)
        desde_pedido = request.GET.get('desde_pedido', '')
        pedidos = {
            'pedidos': esperando.count(),
            'maior_pedido': esperando.aggregate(maior=Max('pk'))['maior'] or 0,
            'pedidos_novos': [{'numero': p.pk, 'aviso': _aviso_do_pedido(p)} for p in (
                esperando.filter(pk__gt=int(desde_pedido)).com_relacionados().order_by('pk')[:5]
                if desde_pedido.isdigit() else [])],
        }
    atrasados = [{'numero': c.pk, 'aviso': c.resumo_curto}
                 for c in Chamado.objects.filter(sla.filtro_atrasados()).select_related('sala__segmento').order_by('pk')[:10]]
    return JsonResponse({
        'em_aberto': em_aberto.count(),
        'maior': Chamado.objects.aggregate(maior=Max('pk'))['maior'] or 0,
        'novos': novos,
        'atrasados': atrasados,
        **pedidos,
    })


def _aviso_do_pedido(pedido):
    """Texto curto da notificação: 'Ana Ribeiro · Anfiteatro · 04/12 13:00'"""
    return f'{pedido.professor} · {pedido.ambiente.nome} · {pedido.data:%d/%m} {pedido.horario.inicio:%H:%M}'


def _verificar_atrasos_de_vez_em_quando():
    """Com alguém da equipe com o sistema aberto, o aviso de atraso (e-mail e push) não espera a tarefa
    de hora em hora: roda no máximo a cada 2 minutos para o site todo."""
    from django.core.cache import cache
    try:
        if cache.add('verificar-atrasos', 1, 120):
            servico.avisar_atrasos()
    except Exception:  # noqa: BLE001 - o aviso de atraso não pode derrubar a consulta
        import logging
        logging.getLogger(__name__).exception('Falha ao verificar os chamados atrasados')


def _expirar_pedidos_de_vez_em_quando():
    """Pedido cuja aula acabou sai do número do menu sem esperar alguém abrir o Painel (no máximo a cada 2 minutos)"""
    from django.core.cache import cache
    try:
        if cache.add('expirar-pedidos', 1, 120):
            pedidos_servico.expirar_vencidos()
    except Exception:  # noqa: BLE001 - não pode derrubar a consulta
        import logging
        logging.getLogger(__name__).exception('Falha ao tirar os pedidos de reserva vencidos')


def _resumo():
    """Os números do topo do painel"""
    em_aberto = Chamado.objects.filter(situacao__in=Chamado.EM_ABERTO)
    return {
        'abertos': em_aberto.filter(situacao=Chamado.ABERTO).count(),
        'atendimento': em_aberto.filter(situacao=Chamado.EM_ATENDIMENTO).count(),
        'aguardando': em_aberto.filter(situacao=Chamado.AGUARDANDO).count(),
        'atrasados': Chamado.objects.filter(sla.filtro_atrasados()).count(),
        'impedem': em_aberto.filter(impede_aula=True).count(),
        'resolvidos_hoje': _filtrar_pelo_estado(Chamado.objects.all(), 'hoje').count(),
    }


def _contexto_da_lista(request, ver_todos):
    chamados = Chamado.objects.select_related('sala__segmento', 'responsavel', 'aberto_por')
    if not ver_todos:
        chamados = chamados.filter(aberto_por=request.user)
    filtro = request.GET.get('situacao', 'abertos')
    if filtro not in FILTROS_SITUACAO:
        filtro = 'abertos'
    situacoes = FILTROS_SITUACAO[filtro][1]
    if situacoes:
        chamados = chamados.filter(situacao__in=situacoes)
    sala_filtro = request.GET.get('sala', '')
    if sala_filtro.isdigit():
        chamados = chamados.filter(sala_id=int(sala_filtro))
    segmento_filtro = request.GET.get('segmento', '')
    if segmento_filtro.isdigit():
        chamados = chamados.filter(sala__segmento_id=int(segmento_filtro))
    tipo_filtro = request.GET.get('tipo', '')
    if tipo_filtro in dict(Chamado.TIPOS):
        chamados = chamados.filter(tipo=tipo_filtro)
    # Filtro do tipo de incidente: só o administrador (é ele quem classifica)
    incidente_filtro = request.GET.get('incidente', '') if request.user.is_superuser else ''
    if incidente_filtro in dict(Chamado.INCIDENTES):
        chamados = chamados.filter(incidente=incidente_filtro)
    estado_filtro = request.GET.get('estado', '') if ver_todos else ''
    if estado_filtro in ESTADOS_DO_PAINEL:
        chamados = _filtrar_pelo_estado(chamados, estado_filtro)
    else:
        estado_filtro = ''
    if filtro == 'abertos':
        chamados = sla.ordenar_pelo_prazo(chamados)
    else:
        chamados = chamados.order_by('-aberto_em')
    pagina = Paginator(chamados, 50).get_page(request.GET.get('page'))
    salas = sorted(SalaDeAula.objects.select_related('segmento'), key=_ordem_da_sala) if ver_todos else []
    # Só os segmentos que têm alguma sala (sem salas ligadas a segmento, o filtro não aparece)
    segmentos = list(Segmento.objects.filter(salas__isnull=False).distinct()) if ver_todos else []
    return {
        'pagina': pagina, 'ver_todos': ver_todos, 'filtro': filtro,
        'filtros': [(chave, rotulo) for chave, (rotulo, _) in FILTROS_SITUACAO.items()],
        'salas': salas, 'sala_filtro': sala_filtro, 'tipos': _tipos_do_filtro(), 'tipo_filtro': tipo_filtro,
        'segmentos': segmentos, 'segmento_filtro': segmento_filtro,
        'incidentes': Chamado.INCIDENTES if ver_todos and request.user.is_superuser else [],
        'incidente_filtro': incidente_filtro, 'estado_filtro': estado_filtro,
        # Algum filtro diferente do padrão ("Em aberto", sem sala, tipo...): aparece o ✕ para limpar
        'filtro_ativo': bool(filtro != 'abertos' or sala_filtro or segmento_filtro or tipo_filtro or incidente_filtro
                             or estado_filtro),
    }


def _inicio_de_hoje():
    """Meia-noite de hoje (intervalo de horário, e não __date, para não depender do fuso no MySQL)"""
    from datetime import datetime, time
    return timezone.make_aware(datetime.combine(timezone.localdate(), time.min))


def _filtrar_pelo_estado(chamados, estado):
    """O número do topo que foi clicado: só os chamados que ele conta (o mesmo critério de _resumo)"""
    from datetime import timedelta
    if estado == 'aberto':
        return chamados.filter(situacao=Chamado.ABERTO)
    if estado == 'atendimento':
        return chamados.filter(situacao=Chamado.EM_ATENDIMENTO)
    if estado == 'aguardando':
        return chamados.filter(situacao=Chamado.AGUARDANDO)
    if estado == 'atrasados':
        return chamados.filter(sla.filtro_atrasados())
    if estado == 'impedem':
        return chamados.filter(situacao__in=Chamado.EM_ABERTO, impede_aula=True)
    inicio = _inicio_de_hoje()
    return chamados.filter(situacao=Chamado.RESOLVIDO, concluido_em__gte=inicio, concluido_em__lt=inicio + timedelta(days=1))


def _tipos_do_filtro():
    """O filtro "Tipo": a lista atual e, se ainda houver chamado com algum tipo antigo (Computador, Som...), ele também"""
    antigos = dict(Chamado.TIPOS_ANTIGOS)
    usados = set(Chamado.objects.filter(tipo__in=antigos).values_list('tipo', flat=True).distinct())
    return Chamado.TIPOS_ATUAIS + [(codigo, rotulo) for codigo, rotulo in Chamado.TIPOS_ANTIGOS if codigo in usados]


def _mudar(chamado, autor, situacao, texto):
    HistoricoChamado.objects.create(chamado=chamado, autor=autor, situacao=situacao or '', texto=texto)


@login_required
def detalhe_chamado(request, pk):
    chamado = get_object_or_404(Chamado.objects.select_related('sala__segmento', 'responsavel', 'aberto_por'), pk=pk)
    if not _pode_ver(request.user, chamado):
        raise PermissionDenied('Você não pode ver este chamado.')
    atende = pode_atender_chamados(request.user)
    if request.method == 'POST':
        if not atende:
            raise PermissionDenied('Só a equipe de Tecnologia Educacional atende os chamados.')
        erro = _atender(request, chamado, request.POST.get('acao', ''), request.POST.get('texto', '').strip())
        if requisicao_ajax(request):
            # Ações direto na lista do Painel (painel_controle.js): o aviso vai na resposta, não fica para a próxima página
            avisos = [str(m) for m in messages.get_messages(request)]
            return JsonResponse({'ok': not erro, 'erro': erro or '', 'mensagem': avisos[-1] if avisos else ''},
                                status=400 if erro else 200)
        if erro:
            messages.error(request, erro)
        return redirect('detalhe_chamado', pk=chamado.pk)
    return render(request, 'agendamentos/chamados/detalhe.html', {
        'chamado': chamado, 'atende': atende, 'incidentes': Chamado.INCIDENTES,
        # Equipamento: a lista atual e, num chamado antigo, o tipo dele (Computador, Som...)
        'tipos': Chamado.TIPOS_ATUAIS + [(c, r) for c, r in Chamado.TIPOS_ANTIGOS if c == chamado.tipo],
        'historico': chamado.historico.select_related('autor'),
        'nome_turma': chamado.turma.nome if chamado.turma_id else turmas_das_salas(
            [(chamado.sala_id, timezone.localtime(chamado.aberto_em).year)]).get(
            (chamado.sala_id, timezone.localtime(chamado.aberto_em).year), ''),
    })


def _atender(request, chamado, acao, texto):
    """Aplica a ação da equipe; devolve o texto do erro ou None"""
    eu = request.user
    texto = texto[:TAMANHO_TEXTO]
    agora = timezone.now()
    campos = ['situacao', 'responsavel', 'assumido_em', 'pausado_em', 'prazo_assumir', 'prazo_resolver']
    with transaction.atomic():
        if acao == 'assumir':
            if not chamado.em_aberto or chamado.responsavel_id == eu.id:
                return 'Este chamado não pode ser assumido agora.'
            sla.descontar_pausa(chamado, agora)
            chamado.situacao, chamado.responsavel = Chamado.EM_ATENDIMENTO, eu
            chamado.assumido_em = chamado.assumido_em or agora
            chamado.save(update_fields=campos)
            _mudar(chamado, eu, Chamado.EM_ATENDIMENTO, f'Assumido por {nome_exibicao(eu)}.')
            messages.success(request, f'Você assumiu o chamado nº {chamado.pk}.')
        elif acao == 'devolver':
            # Desfaz o "Assumir" (Ctrl+Z no Painel): volta para a fila, sem responsável
            if chamado.situacao != Chamado.EM_ATENDIMENTO or chamado.responsavel_id != eu.id:
                return 'Só quem assumiu devolve o chamado para a fila.'
            chamado.situacao, chamado.responsavel, chamado.assumido_em = Chamado.ABERTO, None, None
            chamado.save(update_fields=campos)
            _mudar(chamado, eu, Chamado.ABERTO, f'Devolvido para a fila por {nome_exibicao(eu)}.')
            messages.success(request, f'Chamado nº {chamado.pk} voltou para a fila.')
        elif acao == 'aguardar':
            if not chamado.em_aberto or chamado.situacao == Chamado.AGUARDANDO:
                return 'Este chamado não pode ficar aguardando agora.'
            if not texto:
                return 'Conte o que o chamado está aguardando.'
            chamado.situacao, chamado.pausado_em = Chamado.AGUARDANDO, agora
            chamado.responsavel = chamado.responsavel or eu
            chamado.assumido_em = chamado.assumido_em or agora
            chamado.save(update_fields=campos)
            _mudar(chamado, eu, Chamado.AGUARDANDO, texto)
            messages.success(request, f'Chamado nº {chamado.pk} aguardando: o prazo ficou parado.')
        elif acao == 'retomar':
            if chamado.situacao != Chamado.AGUARDANDO:
                return 'Este chamado não está aguardando.'
            sla.descontar_pausa(chamado, agora)
            chamado.situacao = Chamado.EM_ATENDIMENTO
            chamado.save(update_fields=campos)
            _mudar(chamado, eu, Chamado.EM_ATENDIMENTO, texto or 'Atendimento retomado.')
            messages.success(request, f'Chamado nº {chamado.pk} retomado: o prazo voltou a contar.')
        elif acao in ('resolver', 'fechar'):
            if not chamado.em_aberto:
                return 'Este chamado já foi concluído.'
            if not texto:
                return 'Escreva a solução.' if acao == 'resolver' else 'Escreva o motivo de fechar sem resolver.'
            sla.descontar_pausa(chamado, agora)
            chamado.situacao = Chamado.RESOLVIDO if acao == 'resolver' else Chamado.FECHADO
            chamado.solucao, chamado.concluido_em = texto, agora
            chamado.responsavel = chamado.responsavel or eu
            chamado.assumido_em = chamado.assumido_em or agora
            chamado.save(update_fields=campos + ['solucao', 'concluido_em'])
            _mudar(chamado, eu, chamado.situacao, texto)
            servico.avisar_conclusao(chamado)
            messages.success(request, f'Chamado nº {chamado.pk} {"resolvido" if acao == "resolver" else "fechado"}.')
        elif acao == 'tipo':
            # Equipamento (o "Tipo de problema" escolhido pelo professor): só o administrador corrige
            if not eu.is_superuser:
                return 'Só o administrador troca o tipo de problema.'
            tipo = request.POST.get('tipo', '')
            if tipo not in dict(Chamado.TIPOS_ATUAIS) and tipo != chamado.tipo:
                return 'Escolha um tipo de problema da lista.'
            if tipo != chamado.tipo:
                antes = chamado.get_tipo_display()
                chamado.tipo = tipo
                chamado.save(update_fields=['tipo'])
                _mudar(chamado, eu, '', f'Tipo de problema: {antes} → {chamado.get_tipo_display()}.')
            messages.success(request, f'Chamado nº {chamado.pk}: tipo de problema {chamado.get_tipo_display()}.')
        elif acao == 'incidente':
            # Tipo de incidente (Usuário, Técnico, Manutenção): só o administrador, depois de aberto, em qualquer situação
            if not eu.is_superuser:
                return 'Só o administrador classifica o tipo de incidente.'
            incidente = request.POST.get('incidente', '')
            if incidente not in dict(Chamado.INCIDENTES):
                return 'Escolha Usuário, Técnico ou Manutenção.'
            if incidente != chamado.incidente:
                chamado.incidente = incidente
                chamado.save(update_fields=['incidente'])
                _mudar(chamado, eu, '', f'Tipo de incidente: {chamado.get_incidente_display()}.')
            messages.success(request, f'Chamado nº {chamado.pk}: tipo de incidente {chamado.get_incidente_display()}.')
        elif acao == 'reabrir':
            if chamado.em_aberto:
                return 'Este chamado já está em aberto.'
            chamado.situacao, chamado.concluido_em, chamado.pausado_em = Chamado.ABERTO, None, None
            # Novo prazo para resolver, contado da reabertura
            chamado.prazo_resolver = sla.prazo_resolver(agora, chamado.impede_aula)
            chamado.save(update_fields=campos + ['concluido_em'])
            _mudar(chamado, eu, Chamado.ABERTO, texto or 'Chamado reaberto.')
            messages.success(request, f'Chamado nº {chamado.pk} reaberto.')
        elif acao == 'recado':
            if not texto:
                return 'Escreva o recado.'
            _mudar(chamado, eu, '', texto)
            messages.success(request, 'Recado anotado.')
        else:
            return 'Ação desconhecida.'
    return None


@superusuario_obrigatorio
def excluir_chamado(request, pk):
    """Só o administrador: para chamados de brincadeira ou spam. Pode bloquear a rede junto."""
    chamado = get_object_or_404(Chamado.objects.select_related('sala__segmento'), pk=pk)
    if request.method == 'POST':
        motivo = ' '.join(request.POST.get('motivo', '').split())[:300]
        if not motivo:
            messages.error(request, 'Diga o motivo de excluir o chamado.')
            return redirect('detalhe_chamado', pk=chamado.pk)
        bloquear = request.POST.get('bloquear') == '1' and bool(chamado.rede)
        numero, sala = chamado.pk, chamado.sala.nome_com_segmento
        detalhe = f'Chamado nº {numero} ({sala}) excluído. Motivo: {motivo}'
        with transaction.atomic():
            if bloquear:
                RedeBloqueada.objects.get_or_create(rede=chamado.rede, defaults={
                    'motivo': f'Chamado nº {numero} ({sala})', 'bloqueada_por': request.user,
                })
                detalhe += '; rede bloqueada'
            chamado.delete()
        seguranca.registrar(request, EventoSeguranca.CHAMADO, alvo=sala, detalhe=detalhe)
        messages.success(request, detalhe + '.')
        return redirect('painel_controle')
    return render(request, 'agendamentos/chamados/excluir.html', {'chamado': chamado})


# ----- Configurações → Salas de aula (administrador) -----

def _svg_qr(endereco):
    import segno
    qr = segno.make(endereco, error='m')
    svg = qr.svg_inline(scale=10, border=2, svgclass='qr-porta', lineclass=None, omitsize=True, dark='#102646')
    # O SVG é gerado aqui pelo segno, sem nenhum dado digitado: pode ir sem escape
    return mark_safe(svg)  # nosec


def _endereco_da_sala(request, sala):
    caminho = reverse('abrir_chamado', args=[sala.codigo])
    return f'{settings.SITE_URL}{caminho}' if settings.SITE_URL else request.build_absolute_uri(caminho)


def _ordem_da_sala(sala):
    """Pelo segmento (na ordem da escola; sem segmento no fim) e, dentro dele, em ordem natural (Sala 2 antes da 10)"""
    segmento = sala.segmento
    return (segmento is None, segmento.ordem if segmento else 0, segmento.nome if segmento else '', ordem_natural(sala.nome))


@superusuario_obrigatorio
def lista_salas(request, pk=None):
    editando = get_object_or_404(SalaDeAula, pk=pk) if pk else None
    form = SalaForm(request.POST or None, instance=editando) if editando else NovasSalasForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            if editando:
                form.save()
                messages.success(request, f'{editando.nome}: salvo. O QR continua o mesmo.')
            else:
                segmento = form.cleaned_data.get('segmento')
                # O mesmo nome pode existir em outro segmento (cada prédio tem a sua numeração)
                existentes = {nome.lower() for nome in SalaDeAula.objects.filter(
                    segmento=segmento).values_list('nome', flat=True)}
                nomes = form.cleaned_data['nomes']
                novas = [nome for nome in nomes if nome.lower() not in existentes]
                for nome in novas:
                    SalaDeAula.objects.create(nome=nome, segmento=segmento)
                texto = f'{plural(len(novas), "sala criada", "salas criadas")}.'
                if len(nomes) > len(novas):
                    texto += f' {plural(len(nomes) - len(novas), "nome já existia", "nomes já existiam")}.'
                messages.success(request, texto)
            return redirect('lista_salas')
        exibir_erros_formulario(request, form)
    salas = SalaDeAula.objects.select_related('segmento').annotate(
        abertos=Count('chamados', filter=Q(chamados__situacao__in=Chamado.EM_ABERTO)),
    )
    # Ativas primeiro, agrupadas pelo segmento (na ordem da escola; sem segmento no fim) e em ordem natural
    salas = sorted(salas, key=lambda s: (not s.ativa,) + _ordem_da_sala(s))
    return render(request, 'agendamentos/chamados/salas.html', {
        'form': form, 'editando': editando, 'salas': salas,
        'redes': RedeBloqueada.objects.select_related('bloqueada_por'),
    })


@superusuario_obrigatorio
@require_POST
def alternar_sala(request, pk):
    sala = get_object_or_404(SalaDeAula, pk=pk)
    sala.ativa = not sala.ativa
    sala.save(update_fields=['ativa'])
    if sala.ativa:
        messages.success(request, f'{sala.nome} voltou a receber chamados.')
    else:
        messages.warning(request, f'{sala.nome} desativada: o QR dela avisa que a sala não recebe chamados. '
                                  'Os chamados que já existem continuam.')
    return redirect('lista_salas')


@superusuario_obrigatorio
@require_POST
def novo_qr_sala(request, pk):
    sala = get_object_or_404(SalaDeAula, pk=pk)
    sala.novo_codigo()
    messages.warning(request, f'Novo QR para {sala.nome}: a placa antiga parou de funcionar. Imprima e cole a nova.')
    return redirect('qr_sala', pk=sala.pk)


COPIAS_DE_ADESIVO = (1, 2, 4, 8)
ADESIVOS_POR_FOLHA = 2  # A4 em retrato, um embaixo do outro


def _contexto_das_placas(request, placas, uma=None):
    """Placa (A4, uma por página) ou adesivo (2 por folha A4 em retrato, com linha de corte; ?formato=adesivo).
    No adesivo, ?copias= repete cada sala (1, 2, 4 ou 8), para colar em mais de um lugar."""
    formato = 'adesivo' if request.GET.get('formato') == 'adesivo' else 'placa'
    copias = int(request.GET.get('copias', '1')) if request.GET.get('copias', '1') in {str(c) for c in COPIAS_DE_ADESIVO} else 1
    adesivos = [placa for placa in placas for _ in range(copias)] if formato == 'adesivo' else []
    return {
        'placas': placas, 'uma': uma, 'endereco': placas[0][1] if placas else '',
        'formato': formato, 'copias': copias, 'opcoes_copias': COPIAS_DE_ADESIVO, 'adesivos': adesivos,
        'folhas': (len(adesivos) + ADESIVOS_POR_FOLHA - 1) // ADESIVOS_POR_FOLHA,
    }


def _responder_placas(request, placas, uma=None):
    """A página das placas ou, com ?pdf=1 no formato adesivo, o PDF dos adesivos, aberto no leitor de PDF
    do navegador (inline) para ver antes de imprimir"""
    contexto = _contexto_das_placas(request, placas, uma=uma)
    if contexto['formato'] == 'adesivo' and request.GET.get('pdf') == '1':
        from django.http import HttpResponse

        from ..services.pdf import gerar_pdf_adesivos
        resposta = HttpResponse(gerar_pdf_adesivos([(sala, endereco) for sala, endereco, _ in contexto['adesivos']]),
                                content_type='application/pdf')
        resposta['Content-Disposition'] = 'inline; filename="adesivos-tecnologia-educacional.pdf"'
        return resposta
    return render(request, 'agendamentos/chamados/placas.html', contexto)


@superusuario_obrigatorio
def qr_sala(request, pk):
    sala = get_object_or_404(SalaDeAula, pk=pk)
    endereco = _endereco_da_sala(request, sala)
    return _responder_placas(request, [(sala, endereco, _svg_qr(endereco))], uma=sala)


@superusuario_obrigatorio
def placas_salas(request):
    salas = sorted(SalaDeAula.objects.filter(ativa=True).select_related('segmento'), key=_ordem_da_sala)
    placas = []
    for sala in salas:
        endereco = _endereco_da_sala(request, sala)
        placas.append((sala, endereco, _svg_qr(endereco)))
    return _responder_placas(request, placas)


@superusuario_obrigatorio
@require_POST
def desbloquear_rede(request, pk):
    rede = get_object_or_404(RedeBloqueada, pk=pk)
    motivo = rede.motivo
    rede.delete()
    seguranca.registrar(request, EventoSeguranca.CHAMADO, detalhe=f'Rede desbloqueada ({motivo})')
    messages.success(request, 'Rede desbloqueada: ela volta a poder abrir chamados.')
    return redirect('lista_salas')
