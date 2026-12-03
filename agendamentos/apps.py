from django.apps import AppConfig
from django.db.models.signals import post_delete, post_migrate, post_save


class AgendamentosConfig(AppConfig):
    name = 'agendamentos'
    verbose_name = 'Agendamentos'

    def ready(self):
        from .permissoes_pt import traduzir_permissoes

        # Roda depois de cada migrate (inclusive o que cria o banco dos testes)
        post_migrate.connect(traduzir_permissoes, dispatch_uid='agendamentos.traduzir_permissoes')

        from django.contrib.auth.signals import user_logged_in
        from .confirmar_uso import marcar_no_login
        user_logged_in.connect(marcar_no_login, dispatch_uid='agendamentos.confirmar_uso')
        from .turmas_obrigatorias import marcar_no_login as marcar_turmas
        user_logged_in.connect(marcar_turmas, dispatch_uid='agendamentos.turmas_obrigatorias')

        from .sinais import atualizar_nome_nas_reservas, avisar_interessados
        post_delete.connect(avisar_interessados, sender='agendamentos.Agendamento', dispatch_uid='agendamentos.avisar_interessados')
        # Nome da conta mudou: as reservas da pessoa mostram o nome novo
        post_save.connect(atualizar_nome_nas_reservas, sender='auth.User', dispatch_uid='agendamentos.nome_nas_reservas')
