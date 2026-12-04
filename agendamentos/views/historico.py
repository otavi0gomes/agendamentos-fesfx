"""Histórico das reservas e a página Alterações de reservas"""

from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.db.models import Q
from django.shortcuts import render
from django.utils import timezone

from ..models import Agendamento, Ambiente, HistoricoReserva, Horario, Segmento
from ..permissoes import pode_alterar, pode_ver_todos

from .comum import _aplicar_filtros, _escopo, _paginar, _parse_data


@login_required
def historico_alteracoes(request):
    """Todas as alterações de reservas, para a coordenação e o administrador"""
    if not pode_ver_todos(request.user):
        raise PermissionDenied('Só a coordenação e a Tecnologia Educacional veem o histórico de alterações.')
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


@login_required
def historico_agendamentos(request):
    """Reservas que já aconteceram, com filtros (busca, período, ambiente, turno, segmento e professor)"""
    base, ver_todos = _escopo(request)
    passados = base.passados()
    agendamentos, filtros = _aplicar_filtros(request, passados)

    # Período De/Até ("De" depois de "Até": as duas são trocadas)
    inicio, fim = _parse_data(request.GET.get('de')), _parse_data(request.GET.get('ate'))
    if inicio and fim and inicio > fim:
        inicio, fim = fim, inicio
    if inicio:
        agendamentos = agendamentos.filter(data__gte=inicio)
    if fim:
        agendamentos = agendamentos.filter(data__lte=fim)
    filtros['de'] = inicio.isoformat() if inicio else ''
    filtros['ate'] = fim.isoformat() if fim else ''

    # Usei / Não usei
    USOS = [('pendente', 'Sem resposta'), (Agendamento.USOU, 'Check-in feito'), (Agendamento.NAO_USOU, 'Não utilizado')]
    uso = request.GET.get('uso', '')
    filtros['uso'] = uso if uso in dict(USOS) else ''
    if filtros['uso']:
        agendamentos = agendamentos.filter(uso='' if uso == 'pendente' else uso)

    # Professor: só para quem vê o histórico de todos
    professores = []
    filtros['professor'] = ''
    if ver_todos:
        professores = list(User.objects.filter(agendamentos__in=passados).distinct().order_by('first_name', 'last_name'))
        escolhido = request.GET.get('professor', '')
        if escolhido.isdigit() and any(str(p.pk) == escolhido for p in professores):
            agendamentos = agendamentos.filter(usuario_id=escolhido)
            filtros['professor'] = escolhido

    agendamentos = agendamentos.order_by('-data', '-horario__inicio')
    filtros_ativos = any(v for c, v in filtros.items() if c != 'periodo')
    # "Mais filtros (N)": quantos dos recolhidos estão ligados
    avancados = sum(bool(filtros[c]) for c in ('ambiente', 'turno', 'segmento', 'uso', 'professor')) + bool(inicio or fim)
    return render(request, 'agendamentos/historico.html', {
        'agendamentos': _paginar(request, agendamentos, 15),
        'ver_todos': ver_todos,
        'filtros': filtros,
        'filtros_ativos': filtros_ativos,
        'total_historico': passados.count() if filtros_ativos else None,
        'avancados': avancados,
        'ativos': _filtros_ligados(request, filtros, inicio, fim, professores),
        'hoje': timezone.localdate(),
        'atalhos': _atalhos_de_periodo(request, inicio, fim) + _atalhos_de_uso(request, filtros['uso']),
        'ambientes': Ambiente.objects.all(),
        'segmentos': Segmento.objects.all(),
        'turnos': Horario.TURNO_CHOICES,
        'professores': professores,
        'usos': USOS,
    })


def _sem(request, *chaves):
    """O endereço desta página sem estes parâmetros (e de volta à página 1)"""
    parametros = request.GET.copy()
    for chave in (*chaves, 'page'):
        parametros.pop(chave, None)
    return '?' + parametros.urlencode()


def _atalhos_de_uso(request, uso):
    """Filtros rápidos de uso: "Sem resposta" e "Não usei" (clicar de novo desliga)"""
    atalhos = []
    for valor, rotulo in (('pendente', 'Sem resposta'), (Agendamento.NAO_USOU, 'Não utilizado')):
        ativo = uso == valor
        parametros = request.GET.copy()
        parametros.pop('page', None)
        if ativo:
            parametros.pop('uso', None)
        else:
            parametros['uso'] = valor
        atalhos.append({'rotulo': rotulo, 'ativo': ativo, 'url': '?' + parametros.urlencode()})
    return atalhos


