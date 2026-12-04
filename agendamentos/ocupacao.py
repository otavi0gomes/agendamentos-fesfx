"""Quais horários já estão reservados (uma reserva por ambiente e horário)"""
from .models import Agendamento


def ocupados(datas, ambiente_ids, horario_ids=None, excluir=()):
    """Os horários que já têm reserva: {(data, ambiente_id, horario_id)}"""
    reservas = Agendamento.objects.filter(data__in=list(datas), ambiente_id__in=list(ambiente_ids))
    if horario_ids is not None:
        reservas = reservas.filter(horario_id__in=list(horario_ids))
    excluir = [pk for pk in excluir if pk]
    if excluir:
        reservas = reservas.exclude(pk__in=excluir)
    return set(reservas.values_list('data', 'ambiente_id', 'horario_id'))


def motivo_conflito(data, ambiente, horario, dono=None, excluir=()):
    """Por que não dá para reservar esse horário (texto), ou None se dá"""
    if (data, ambiente.pk, horario.pk) in ocupados([data], [ambiente.pk], [horario.pk], excluir):
        return f'{ambiente} já está reservado em {data:%d/%m/%Y}, das {horario}. Escolha outro horário ou ambiente.'
    return None
