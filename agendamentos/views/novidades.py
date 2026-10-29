"""Página Novidades: o que mudou no sistema, para cada papel (ver novidades.py)"""
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from ..novidades import VERSOES, mais_recente, para


@login_required
def novidades(request):
    return render(request, 'agendamentos/novidades.html', {
        'blocos': para(request.user), 'mais_recente': mais_recente(), 'versoes': VERSOES,
    })
