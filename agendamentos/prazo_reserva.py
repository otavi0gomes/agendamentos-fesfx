"""Prazo para o professor reservar sem precisar de aprovação (docs/REGRAS.md, "Prazo para reservar").

Manhã: um horário de antecedência, dentro do turno: o 2º horário, até 5 minutos depois de o 1º
começar (ex.: a aula das 07:50, até as 07:05); a primeira da manhã (07:00), até as 18:00 da véspera.
Tarde: todas as aulas até as 09:30 do mesmo dia. Depois disso a reserva vira um **pedido**, que a
Tecnologia Educacional ou o administrador aprova em "Reservas para aprovação" (Painel de controle).
Coordenação e administrador não passam por isso.
"""
from datetime import datetime, time, timedelta

from django.utils import timezone

MINUTOS_DEPOIS_DO_ANTERIOR = 5
HORA_LIMITE_NA_VESPERA = time(18, 0)
HORA_LIMITE_DA_TARDE = time(9, 30)


def limite_sem_aprovacao(data, horario, horarios=None):
    """Até quando (data e hora) o professor reserva esse horário sem pedir aprovação"""
    from .config import horarios_em_uso
    from .models import Horario
    if horario.turno == Horario.VESPERTINO:
        return timezone.make_aware(datetime.combine(data, HORA_LIMITE_DA_TARDE))
    horarios = list(horarios) if horarios is not None else list(horarios_em_uso())
    anteriores = [h for h in horarios if h.inicio < horario.inicio]
    if anteriores:
        anterior = max(anteriores, key=lambda h: h.inicio)
        return timezone.make_aware(datetime.combine(data, anterior.inicio)) + timedelta(minutes=MINUTOS_DEPOIS_DO_ANTERIOR)
    return timezone.make_aware(datetime.combine(data - timedelta(days=1), HORA_LIMITE_NA_VESPERA))


def segue_o_prazo(usuario):
    """Só o professor: coordenação e administrador reservam sem pedir aprovação"""
    from .permissoes import pode_ver_todos
    return usuario is not None and usuario.is_authenticated and not pode_ver_todos(usuario)


def precisa_aprovacao(autor, data, horario, agora=None, horarios=None):
    """A reserva feita por `autor` nesse dia e horário passou do prazo e vira pedido?"""
    if not segue_o_prazo(autor):
        return False
    return (agora or timezone.now()) > limite_sem_aprovacao(data, horario, horarios)