def _filtros_ligados(request, filtros, inicio, fim, professores):
    """ "Filtrando por": cada filtro ligado, com o endereço para tirar só ele"""
    ligados = []
    if filtros['busca']:
        ligados.append((f'Busca: "{filtros["busca"]}"', ('busca',)))
    if inicio and fim:
        ligados.append((f'{inicio:%d/%m/%Y} a {fim:%d/%m/%Y}', ('de', 'ate')))
    elif inicio:
        ligados.append((f'A partir de {inicio:%d/%m/%Y}', ('de', 'ate')))
    elif fim:
        ligados.append((f'Até {fim:%d/%m/%Y}', ('de', 'ate')))
    if filtros['ambiente']:
        nome = Ambiente.objects.filter(codigo=filtros['ambiente']).values_list('nome', flat=True).first()
        ligados.append((f'Ambiente: {nome}', ('ambiente_filtro',)))
    if filtros['turno']:
        ligados.append((f'Turno: {dict(Horario.TURNO_CHOICES)[filtros["turno"]]}', ('turno_filtro',)))
    if filtros['segmento']:
        nome = Segmento.objects.filter(pk=filtros['segmento']).values_list('nome', flat=True).first()
        if nome:
            ligados.append((f'Segmento: {nome}', ('segmento_filtro',)))
    if filtros['uso']:
        rotulo = {'pendente': 'Sem resposta', Agendamento.USOU: 'Check-in feito', Agendamento.NAO_USOU: 'Não utilizado'}[filtros['uso']]
        ligados.append((f'Uso: {rotulo}', ('uso',)))
    if filtros['professor']:
        pessoa = next(p for p in professores if str(p.pk) == filtros['professor'])
        ligados.append((f'Professor: {pessoa.get_full_name() or pessoa.email}', ('professor',)))
    return [{'rotulo': rotulo, 'url': _sem(request, *chaves)} for rotulo, chaves in ligados]


def _atalhos_de_periodo(request, inicio, fim):
    """Botões de um clique: últimos 7 dias, este mês e mês passado (clicar de novo desliga)"""
    hoje = timezone.localdate()
    primeiro = hoje.replace(day=1)
    ultimo_passado = primeiro - timedelta(days=1)
    opcoes = [
        ('Últimos 7 dias', hoje - timedelta(days=7), hoje),
        ('Este mês', primeiro, hoje),
        ('Mês passado', ultimo_passado.replace(day=1), ultimo_passado),
    ]
    atalhos = []
    for rotulo, de, ate in opcoes:
        ativo = (inicio, fim) == (de, ate)
        parametros = request.GET.copy()
        parametros.pop('page', None)
        if ativo:
            parametros.pop('de', None)
            parametros.pop('ate', None)
        else:
            parametros['de'], parametros['ate'] = de.isoformat(), ate.isoformat()
        atalhos.append({'rotulo': rotulo, 'ativo': ativo, 'url': '?' + parametros.urlencode()})
    return atalhos


@login_required
def historico_da_reserva(request, numero):
    """Resumo e histórico de uma reserva pelo número interno, mesmo depois de excluída.

    O dono vê o histórico das próprias reservas; a coordenação e o administrador, de todas
    (inclusive das excluídas, que não têm mais dono para conferir)."""
    reserva = Agendamento.objects.com_relacionados().filter(pk=numero).first()
    linhas = list(HistoricoReserva.objects.filter(Q(numero_reserva=numero) | Q(agendamento_id=numero))
                  .order_by('-quando', '-pk'))
    if reserva is None and not linhas:
        raise Http404
    if not (pode_ver_todos(request.user) or (reserva is not None and pode_alterar(request.user, reserva))):
        raise PermissionDenied('Você só vê o histórico das suas reservas.')
    contexto = {'numero': numero, 'reserva': reserva, 'historico': linhas}
    if request.GET.get('parcial') == '1':
        resposta = render(request, 'agendamentos/partials/historico_reserva_janela.html', contexto)
        resposta['X-Janela-Historico'] = '1'
        return resposta
    return render(request, 'agendamentos/historico_reserva.html', contexto)
