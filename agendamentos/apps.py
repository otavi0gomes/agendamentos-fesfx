from django.apps import AppConfig
from django.db.models.signals import post_migrate


class AgendamentosConfig(AppConfig):
    name = 'agendamentos'
    verbose_name = 'Agendamentos'

    def ready(self):
        from .permissoes_pt import traduzir_permissoes

        # Roda depois de cada migrate (inclusive o que cria o banco dos testes)
        post_migrate.connect(traduzir_permissoes, dispatch_uid='agendamentos.traduzir_permissoes')
