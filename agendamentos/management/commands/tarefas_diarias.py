"""Tarefa agendada (no PythonAnywhere: aba Tasks, uma vez por dia, de preferência no fim da tarde).

1. Backup do banco (backup_banco).
2. Lembrete por e-mail com as reservas do próximo dia de aula (se ligado em Configurações).
3. Apaga os pedidos de "Avise-me se liberar" de dias que já passaram.
Uma etapa que falha não impede as outras; no fim, o comando avisa que houve falha.
"""
from collections import defaultdict
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from ...config import regras
from ...dias import proximo_dia_aberto
from ...models import Agendamento, EventoSeguranca, InteresseHorario
from ...services import seguranca
from ...services.avisos import avisar_lembrete
from .backup_banco import fazer_backup


def enviar_lembretes(data):
    """Um e-mail por professor com as reservas dele nessa data. Devolve quantos saíram."""
    por_dono = defaultdict(list)
    reservas = (Agendamento.objects.filter(data=data, usuario__isnull=False)
                .select_related('usuario', 'horario', 'ambiente', 'turma').order_by('horario__inicio'))
    for reserva in reservas:
        por_dono[reserva.usuario].append(reserva)
    return sum(1 for dono, lista in por_dono.items() if avisar_lembrete(dono, lista))


class Command(BaseCommand):
    help = 'Tarefas do dia: backup do banco, lembrete das reservas de amanhã e limpeza'

    def add_arguments(self, parser):
        parser.add_argument('--sem-backup', action='store_true', help='Não faz o backup')
        parser.add_argument('--sem-lembretes', action='store_true', help='Não envia os lembretes')

    def handle(self, *args, **opcoes):
        falhas = []
        hoje = timezone.localdate()

        if not opcoes['sem_backup']:
            try:
                self.stdout.write(f'Backup: {fazer_backup()}')
            except Exception as erro:  # noqa: BLE001 - segue para as outras tarefas
                falhas.append(f'backup ({erro})')

        if opcoes['sem_lembretes'] or not regras().lembrete_vespera:
            self.stdout.write('Lembretes: desligados.')
        else:
            try:
                dia = proximo_dia_aberto(hoje + timedelta(days=1))
                self.stdout.write(f'Lembretes de {dia:%d/%m/%Y}: {enviar_lembretes(dia)} e-mail(s).')
            except Exception as erro:  # noqa: BLE001
                falhas.append(f'lembretes ({erro})')

        apagados, _ = InteresseHorario.objects.filter(data__lt=hoje).delete()
        self.stdout.write(f'Avisos antigos apagados: {apagados}.')
        self.stdout.write(f'Registro de segurança com mais de {EventoSeguranca.DIAS_GUARDADOS} dias apagado: '
                          f'{seguranca.apagar_antigos()}.')

        if falhas:
            raise CommandError('Falhou: ' + '; '.join(falhas))
        self.stdout.write(self.style.SUCCESS('Tarefas do dia concluídas.'))
