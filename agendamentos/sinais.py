"""Reações automáticas do banco"""
from django.utils import timezone


def avisar_interessados(sender, instance, **kwargs):
    """Uma reserva foi excluída: o horário vai para a lista de espera daquele turno ("Avise-me se liberar")"""
    from .dias import horario_passou, motivo_ambiente_bloqueado, motivo_fechado
    from .models import Ambiente, Horario
    from .services.lista_espera import oferecer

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
    oferecer(instance.data, ambiente, horario, exceto_usuario_id=instance.usuario_id)
