"""Painel para a TV da sala dos professores: o dia de hoje em todos os ambientes, em tela cheia"""
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from ..dias import em_andamento
from ..permissoes import pode_ver_todos
from .agenda import montar_grade


@login_required
def painel(request):
    """Mesma regra da Agenda: com a conta da coordenação, mostra turma e professor;
    com outras contas, só Livre/Ocupado. A página se atualiza sozinha (painel.js)."""
    grade = montar_grade(request, timezone.localdate(), so_ocupacao=not pode_ver_todos(request.user))
    # O horário em destaque: a aula que está acontecendo (mesmo que já não aceite reserva) ou,
    # entre uma aula e outra, a próxima que ainda não acabou
    hora = timezone.localtime().time()
    linha_agora = (next((linha for linha in grade['linhas'] if not grade['fechado'] and em_andamento(linha['horario'], hora)), None)
                   or next((linha for linha in grade['linhas'] if not linha['encerrado']), None))
    acontecendo = bool(linha_agora and em_andamento(linha_agora['horario'], hora))
    # Resumo do topo: o horário de agora, quantos ambientes estão livres nele e as reservas do dia
    livres_agora = sum(
        1 for celula in linha_agora['celulas']
        if not (celula['ocupado'] or celula['bloqueado'] or celula['guardado_ate'])
    ) if linha_agora else 0
    reservas_hoje = sum(1 for linha in grade['linhas'] for celula in linha['celulas'] if celula['ocupado'])
    return render(request, 'agendamentos/painel.html', {
        **grade,
        'horario_agora': linha_agora['horario'].pk if linha_agora else None,
        'linha_agora': linha_agora,
        'acontecendo': acontecendo,
        'livres_agora': livres_agora,
        'reservas_hoje': reservas_hoje,
    })
