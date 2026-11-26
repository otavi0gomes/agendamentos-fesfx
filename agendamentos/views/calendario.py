"""Semana e Mês da Agenda (o antigo Calendário) e os dados de cada mês"""

from datetime import datetime, timedelta
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET

from ..dias import dias_fechados_js, dias_sem_aula

from .comum import _escopo


def contexto_calendario(request):
    """Semana e Mês da Agenda. A página já vem com o mês exibido; os outros meses
    são buscados em api_calendario conforme a pessoa navega. Clicar num dia abre o Dia da Agenda."""
    base, ver_todos = _escopo(request)
    mes = _parse_mes(request.GET.get('mes')) or timezone.localdate().replace(day=1)
    return {
        'agendamentos_dados': {
            'mes': mes.strftime('%Y-%m'), 'dias': _dias_do_mes(base, mes), 'fechados': dias_fechados_js(),
            'sem_aula': _sem_aula_do_mes(mes),
        },
        'ver_todos': ver_todos,
    }


@login_required
def calendario(request):
    """Endereço antigo do Calendário: agora é o Mês (ou a Semana) da Agenda"""
    parametros = {'periodo': 'semana' if request.GET.get('visao') == 'semana' else 'mes'}
    for nome in ('mes', 'todos'):
        if request.GET.get(nome):
            parametros[nome] = request.GET[nome]
    return redirect(reverse('disponibilidade') + '?' + urlencode(parametros))


@login_required
@require_GET
def api_calendario(request):
    """Reservas de um mês (?mes=AAAA-MM), no mesmo escopo Meus/Todos da página"""
    mes = _parse_mes(request.GET.get('mes'))
    if not mes:
        return JsonResponse({'erro': 'Mês inválido. Use AAAA-MM.'}, status=400)
    base, _ = _escopo(request)
    return JsonResponse({'mes': mes.strftime('%Y-%m'), 'dias': _dias_do_mes(base, mes), 'sem_aula': _sem_aula_do_mes(mes)})


def _parse_mes(valor):
    try:
        return datetime.strptime(valor, '%Y-%m').date()
    except (TypeError, ValueError):
        return None


def _sem_aula_do_mes(mes):
    """Feriados e recessos do mês, {AAAA-MM-DD: descrição}"""
    proximo = (mes + timedelta(days=32)).replace(day=1)
    return {d.isoformat(): texto for d, texto in dias_sem_aula(mes, proximo - timedelta(days=1)).items()}


def _dias_do_mes(base, mes):
    proximo = (mes + timedelta(days=32)).replace(day=1)
    dias = {}
    for agendamento in base.filter(data__gte=mes, data__lt=proximo):
        dias.setdefault(agendamento.data.isoformat(), []).append({
            'horario': str(agendamento.horario),
            'turma': agendamento.turma.nome,
            'aula': agendamento.aula,
            'turno': agendamento.get_turno_display(),
            'ambiente': agendamento.ambiente.nome,
            'professor': agendamento.professor,
        })
    return dias
