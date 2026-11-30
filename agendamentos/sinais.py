"""Reações automáticas do banco"""
from django.utils import timezone


def avisar_interessados(sender, instance, **kwargs):
    """Uma reserva foi excluída: o horário vai para a lista de espera daquele turno ("Avise-me se liberar")"""
    horario_liberou(instance.data, instance.ambiente_id, instance.horario_id, exceto_usuario_id=instance.usuario_id)


def horario_liberou(data, ambiente_id, horario_id, exceto_usuario_id=None):
    """Um horário ficou livre (reserva excluída ou mudada de lugar): oferece à lista de espera.
    Não oferece se o horário já passou ou se o dia (ou o ambiente) está fechado."""
    from .dias import horario_passou, motivo_ambiente_bloqueado, motivo_fechado
    from .models import Ambiente, Horario
    from .services.lista_espera import oferecer

    if data < timezone.localdate():
        return
    horario = Horario.objects.filter(pk=horario_id).first()
    ambiente = Ambiente.objects.filter(pk=ambiente_id).first()
    if horario is None or ambiente is None:
        return
    agora = timezone.localtime()
    if data == agora.date() and horario_passou(horario, agora.time()):
        return  # o horário que liberou já passou: não adianta avisar
    if motivo_fechado(data) or motivo_ambiente_bloqueado(data, ambiente):
        return  # liberou porque o dia (ou o ambiente) fechou: não há o que reservar
    oferecer(data, ambiente, horario, exceto_usuario_id=exceto_usuario_id)


CAMPOS_DO_NOME = {'first_name', 'last_name', 'email', 'username'}


def atualizar_nome_nas_reservas(sender, instance, created=False, update_fields=None, **kwargs):
    """O nome da conta mudou: as reservas dessa pessoa passam a mostrar o nome novo (docs/REGRAS.md, 3.6).

    O nome fica guardado em cada reserva (campo professor); sem isto, a Agenda mostrava o nome antigo.
    Saves que não mexem no nome (ex.: último acesso, no login) não fazem nada.
    """
    if created or (update_fields is not None and not CAMPOS_DO_NOME & set(update_fields)):
        return
    from .models import Agendamento
    from .usuarios import nome_exibicao
    nome = nome_exibicao(instance)[:100]
    Agendamento.objects.filter(usuario=instance).exclude(professor=nome).update(professor=nome)
