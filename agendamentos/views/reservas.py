"""Página "Reservas" (endereço /): lista, card "Hoje", nova reserva, editar, excluir e desfazer"""

from datetime import datetime, timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.core.paginator import Paginator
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
from ..usuarios import nome_exibicao, primeiro_nome, saudacao
from ..ocupacao import guardados, ocupados as reservados
from ..services import lista_espera
from ..utils import plural, requisicao_ajax

from .comum import _aplicar_filtros, _criar, _escopo, _id_da_url, _parse_data, _voltar_seguro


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


def situacao_do_dia(ambiente, agora=None, horarios=None, usuario=None):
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

    # Ocupado: já tem reserva ou está guardado para a lista de espera
    ocupados = {h for (_d, _a, h) in reservados([hoje], [ambiente.pk])}
    ocupados |= {h for (_d, _a, h) in guardados([hoje], [ambiente.pk], usuario)}
    bloquear = regras().horario_bloqueia_ao_iniciar
    nomes = dict(Horario.TURNO_CHOICES)
    grupos = {}
    for horario in horarios if horarios is not None else horarios_em_uso():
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


# Parâmetros da lista que os links da página repetem (filtros, página e modo de exibição).
# O resto (novo=1, repetir=...) abriria a janela de nova reserva de novo.
PARAMETROS_DA_LISTA = ('busca', 'data_filtro', 'turno_filtro', 'ambiente_filtro', 'segmento_filtro', 'periodo',
                       'filtrar', 'todos', 'page', 'visao')
POR_PAGINA = 12


def _parametros_da_lista(request):
    return [(chave, valor) for chave, valor in request.GET.items() if chave in PARAMETROS_DA_LISTA and valor]


def _endereco(request, trocar=None, tirar=()):
    """O endereço da página com os parâmetros da lista, trocando ou tirando alguns (sempre volta à página 1)"""
    trocar = trocar or {}
    pares = [(c, v) for c, v in _parametros_da_lista(request) if c not in trocar and c not in tirar and c != 'page']
    pares += [(c, v) for c, v in trocar.items() if v not in (None, '')]
    return request.path + ('?' + urlencode(pares) if pares else '')


def _card_de_hoje(request):
    """Os ambientes lado a lado (o padrão das Configurações primeiro), cada um com seus turnos de hoje,
    e o próximo horário livre em qualquer ambiente"""
    ambientes = sorted(Ambiente.objects.filter(ativo=True), key=lambda a: (a.codigo != regras().ambiente_padrao, a.nome))
    hoje = timezone.localdate()
    # Turnos em que a pessoa já pediu "Avise-me se liberar", por ambiente
    avisos = {}
    for amb, turno in InteresseHorario.objects.filter(usuario=request.user, data=hoje).values_list('ambiente_id', 'turno'):
        avisos.setdefault(amb, set()).add(turno)
    colunas, proximo = [], None
    horarios = list(horarios_em_uso())
    for ambiente in ambientes:
        situacao = situacao_do_dia(ambiente, horarios=horarios, usuario=request.user)
        # O primeiro horário livre deste ambiente (no celular ganha a palavra "próximo")
        livres = [h for t in situacao['turnos'] for h in t['livres']]
        colunas.append({'ambiente': ambiente, 'avisos': avisos.get(ambiente.pk, set()), **situacao,
                        'proximo_pk': min(livres, key=lambda h: h.inicio).pk if livres else None,
                        'cheios': sum(1 for t in situacao['turnos'] if t['situacao'] == 'cheio')})
        for turno in situacao['turnos']:
            if turno['livres'] and (proximo is None or turno['livres'][0].inicio < proximo['horario'].inicio):
                horario = turno['livres'][0]
                proximo = {'ambiente': ambiente, 'horario': horario, 'em_andamento': horario.pk in turno['em_andamento']}
    # Turno atual: o primeiro que ainda não acabou em algum ambiente. Os outros ficam escondidos até
    # a pessoa pedir "Ver todos os turnos" (o card fica com um terço da altura)
    turno_atual = next((codigo for codigo, _ in Horario.TURNO_CHOICES
                        if any(t['codigo'] == codigo and t['situacao'] != 'encerrado'
                               for c in colunas for t in c['turnos'])), None)
    return {
        'data': hoje, 'colunas': colunas, 'proximo_livre': proximo,
        'turno_atual': turno_atual,
        'turno_atual_nome': dict(Horario.TURNO_CHOICES).get(turno_atual, ''),
        'tem_outros_turnos': any(t['codigo'] != turno_atual for c in colunas for t in c['turnos']),
        'fechado': colunas[0]['fechado'] if colunas and all(c['fechado'] for c in colunas) else None,
        # Para o "Avise-me" voltar à mesma lista, sem reabrir janelas
        'endereco': _endereco(request),
    }


