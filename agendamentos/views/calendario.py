"""Calendário mensal e os dados de cada mês"""

from datetime import datetime, timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from ..dias import dias_fechados_js, dias_sem_aula, proximo_dia_aberto
from ..forms import AgendamentoForm
from ..permissoes import pode_agendar

from .comum import _criar, _escopo


@login_required
def calendario(request):
    """Calendário mensal. A página já vem com o mês exibido; os outros meses
    são buscados em api_calendario conforme a pessoa navega."""
    # O "+ Reservar" de cada dia abre a janela de nova reserva aqui mesmo; depois de salvar, volta ao mês
    hoje = timezone.localdate()
    form = AgendamentoForm(request.POST or None, usuario=request.user, initial={'data': proximo_dia_aberto(hoje)})
    abrir_modal = False
    if request.method == 'POST':
        resposta = _criar(request, form, destino=request.get_full_path())
        if resposta:
            return resposta
        abrir_modal = True

    base, ver_todos = _escopo(request)
    mes = _parse_mes(request.GET.get('mes')) or hoje.replace(day=1)
    pode_reservar = pode_agendar(request.user)
    return render(request, 'agendamentos/calendario.html', {
        'agendamentos_dados': {
            'mes': mes.strftime('%Y-%m'), 'dias': _dias_do_mes(base, mes), 'fechados': dias_fechados_js(),
            'sem_aula': _sem_aula_do_mes(mes),
            # Para o botão "+ Reservar": de hoje até o limite de antecedência da pessoa
            'reservar': {'hoje': hoje.isoformat(),
                         'ate': form.limite_data.isoformat() if form.limite_data else None} if pode_reservar else None,
        },
        **base.aggregate(total_geral=Count('pk'), total_hoje=Count('pk', filter=Q(data=hoje))),
        'ver_todos': ver_todos,
        'form': form,
        'abrir_modal': abrir_modal,
        'conflitos': getattr(form, 'conflitos', []),
        'pode_pular_conflitos': getattr(form, 'pode_pular_conflitos', False),
    })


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
