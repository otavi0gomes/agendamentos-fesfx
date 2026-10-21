"""Histórico das reservas e a página Alterações de reservas"""

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import render

from ..models import HistoricoReserva
from ..permissoes import pode_ver_todos

from .comum import _escopo, _paginar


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
    base, ver_todos = _escopo(request)
    agendamentos = base.passados().order_by('-data', '-horario__inicio')
    return render(request, 'agendamentos/historico.html', {
        'agendamentos': _paginar(request, agendamentos, 15),
        'ver_todos': ver_todos,
    })
