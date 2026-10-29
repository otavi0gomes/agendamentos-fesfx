"""Quais horários já estão reservados (uma reserva por ambiente e horário) e quais estão
guardados para a lista de espera (ver services/lista_espera.py)."""
from django.utils import timezone

from .models import Agendamento, OfertaHorario


def ocupados(datas, ambiente_ids, horario_ids=None, excluir=()):
    """Os horários que já têm reserva: {(data, ambiente_id, horario_id)}"""
    reservas = Agendamento.objects.filter(data__in=list(datas), ambiente_id__in=list(ambiente_ids))
    if horario_ids is not None:
        reservas = reservas.filter(horario_id__in=list(horario_ids))
    excluir = [pk for pk in excluir if pk]
    if excluir:
        reservas = reservas.exclude(pk__in=excluir)
    return set(reservas.values_list('data', 'ambiente_id', 'horario_id'))


def guardados(datas, ambiente_ids, exceto_usuario=None):
    """Horários guardados para alguém da lista de espera: {(data, ambiente_id, horario_id): oferta}.
    O que está guardado para `exceto_usuario` não conta (para ele o horário está livre)."""
    from .services.lista_espera import processar_vencidas
    abertas = OfertaHorario.objects.filter(
        situacao=OfertaHorario.ABERTA, data__in=list(datas), ambiente_id__in=list(ambiente_ids))
    ofertas = list(abertas)
    agora = timezone.now()
    if any(o.expira_em <= agora for o in ofertas):
        # Alguma venceu: passa para o próximo da fila antes de responder (quase nunca acontece)
        processar_vencidas()
        ofertas = list(abertas.all())
    return {(o.data, o.ambiente_id, o.horario_id): o for o in ofertas
            if o.expira_em > agora and (exceto_usuario is None or o.usuario_id != exceto_usuario.pk)}


def motivo_conflito(data, ambiente, horario, dono=None, excluir=()):
    """Por que não dá para reservar esse horário (texto), ou None se dá"""
    if (data, ambiente.pk, horario.pk) in ocupados([data], [ambiente.pk], [horario.pk], excluir):
        return f'{ambiente} já está reservado em {data:%d/%m/%Y}, das {horario}. Escolha outro horário ou ambiente.'
    oferta = guardados([data], [ambiente.pk], exceto_usuario=dono).get((data, ambiente.pk, horario.pk))
    if oferta:
        return (f'Este horário ({data:%d/%m}, {horario.inicio:%H:%M}) está guardado para a lista de espera até '
                f'{timezone.localtime(oferta.expira_em):%H:%M}. Depois disso, se ninguém reservar, fica livre.')
    return None
