"""Reações automáticas do banco"""
from django.utils import timezone


def avisar_interessados(sender, instance, **kwargs):
    """Uma reserva foi excluída: avisa quem pediu "Avise-me se liberar" naquele turno (uma vez só)"""
    from .dias import horario_passou, motivo_ambiente_bloqueado, motivo_fechado
    from .models import Ambiente, Horario, InteresseHorario
    from .services.avisos import avisar_liberacao

    if instance.data < timezone.localdate():
        return
    horario = Horario.objects.filter(pk=instance.horario_id).first()
    if horario is None:
        return
    agora = timezone.localtime()
    if instance.data == agora.date() and horario_passou(horario, agora.time()):
        return  # o horário que liberou já passou: não adianta avisar
    ambiente = Ambiente.objects.get(pk=instance.ambiente_id)
    if motivo_fechado(instance.data) or motivo_ambiente_bloqueado(instance.data, ambiente):
        return  # liberou porque o dia (ou o ambiente) fechou: não há o que reservar
    interesses = list(InteresseHorario.objects.filter(
        data=instance.data, ambiente_id=instance.ambiente_id, turno=horario.turno,
    ).select_related('usuario'))
    if not interesses:
        return
    for interesse in interesses:
        if interesse.usuario_id != instance.usuario_id:
            avisar_liberacao(interesse.usuario, instance.data, ambiente, horario)
    InteresseHorario.objects.filter(pk__in=[i.pk for i in interesses]).delete()
