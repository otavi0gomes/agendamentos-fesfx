"""Páginas "Início" (endereço /: o dia, os números e as próximas reservas) e "Reservas"
(/reservas/: a lista com busca e filtros). As duas têm a janela de nova reserva.

O card Hoje fica em card_hoje.py; editar, excluir, desfazer e ações em lote, em alterar.py;
"Usei / Não usei", a lista de espera e o sininho, em pendencias.py."""

from datetime import timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.core.paginator import Paginator
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone

from ..dias import data_sugerida_para_reservar, esta_fechado, motivo_fechado
from ..forms import AgendamentoForm
from ..models import Agendamento, Ambiente, Horario, Segmento
from ..permissoes import pode_agendar, pode_alterar, pode_atender_chamados, pode_ver_todos
from ..services import inicio_equipe
from ..usuarios import primeiro_nome, saudacao

from .comum import _aplicar_filtros, _criar, _escopo, _id_da_url, _parse_data
from .alterar import _professores_para_lote
from .card_hoje import _card_de_hoje
from .comum import _endereco, _parametros_da_lista
from .pendencias import _confirmar_uso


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
        'observacao': original.observacao,
    }


def _horarios_extras_da_serie(original):
    """Os outros horários do mesmo dia, quando a reserva foi feita com "+ Adicionar horário" """
    if not original.serie:
        return []
    return list(Agendamento.objects.filter(serie=original.serie, data=original.data)
                .exclude(pk=original.pk).order_by('horario__inicio').values_list('horario_id', flat=True))


POR_PAGINA = 12


def _pagina_da_lista(request, agendamentos, por_pagina=None, numero=None):
    """A página da lista, com cada série recorrente mostrada uma vez só (na próxima data).

    Para não carregar milhares de reservas inteiras, primeiro lê só número, data e série de cada uma
    (leve), agrupa e pagina; depois carrega por completo só as reservas da página.
    A primeira de cada série ganha serie_datas e serie_ids; o número de reservas de cada dia vai em
    total_no_dia, para o título do dia.
    """
    entradas, series, por_dia = [], {}, {}
    leves = agendamentos.order_by('data', 'horario__inicio', 'ambiente__nome').values_list('pk', 'data', 'serie', 'recorrencia')
    for pk, data, serie, recorrencia in leves:
        recorrente = bool(serie) and recorrencia != Agendamento.NENHUMA
        if recorrente and serie in series:
            series[serie]['datas'].append(data)
            series[serie]['ids'].append(pk)
            continue
        entrada = {'pk': pk, 'data': data, 'datas': [data], 'ids': [pk], 'recorrente': recorrente}
        if recorrente:
            series[serie] = entrada
        entradas.append(entrada)
        por_dia[data] = por_dia.get(data, 0) + 1

    pagina = Paginator(entradas, por_pagina or POR_PAGINA).get_page(numero or request.GET.get('page'))
    completas = Agendamento.objects.com_relacionados().in_bulk([e['pk'] for e in pagina.object_list])
    itens = []
    for entrada in pagina.object_list:
        agendamento = completas[entrada['pk']]
        if entrada['recorrente']:
            agendamento.serie_datas, agendamento.serie_ids = entrada['datas'], entrada['ids']
        agendamento.total_no_dia = por_dia[entrada['data']]
        itens.append(agendamento)
    pagina.object_list = itens
    return pagina


def _filtros_rapidos(request, filtros):
    """Botões de um clique acima da lista: Hoje, Esta semana e um por ambiente (clicar de novo desliga)"""
    hoje = timezone.localdate().isoformat()
    rapidos = [
        {'rotulo': 'Hoje', 'ativo': filtros['data'] == hoje,
         'url': _endereco(request, tirar=('data_filtro', 'periodo') if filtros['data'] == hoje else ('periodo',),
                          trocar={} if filtros['data'] == hoje else {'data_filtro': hoje})},
        {'rotulo': 'Esta semana', 'ativo': filtros['periodo'] == 'semana',
         'url': _endereco(request, tirar=('periodo', 'data_filtro') if filtros['periodo'] == 'semana' else ('data_filtro',),
                          trocar={} if filtros['periodo'] == 'semana' else {'periodo': 'semana'})},
    ]
    if pode_ver_todos(request.user):
        rapidos.append({'rotulo': 'Com observação', 'ativo': filtros['observacao'],
                        'url': _endereco(request, tirar=('obs',)) if filtros['observacao']
                        else _endereco(request, trocar={'obs': '1'})})
    for ambiente in Ambiente.objects.filter(ativo=True):
        ativo = filtros['ambiente'] == ambiente.codigo
        rapidos.append({'rotulo': ambiente.nome, 'ativo': ativo,
                        'url': _endereco(request, tirar=('ambiente_filtro',)) if ativo
                        else _endereco(request, trocar={'ambiente_filtro': ambiente.codigo})})
    return rapidos