def _pagina_da_lista(request, agendamentos):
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

    pagina = Paginator(entradas, POR_PAGINA).get_page(request.GET.get('page'))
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
        horario = Horario.objects.filter(pk=_id_da_url(request.GET.get('horario'))).first()
        if horario:
            inicial['horario'] = horario
        ambiente = Ambiente.objects.filter(pk=_id_da_url(request.GET.get('ambiente'))).first()
        if ambiente:
            inicial['ambiente'] = ambiente
        form = AgendamentoForm(initial=inicial, usuario=request.user)
        abrir_modal = pode_agendar(request.user)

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
    futuros = base.futuros()
    pagina = _pagina_da_lista(request, agendamentos)
    contexto_lista = {
        'agendamentos': pagina, 'visao': _visao(request), 'hoje': hoje, 'amanha': hoje + timedelta(days=1),
        'ver_todos': ver_todos,
        'proxima_pagina': (_endereco(request) + ('&' if '?' in _endereco(request) else '?') + f'page={pagina.next_page_number()}')
        if pagina.has_next() else '',
    }
    # "Carregar mais": só os itens da próxima página, para o script juntar à lista
    if request.GET.get('parcial') == 'lista':
        resposta = render(request, 'agendamentos/partials/lista_reservas.html', contexto_lista)
        resposta['X-Lista-Parcial'] = '1'
        return resposta

    proxima = futuros.first()
    numeros = _numeros(request, base, ver_todos)
    contexto = {
        **contexto_lista,
        'saudacao': saudacao(),
        'primeiro_nome': primeiro_nome(request.user),
        'form': form,
        'abrir_modal': abrir_modal,
        'conflitos': getattr(form, 'conflitos', []),
        'pode_pular_conflitos': getattr(form, 'pode_pular_conflitos', False),
        'proxima': proxima,
        'proxima_editavel': proxima is not None and pode_alterar(request.user, proxima),
        'proximos': futuros.filter(data__lte=hoje + timedelta(days=1))[:5],
        'ultima_reserva': (Agendamento.objects.filter(usuario=request.user).com_relacionados()
                           .order_by('-criado_em', '-pk').first() if pode_agendar(request.user) else None),
        **numeros,
        # Sem nenhuma reserva os números seriam só zeros, e a busca não teria o que achar
        'mostrar_numeros': bool(numeros['total_futuros'] or numeros.get('total_mes')),
        'tem_reservas': base.exists(),
        'filtros': filtros,
        'filtros_ativos': filtros_ativos,
        'filtros_rapidos': _filtros_rapidos(request, filtros),
        'endereco_cards': _endereco(request, trocar={'visao': 'cards'}),
        'endereco_lista': _endereco(request, trocar={'visao': 'lista'}),
        'endereco_semana': _endereco(request, trocar={'periodo': 'semana'}, tirar=('data_filtro',)),
        'endereco_mes': _endereco(request, trocar={'periodo': 'mes'}, tirar=('data_filtro',)),
        'limpar_filtros': _endereco(request, tirar=('busca', 'data_filtro', 'turno_filtro', 'ambiente_filtro',
                                                    'segmento_filtro', 'periodo', 'filtrar')),
        'parametros_lista': [(c, v) for c, v in _parametros_da_lista(request) if c in ('todos', 'visao')],
        'ambientes': Ambiente.objects.all(),
        'segmentos': Segmento.objects.all(),
        'turnos': Horario.TURNO_CHOICES,
        'card_hoje': _card_de_hoje(request),
        # Lista de espera: horários guardados para a pessoa, esperando a resposta
        'ofertas': lista_espera.abertas_de(request.user),
        # Usei / Não usei: as aulas recentes da pessoa ainda sem resposta
        **_confirmar_uso(request.user),
        # Ações em lote (só o administrador): para quem dá para passar as reservas
        'professores_lote': _professores_para_lote() if request.user.is_superuser else [],
    }
    # Reserva criada agora há pouco: o card aparece em destaque e a página rola até ele
    from .comum import SESSAO_RESERVAS_NOVAS
    contexto['reservas_novas'] = set(request.session.pop(SESSAO_RESERVAS_NOVAS, []))
    # Título da aba: "(2) Reservas" quando há algo esperando a pessoa (horário guardado, uso)
    contexto['pendencias'] = len(contexto['ofertas']) + len(contexto['confirmar_uso'])
    return render(request, 'agendamentos/home.html', contexto)


