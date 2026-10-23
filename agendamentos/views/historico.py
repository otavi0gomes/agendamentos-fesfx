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


@login_required
def historico_agendamentos(request):
    """Reservas que já aconteceram, com filtros (busca, período, ambiente, turno, segmento e professor)"""
    base, ver_todos = _escopo(request)
    passados = base.passados()
    agendamentos, filtros = _aplicar_filtros(request, passados)

    # Período De/Até
    inicio, fim = _parse_data(request.GET.get('de')), _parse_data(request.GET.get('ate'))
    if inicio:
        agendamentos = agendamentos.filter(data__gte=inicio)
    if fim:
        agendamentos = agendamentos.filter(data__lte=fim)
    filtros['de'] = inicio.isoformat() if inicio else ''
    filtros['ate'] = fim.isoformat() if fim else ''

    # Usei / Não usei
    USOS = [('pendente', 'Sem resposta'), (Agendamento.USOU, 'Usei'), (Agendamento.NAO_USOU, 'Não usei')]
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
    return render(request, 'agendamentos/historico.html', {
        'agendamentos': _paginar(request, agendamentos, 15),
        'ver_todos': ver_todos,
        'filtros': filtros,
        'filtros_ativos': any(v for c, v in filtros.items() if c != 'periodo'),
        'atalhos': _atalhos_de_periodo(request, inicio, fim),
        'ambientes': Ambiente.objects.all(),
        'segmentos': Segmento.objects.all(),
        'turnos': Horario.TURNO_CHOICES,
        'professores': professores,
        'usos': USOS,
    })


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