def _numeros(request, base, ver_todos):
    """Os números do topo. A coordenação vê os da escola; o professor, o próprio uso no mês."""
    hoje = timezone.localdate()
    futuros = base.futuros()
    numeros = futuros.aggregate(
        total_futuros=Count('pk'),
        total_hoje=Count('pk', filter=Q(data=hoje)),
        total_semana=Count('pk', filter=Q(data__lte=hoje + timedelta(days=6))),
    )
    if not ver_todos:
        inicio = hoje.replace(day=1)
        do_mes = base.filter(data__gte=inicio, data__lt=(inicio + timedelta(days=32)).replace(day=1))
        por_ambiente = list(do_mes.values('ambiente__nome').annotate(n=Count('pk')).order_by('-n'))
        numeros['total_mes'] = sum(item['n'] for item in por_ambiente)
        numeros['mais_usado_mes'] = por_ambiente[0] if por_ambiente else None
    return numeros


def _visao(request):
    """Cards ou lista compacta. A escolha fica guardada na sessão."""
    escolhida = request.GET.get('visao')
    if escolhida in ('cards', 'lista'):
        request.session['visao_reservas'] = escolhida
    return request.session.get('visao_reservas', 'cards')


def _formulario_nova(request, destino):
    """A janela "Nova reserva", igual nas páginas Início e Reservas.

    Devolve (form, abrir_modal, resposta): resposta é o redirect depois de criar, ou None.
    ?repetir=<id> abre com a mesma reserva na próxima semana; ?novo=1 (Agenda, card Hoje) já com
    data, ambiente e horário escolhidos.
    """
    # A nova reserva já começa hoje (ou no próximo dia aberto, se hoje for domingo); depois das 18h30, no próximo dia de aula
    form = AgendamentoForm(request.POST or None, usuario=request.user,
                           initial={'data': data_sugerida_para_reservar()})
    abrir_modal = False
    if request.method == 'POST':
        resposta = _criar(request, form, destino=destino)
        if resposta:
            return form, False, resposta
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
        pedida = _parse_data(request.GET.get('data'))
        inicial = {'data': pedida or data_sugerida_para_reservar()}
        horario = Horario.objects.filter(pk=_id_da_url(request.GET.get('horario'))).first()
        if horario:
            inicial['horario'] = horario
        ambiente = Ambiente.objects.filter(pk=_id_da_url(request.GET.get('ambiente'))).first()
        if ambiente:
            inicial['ambiente'] = ambiente
        form = AgendamentoForm(initial=inicial, usuario=request.user)
        # Data do endereço fora do que dá para reservar (16/12/2026): a janela não abre nela calada (o erro só
        # aparecia ao confirmar); traz a data mais próxima permitida e avisa
        if pedida and pedida < timezone.localdate():
            form.initial['data'] = data_sugerida_para_reservar()
            messages.info(request, f'O dia {pedida:%d/%m/%Y} já passou: a nova reserva abriu na data de hoje.')
        elif pedida and form.limite_data and pedida > form.limite_data:
            ultimo = form.limite_data
            for _ in range(14):  # o último dia permitido com aula (o limite pode cair num domingo ou feriado)
                if not esta_fechado(ultimo):
                    break
                ultimo -= timedelta(days=1)
            form.initial['data'] = ultimo
            messages.info(request, f'Dá para reservar até {form.max_dias} dias à frente: a nova reserva abriu em '
                                   f'{ultimo:%d/%m/%Y}, o último dia de aula permitido.')
        # Veio de um horário escolhido (card Hoje, Agenda): os horários mostram só aquele turno (09/12/2026)
        form.so_turno = horario.turno if horario else ''
        abrir_modal = pode_agendar(request.user)
    return form, abrir_modal, None


