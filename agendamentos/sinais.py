"""Reações automáticas do banco"""
from django.utils import timezone


def avisar_interessados(sender, instance, **kwargs):
    """Uma reserva foi excluída: avisa quem pediu "Avise-me se liberar" naquele turno (uma vez só)"""
    from .dias import horario_passou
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
    interesses = list(InteresseHorario.objects.filter(
        data=instance.data, ambiente_id=instance.ambiente_id, turno=horario.turno,
    ).select_related('usuario'))
    if not interesses:
        return
    ambiente = Ambiente.objects.get(pk=instance.ambiente_id)
    for interesse in interesses:
        if interesse.usuario_id != instance.usuario_id:
            avisar_liberacao(interesse.usuario, instance.data, ambiente, horario)
    InteresseHorario.objects.filter(pk__in=[i.pk for i in interesses]).delete()
