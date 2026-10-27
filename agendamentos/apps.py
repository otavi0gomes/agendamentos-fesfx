from django.apps import AppConfig
from django.db.models.signals import post_delete, post_migrate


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

        from .sinais import avisar_interessados
        post_delete.connect(avisar_interessados, sender='agendamentos.Agendamento', dispatch_uid='agendamentos.avisar_interessados')