DIAS_PARA_CONFIRMAR_USO = 14


def _ja_comecou(agora=None):
    """Filtro das reservas cuja aula já começou"""
    agora = agora or timezone.localtime()
    return Q(data__lt=agora.date()) | Q(data=agora.date(), horario__inicio__lte=agora.time())


def _confirmar_uso(usuario):
    """Card "Confirme o uso": até 5 aulas dos últimos 14 dias sem "Usei" ou "Não usei\""""
    if not pode_agendar(usuario):
        return {'confirmar_uso': [], 'mais_confirmar_uso': False}
    pendentes = (Agendamento.objects.com_relacionados()
                 .filter(usuario=usuario, uso='', data__gte=timezone.localdate() - timedelta(days=DIAS_PARA_CONFIRMAR_USO))
                 .filter(_ja_comecou()).order_by('-data', '-horario__inicio'))
    lista = list(pendentes[:6])  # a sexta só diz se há mais (sem contar todas)
    return {'confirmar_uso': lista[:5], 'mais_confirmar_uso': len(lista) > 5}


def pode_marcar_uso(usuario, agendamento):
    """O dono, ou a coordenação e o administrador, depois que a aula começou"""
    from ..permissoes import pode_ver_todos
    if not agendamento.ja_comecou:
        return False
    return agendamento.usuario_id == usuario.pk or pode_ver_todos(usuario)


@login_required
@require_POST
def marcar_uso(request, pk):
    """Usei / Não usei (ou limpar a resposta)"""
    agendamento = get_object_or_404(Agendamento.objects.select_related('horario'), pk=pk)
    if not pode_marcar_uso(request.user, agendamento):
        raise PermissionDenied('Só o dono da reserva (ou a coordenação) marca o uso, depois que a aula começa.')
    valor = request.POST.get('uso', '')
    if valor not in ('', Agendamento.USOU, Agendamento.NAO_USOU):
        raise PermissionDenied('Resposta inválida.')
    agendamento.uso = valor
    agendamento.uso_em = timezone.now() if valor else None
    agendamento.uso_por = request.user if valor else None
    agendamento.save(update_fields=['uso', 'uso_em', 'uso_por', 'atualizado_em'])
    texto = {'': 'Resposta apagada.', Agendamento.USOU: 'Anotado: você usou.',
             Agendamento.NAO_USOU: 'Anotado: não foi usado.'}[valor]
    if requisicao_ajax(request):
        return JsonResponse({'ok': True, 'uso': valor, 'mensagem': texto})
    messages.success(request, texto)
    return redirect(_voltar_seguro(request, 'home'))


