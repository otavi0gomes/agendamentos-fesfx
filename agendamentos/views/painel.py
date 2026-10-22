"""Painel para a TV da sala dos professores: o dia de hoje em todos os ambientes, em tela cheia"""
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from ..permissoes import pode_ver_todos
from .agenda import montar_grade


@login_required
def painel(request):
    """Mesma regra da Agenda: com a conta da coordenação, mostra turma e professor;
    com outras contas, só Livre/Ocupado. A página se atualiza sozinha (painel.js)."""
    grade = montar_grade(request, timezone.localdate(), so_ocupacao=not pode_ver_todos(request.user))
    # O horário em destaque: o primeiro de hoje que ainda não acabou
    agora = next((linha['horario'].pk for linha in grade['linhas'] if not linha['encerrado']), None)
    return render(request, 'agendamentos/painel.html', {**grade, 'horario_agora': agora})