def _contexto_comum(request, form, abrir_modal, ver_todos):
    """O que as duas páginas têm: a nova reserva, as janelas, o menu de três pontos e os destaques"""
    from .comum import SESSAO_RESERVAS_NOVAS
    hoje = timezone.localdate()
    return {
        'form': form,
        'abrir_modal': abrir_modal,
        'conflitos': getattr(form, 'conflitos', []),
        'pode_pular_conflitos': getattr(form, 'pode_pular_conflitos', False),
        'ver_todos': ver_todos,
        'hoje': hoje,
        'amanha': hoje + timedelta(days=1),
        'visao': _visao(request),
        'ultima_reserva': (Agendamento.objects.filter(usuario=request.user).com_relacionados()
                           .order_by('-criado_em', '-pk').first() if pode_agendar(request.user) else None),
        # Reserva criada agora há pouco: o card aparece em destaque e a página rola até ele
        'reservas_novas': set(request.session.pop(SESSAO_RESERVAS_NOVAS, [])),
    }


def _endereco_da_lista(request, **parametros):
    """Endereço da página Reservas com estes filtros, mantendo o "Meus / Todos" desta página"""
    pares = [(c, v) for c, v in _parametros_da_lista(request) if c == 'todos']
    pares += [(c, v) for c, v in parametros.items() if v not in (None, '')]
    return reverse('reservas') + ('?' + urlencode(pares) if pares else '')


PROXIMAS_NO_INICIO = 5