@login_required
def confirmar_uso(request):
    """"Marcar todas como Usei" do card obrigatório (o card aparece por cima de qualquer página)"""
    from ..confirmar_uso import CHAVE, pendentes_obrigatorios
    seguir = request.POST.get('next') or request.GET.get('next') or ''
    if not url_has_allowed_host_and_scheme(seguir, {request.get_host()}, request.is_secure()):
        seguir = reverse('home')
    if request.method == 'POST' and request.POST.get('todas') == '1' and not hasattr(request, 'usuario_real'):
        total = pendentes_obrigatorios(request.user).update(uso=Agendamento.USOU, uso_em=timezone.now(),
                                                             uso_por=request.user)
        request.session.pop(CHAVE, None)
        messages.success(request, 'Anotado: ' + (f'{total} aulas marcadas como usadas.' if total != 1
                                                  else '1 aula marcada como usada.'))
    return redirect(seguir)


@login_required
@require_POST
def recusar_oferta(request, pk):
    """Lista de espera: "Não preciso" — o horário passa para o próximo da fila"""
    from ..models import OfertaHorario
    oferta = get_object_or_404(OfertaHorario.objects.select_related('ambiente', 'horario'), pk=pk, usuario=request.user)
    if lista_espera.recusar(oferta):
        messages.info(request, 'Combinado: o horário foi oferecido ao próximo da fila (ou ficou livre para todos).')
    return redirect(_voltar_seguro(request, 'home'))


SESSAO_DESFAZER = 'desfazer_exclusao'


MINUTOS_PARA_DESFAZER = 10


_CAMPOS_RESERVA = ('data', 'ambiente_id', 'horario_id', 'turma_id', 'aula', 'professor', 'usuario_id', 'recorrencia',
                   'uso')


def _guardar_para_desfazer(request, agendamentos):
    """Guarda na sessão o que foi excluído, para o botão "Desfazer" recriar por alguns minutos"""
    itens = []
    for a in agendamentos:
        item = {campo: getattr(a, campo) for campo in _CAMPOS_RESERVA}
        item['id'] = a.pk  # ao desfazer, a reserva volta com o mesmo número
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
    restaurados, perdidos, na_fila = [], 0, 0
    for item in guardado['itens']:
        dados = dict(item, data=datetime.strptime(item['data'], '%Y-%m-%d').date())
        for antigo in ('unidades', 'vaga'):  # guardados por versões com equipamentos
            dados.pop(antigo, None)
        ambiente = Ambiente.objects.filter(pk=dados['ambiente_id']).first()
        chave = (dados['data'], dados['ambiente_id'], dados['horario_id'])
        ocupado = ambiente is None or chave in reservados([chave[0]], [chave[1]], [chave[2]])
        # Guardado para outra pessoa da lista de espera não é livre (a exclusão pode ter oferecido o horário)
        oferta = None if ocupado else guardados([chave[0]], [chave[1]]).get(chave)
        if oferta is not None and oferta.usuario_id != dados['usuario_id']:
            ocupado = True
            na_fila += 1
        horario = Horario.objects.filter(pk=dados['horario_id']).first()
        passou = horario is None or dados['data'] < agora.date() or (
            dados['data'] == agora.date() and horario_passou(horario, agora.time()))
        if ocupado or passou:
            perdidos += 1
            continue
        try:
            with transaction.atomic():
                restaurados.append(Agendamento.objects.create(**dados))
        except IntegrityError:
            perdidos += 1  # alguém reservou o mesmo horário agora há pouco

    motivos = 'o horário foi ocupado por outra pessoa' + (
        ', está guardado para a lista de espera' if na_fila else '') + ' ou já passou'
    if restaurados:
        lista_espera.marcar_aceitas(restaurados)  # voltou num horário que estava guardado para o próprio dono
        historico.registrar(Agendamento.objects.com_relacionados().filter(pk__in=[a.pk for a in restaurados]),
                            HistoricoReserva.RESTAURADA, request.user, 'Exclusão desfeita')
        texto = 'Reserva restaurada.' if len(restaurados) == 1 else f'{len(restaurados)} reservas restauradas.'
        if perdidos:
            texto += f' {perdidos} não puderam voltar: {motivos}.'
        messages.success(request, texto)
        avisos.avisar_restauracao(restaurados, request.user)
    else:
        messages.warning(request, f'Não foi possível desfazer: {motivos}.')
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
            return JsonResponse({'erro': 'Reservas que já aconteceram não podem ser editadas.'}, status=409)
        messages.warning(request, 'Reservas que já aconteceram não podem ser editadas.')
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
    lugar_antes = (agendamento.data, agendamento.ambiente_id, agendamento.horario_id)
    form = AgendamentoForm(request.POST or None, instance=agendamento, usuario=request.user)
    if request.method == 'POST':
        if form.is_valid():
            salvo = form.save(commit=False)
            novo_dono = form.cleaned_data.get('para')
            if novo_dono and novo_dono != dono_antes:
                # O administrador passou a reserva para outro professor
                salvo.usuario = novo_dono
                salvo.professor = nome_exibicao(novo_dono)
            motivo = _salvar_edicao(salvo)
            if motivo:
                # Outra pessoa reservou esse horário enquanto a pessoa editava
                form.add_error(None, motivo)
                if not parcial:
                    messages.error(request, motivo)
                return _render_edicao(request, form, agendamento, resumo, voltar, parcial)
            salvo = Agendamento.objects.com_relacionados().get(pk=salvo.pk)
            lista_espera.marcar_aceitas([salvo])
            if lugar_antes != (salvo.data, salvo.ambiente_id, salvo.horario_id):
                # A reserva mudou de lugar: o horário antigo ficou livre e vai para a lista de espera
                from ..sinais import horario_liberou
                horario_liberou(*lugar_antes, exceto_usuario_id=dono_antes.pk if dono_antes else None)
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
            messages.success(request, 'Reserva atualizada.')
            if parcial:
                return JsonResponse({'ok': True})
            return redirect(voltar)
        # Os erros aparecem junto dos campos; aqui só um aviso geral no topo (na janela, ele vem nela)
        if not parcial:
            messages.error(request, 'Não foi possível salvar. Confira os campos destacados.')

    return _render_edicao(request, form, agendamento, resumo, voltar, parcial)


