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
from ..permissoes import pode_ver_todos
from ..usuarios import nome_curto

from .comum import _escopo


def contexto_calendario(request):
    """Semana e Mês da Agenda. A página já vem com o mês exibido; os outros meses
    são buscados em api_calendario conforme a pessoa navega. Clicar num dia abre o Dia da Agenda."""
    base, ver_todos = _escopo(request)
    mes = _parse_mes(request.GET.get('mes')) or timezone.localdate().replace(day=1)
    return {
        'agendamentos_dados': {
            'mes': mes.strftime('%Y-%m'), 'dias': _dias_do_mes(base, mes, request.user), 'fechados': dias_fechados_js(),
            'sem_aula': _sem_aula_do_mes(mes),
            # Semana em mini grade: as linhas (horários) e colunas (ambientes), e a ocupação de cada dia
            'grade': _estrutura_da_grade(),
            'ocupacao': _ocupacao_do_mes(request.user, mes),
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
    return JsonResponse({'mes': mes.strftime('%Y-%m'), 'dias': _dias_do_mes(base, mes, request.user),
                         'sem_aula': _sem_aula_do_mes(mes), 'ocupacao': _ocupacao_do_mes(request.user, mes)})


def _parse_mes(valor):
    try:
        return datetime.strptime(valor, '%Y-%m').date()
    except (TypeError, ValueError):
        return None


def _sem_aula_do_mes(mes):
    """Feriados e recessos do mês, {AAAA-MM-DD: descrição}"""
    proximo = (mes + timedelta(days=32)).replace(day=1)
    return {d.isoformat(): texto for d, texto in dias_sem_aula(mes, proximo - timedelta(days=1)).items()}


def _dias_do_mes(base, mes, usuario):
    proximo = (mes + timedelta(days=32)).replace(day=1)
    dias = {}
    for agendamento in base.filter(data__gte=mes, data__lt=proximo):
        dias.setdefault(agendamento.data.isoformat(), []).append({
            'horario': str(agendamento.horario),
            'turma': agendamento.turma.nome,
            'aula': agendamento.aula,
            'turno': agendamento.get_turno_display(),
            'ambiente': agendamento.ambiente.nome,
            'ambiente_id': agendamento.ambiente_id,
            'professor': nome_curto(agendamento.professor),
            # Esta lista já está no escopo da pessoa (Meus/Todos): ela vê os dados de todas
            'estado': estado_da_reserva(agendamento, usuario, ve_detalhes=True),
        })
    return dias


def sigla(nome):
    """Ambiente abreviado para a coluna da mini grade: as 3 primeiras letras da 1ª palavra (LAB, SAL, ANF)"""
    import unicodedata
    palavra = (nome or '?').split()[0]
    sem_acento = ''.join(c for c in unicodedata.normalize('NFD', palavra) if unicodedata.category(c) != 'Mn')
    return sem_acento[:3].upper()


def _estrutura_da_grade():
    """Linhas (horários em uso, com o turno) e colunas (ambientes ativos) da mini grade da semana"""
    from ..config import horarios_em_uso
    from ..models import Ambiente
    return {
        'horarios': [{'id': h.pk, 'inicio': h.inicio.strftime('%H:%M'), 'turno': h.get_turno_display()}
                     for h in horarios_em_uso().order_by('inicio')],
        'ambientes': [{'id': a.pk, 'nome': a.nome, 'sigla': sigla(a.nome)}
                      for a in Ambiente.objects.filter(ativo=True).order_by('nome')],
    }


def estado_da_reserva(agendamento, usuario, ve_detalhes):
    """Cor do quadradinho/item: as mesmas regras da Agenda clássica (docs/REGRAS.md)"""
    from ..models import Agendamento
    if ve_detalhes and agendamento.uso == Agendamento.NAO_USOU:
        return 'nao-usou'
    if agendamento.uso == Agendamento.USOU and agendamento.ja_passou:
        return 'encerrado'
    return 'minha' if agendamento.usuario_id == usuario.pk else 'ocupado'


def _ocupacao_do_mes(usuario, mes):
    """Todas as reservas do mês (de todos), para a mini grade: {data: [[ambiente, horário, estado, dica, turma]]}.
    A dica só traz turma, aula e professor para quem pode ver os dados daquela reserva."""
    from ..models import Agendamento
    proximo = (mes + timedelta(days=32)).replace(day=1)
    ve_todos = pode_ver_todos(usuario)
    dias = {}
    for a in (Agendamento.objects.filter(data__gte=mes, data__lt=proximo)
              .select_related('horario', 'ambiente', 'turma')):
        ve = ve_todos or a.usuario_id == usuario.pk
        hora = a.horario.inicio.strftime('%H:%M')
        dica = (f'{hora} · {a.ambiente.nome} · {a.turma.nome} · {a.aula} · {nome_curto(a.professor)}' if ve
                else f'{hora} · {a.ambiente.nome} · Reservado')
        dias.setdefault(a.data.isoformat(), []).append(
            [a.ambiente_id, a.horario_id, estado_da_reserva(a, usuario, ve), dica, a.turma.nome if ve else ''])
    return dias