def _aulas_agora(usuario):
    """Aviso do Início: as aulas acontecendo agora, com os minutos que faltam.
    A coordenação e o administrador (que cuidam dos espaços) veem todas; o professor, só as dele."""
    ve_todas = pode_ver_todos(usuario)
    if not (ve_todas or pode_agendar(usuario)):
        return []
    agora = timezone.localtime()
    aulas = (Agendamento.objects.com_relacionados()
             .filter(data=agora.date(), horario__inicio__lte=agora.time(), horario__fim__gt=agora.time()))
    if not ve_todas:
        aulas = aulas.filter(usuario=usuario)
    aulas = list(aulas.order_by('horario__inicio', 'ambiente__nome'))
    for aula in aulas:
        aula.faltam_minutos = max(1, int((aula.fim - agora).total_seconds() // 60))
    return aulas


def _minha_proxima(usuario):
    """A próxima aula reservada pela pessoa que ainda não começou (para o cartão "Sua próxima aula")"""
    if not pode_agendar(usuario):
        return None
    agora = timezone.localtime()
    return (Agendamento.objects.com_relacionados().filter(usuario=usuario)
            .filter(Q(data__gt=agora.date()) | Q(data=agora.date(), horario__inicio__gt=agora.time()))
            .order_by('data', 'horario__inicio').first())


@login_required
def home_agendamento(request):
    """Página "Início" (endereço /): o dia de hoje, o que espera a pessoa, os números e as próximas reservas"""
    form, abrir_modal, resposta = _formulario_nova(request, 'home')
    if resposta:
        return resposta
    base, ver_todos = _escopo(request)
    futuros = base.futuros()
    # A lista começa no próximo horário: a aula que já está acontecendo fica no aviso "Agora" e em "Próxima aula"
    proximas = _pagina_da_lista(request, base.nao_comecaram(), por_pagina=PROXIMAS_NO_INICIO, numero=1)
    proxima = futuros.first()
    numeros = _numeros(request, base, ver_todos)
    aulas_agora = _aulas_agora(request.user)
    contexto = {
        **_contexto_comum(request, form, abrir_modal, ver_todos),
        'saudacao': saudacao(),
        'primeiro_nome': primeiro_nome(request.user),
        'agendamentos': proximas,
        'proxima': proxima,
        'proxima_editavel': proxima is not None and pode_alterar(request.user, proxima),
        **numeros,
        # Sem nenhuma reserva os números seriam só zeros
        'mostrar_numeros': bool(numeros['total_futuros'] or numeros.get('total_mes')),
        # Os números e o "Ver todas" abrem a página Reservas
        'endereco_todas': _endereco_da_lista(request),
        'endereco_semana': _endereco_da_lista(request, periodo='semana'),
        'endereco_mes': _endereco_da_lista(request, periodo='mes'),
        'card_hoje': _card_de_hoje(request),
        # Usei / Não usei: as aulas recentes da pessoa ainda sem resposta
        **_confirmar_uso(request.user),
        # Aviso no topo: as aulas acontecendo agora (todas, para quem cuida dos espaços)
        'aulas_agora': aulas_agora,
        # Celular: a próxima aula da própria pessoa, logo no topo (a que já está acontecendo fica no "Agora")
        'minha_proxima': _minha_proxima(request.user),
        # Tecnologia Educacional e administrador: "Precisa de atenção", os chamados em aberto e os atalhos
        'equipe': inicio_equipe.montar(request.user) if pode_atender_chamados(request.user) else None,
    }
    if contexto['equipe']:
        # O carrossel do topo: o que precisa de atenção (só se houver chamado em aberto ou reserva para aprovação,
        # 14/12/2026: sem o cartão "Tudo em dia"), as aulas de agora (se houver) e os números das reservas
        contexto['carrossel'] = [] if contexto['equipe']['tudo_em_dia'] else [('atencao', 'Precisa de atenção')]
        if aulas_agora:
            contexto['carrossel'].append(('aulas', 'Aulas acontecendo agora'))
        if contexto['mostrar_numeros']:
            contexto['carrossel'].append(('resumo', 'Reservas'))
    return render(request, 'agendamentos/home.html', contexto)


@login_required
def pagina_reservas(request):
    """Página "Reservas" (/reservas/): só as reservas, com busca, filtros, a lista completa e as ações em lote"""
    form, abrir_modal, resposta = _formulario_nova(request, 'reservas')
    if resposta:
        return resposta
    base, ver_todos = _escopo(request)
    if request.GET.get('filtrar') == '1' and not any(
        request.GET.get(c, '').strip() for c in ('busca', 'data_filtro', 'turno_filtro', 'ambiente_filtro', 'segmento_filtro', 'periodo')
    ):
        messages.warning(request, 'Preencha ao menos um campo para filtrar.')

    agendamentos, filtros = _aplicar_filtros(request, base)
    filtros_ativos = any(filtros.values())
    # Sem filtro mostra só o que ainda vai acontecer; com filtro busca também no histórico
    if not filtros_ativos:
        agendamentos = agendamentos.futuros()

    hoje = timezone.localdate()
    pagina = _pagina_da_lista(request, agendamentos)
    contexto_lista = {
        'agendamentos': pagina, 'visao': _visao(request), 'hoje': hoje, 'amanha': hoje + timedelta(days=1),
        'ver_todos': ver_todos, 'com_lote': True,
        'proxima_pagina': (_endereco(request) + ('&' if '?' in _endereco(request) else '?') + f'page={pagina.next_page_number()}')
        if pagina.has_next() else '',
    }
    # "Carregar mais": só os itens da próxima página, para o script juntar à lista
    if request.GET.get('parcial') == 'lista':
        resposta = render(request, 'agendamentos/partials/lista_reservas.html', contexto_lista)
        resposta['X-Lista-Parcial'] = '1'
        return resposta

    contexto = {
        **_contexto_comum(request, form, abrir_modal, ver_todos),
        **contexto_lista,
        'tem_reservas': base.exists(),
        'filtros': filtros,
        'filtros_ativos': filtros_ativos,
        'filtros_rapidos': _filtros_rapidos(request, filtros),
        'endereco_cards': _endereco(request, trocar={'visao': 'cards'}),
        'endereco_lista': _endereco(request, trocar={'visao': 'lista'}),
        'limpar_filtros': _endereco(request, tirar=('busca', 'data_filtro', 'turno_filtro', 'ambiente_filtro',
                                                    'segmento_filtro', 'periodo', 'filtrar', 'obs')),
        'parametros_lista': [(c, v) for c, v in _parametros_da_lista(request) if c in ('todos', 'visao')],
        'ambientes': Ambiente.objects.all(),
        'segmentos': Segmento.objects.all(),
        'turnos': Horario.TURNO_CHOICES,
        # Ações em lote (só o administrador): para quem dá para passar as reservas
        'professores_lote': _professores_para_lote() if request.user.is_superuser else [],
    }
    return render(request, 'agendamentos/reservas.html', contexto)