def _render_edicao(request, form, agendamento, resumo, voltar, parcial):
    contexto = {
        'form': form, 'agendamento': agendamento, 'resumo': resumo, 'voltar': voltar,
        'historico': agendamento.historico.all()[:20],
        # Botão "Excluir reserva" no card de edição
        'pode_excluir': pode_excluir(request.user, agendamento),
    }
    if parcial:
        resposta = render(request, 'agendamentos/partials/editar_janela.html', contexto,
                          status=400 if request.method == 'POST' else 200)
        resposta['X-Janela-Editar'] = '1'
        return resposta
    return render(request, 'agendamentos/editar.html', contexto)


def _salvar_edicao(salvo):
    """Grava a edição. Se outra pessoa reservou o horário nesse meio-tempo, devolve o motivo"""
    try:
        with transaction.atomic():
            salvo.save()
    except IntegrityError:
        return (f'{salvo.ambiente} acabou de ser reservado por outra pessoa em {salvo.data:%d/%m}, '
                f'{salvo.horario.inicio:%H:%M}. Escolha outro horário.')
    return None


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
            mensagem = f'{plural(len(excluidos), "reserva excluída", "reservas excluídas")} da série.'
        else:
            excluidos = [agendamento]
            mensagem = 'Reserva excluída.'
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


def _professores_para_lote():
    from django.contrib.auth.models import User
    from django.conf import settings
    return list(User.objects.filter(is_active=True).filter(
        Q(is_superuser=True) | Q(groups__name=settings.GRUPO_PROFESSORES)).distinct().order_by('first_name', 'last_name', 'email'))


