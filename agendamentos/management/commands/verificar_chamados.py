"""Avisa os chamados que passaram a estar atrasados (e-mail para a equipe e push para quem acompanha).

    python manage.py verificar_chamados

No PythonAnywhere: aba Tasks, tarefa de hora em hora (Hourly). Cada prazo vencido é avisado uma vez só.
Com alguém da equipe com o sistema aberto, a verificação também roda a cada 2 minutos, sem esperar a hora.
"""
from django.core.management.base import BaseCommand

from ...services.chamados import avisar_atrasos


class Command(BaseCommand):
    help = 'Avisa por e-mail e push os chamados que passaram a estar atrasados'

    def handle(self, *args, **opcoes):
        total = avisar_atrasos()
        self.stdout.write(f'Chamados atrasados avisados agora: {total}.')
