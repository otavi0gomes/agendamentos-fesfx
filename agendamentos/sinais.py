"""Reações automáticas do banco"""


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