@login_required
@require_POST
def acoes_em_lote(request):
    """Administrador: excluir várias reservas de uma vez ou passá-las para outro professor"""
    if not request.user.is_superuser:
        raise PermissionDenied('Só o administrador faz ações em lote.')
    ids = {int(n) for valor in request.POST.getlist('ids') for n in valor.split(',') if n.strip().isdigit()}
    reservas = list(Agendamento.objects.com_relacionados().filter(pk__in=ids))
    voltar = _voltar_seguro(request, 'home')
    if not reservas:
        messages.warning(request, 'Nenhuma reserva selecionada.')
        return redirect(voltar)

    acao = request.POST.get('acao')
    if acao == 'excluir':
        _guardar_para_desfazer(request, reservas)
        historico.registrar(reservas, HistoricoReserva.EXCLUIDA, request.user, 'Exclusão em lote')
        Agendamento.objects.filter(pk__in=[r.pk for r in reservas]).delete()
        avisos.avisar_exclusao(reservas, request.user)
        messages.success(request, f'{plural(len(reservas), "reserva excluída", "reservas excluídas")}.', extra_tags='desfazer')
    elif acao == 'transferir':
        novo = next((u for u in _professores_para_lote() if str(u.pk) == request.POST.get('para')), None)
        if novo is None:
            messages.error(request, 'Escolha para qual professor passar as reservas.')
            return redirect(voltar)
        # Só as que ainda vão acontecer mudam de dono; as passadas ficam no histórico como estão
        mudam = [r for r in reservas if not r.ja_passou and r.usuario_id != novo.pk]
        antigos = {}
        for reserva in mudam:
            antigos.setdefault(reserva.usuario, []).append(reserva)
            reserva.usuario, reserva.professor = novo, nome_exibicao(novo)
        Agendamento.objects.bulk_update(mudam, ['usuario', 'professor'])
        if mudam:
            historico.registrar(mudam, HistoricoReserva.TRANSFERIDA, request.user, f'Passada para {nome_exibicao(novo)} (em lote)')
            avisos.avisar_criacao(novo, mudam, request.user)
            for antigo, lista in antigos.items():
                if antigo is not None:
                    avisos.avisar_transferencia_lote(antigo, lista, novo, request.user)
        puladas = len(reservas) - len(mudam)
        messages.success(request, f'{plural(len(mudam), "reserva passada", "reservas passadas")} para {nome_exibicao(novo)}.'
                         + (f' {plural(puladas, "ficou como estava", "ficaram como estavam")} (já passou ou já era dele).' if puladas else ''))
    else:
        messages.error(request, 'Ação desconhecida.')
    return redirect(voltar)


@login_required
def api_pendencias(request):
    """O que espera a pessoa: horários guardados da lista de espera e aulas sem "Usei/Não usei".

    O sininho do topo busca isto depois que a página abre (não pesa o carregamento das páginas).
    """
    if not pode_agendar(request.user):
        return JsonResponse({'total': 0, 'itens': []})
    inicio = reverse('home')
    itens = []
    for oferta in lista_espera.abertas_de(request.user):
        ate = timezone.localtime(oferta.expira_em)
        itens.append({'tipo': 'oferta', 'url': f'{inicio}#titulo-ofertas',
                      'texto': f'Horário guardado para você: {oferta.ambiente.nome}, {oferta.data:%d/%m} '
                               f'{oferta.horario.inicio:%H:%M} (até {ate:%H:%M})'})
    uso = _confirmar_uso(request.user)
    quantas = len(uso['confirmar_uso'])
    if quantas:
        mais = '+' if uso['mais_confirmar_uso'] else ''
        itens.append({'tipo': 'uso', 'url': f'{inicio}#titulo-confirmar-uso',
                      'texto': f'{quantas}{mais} aula{"s" if quantas > 1 else ""} para confirmar o uso'})
    # O número é o mesmo do título da aba: cada aula para confirmar conta uma (a lista junta numa linha só)
    return JsonResponse({'total': len(itens) - (1 if quantas else 0) + quantas, 'itens': itens})

