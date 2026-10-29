from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Envia um e-mail de teste para conferir a configuração (o código de acesso depende dela)'

    def add_arguments(self, parser):
        parser.add_argument('destino', help='Endereço que vai receber o e-mail de teste')

    def handle(self, *args, **opcoes):
        self.stdout.write(f'Provedor: {settings.EMAIL_PROVEDOR}  |  Backend: {settings.EMAIL_BACKEND}')
        self.stdout.write(f'Remetente: {settings.DEFAULT_FROM_EMAIL}')
        if settings.EMAIL_PROVEDOR == 'smtp' and 'smtp' in settings.EMAIL_BACKEND:
            self.stdout.write(f'Servidor SMTP: {settings.EMAIL_HOST}:{settings.EMAIL_PORT} (TLS: {settings.EMAIL_USE_TLS})')
        try:
            enviados = send_mail(
                'Teste do Sistema de Agendamentos FESFX',
                'Se você recebeu esta mensagem, o envio de e-mail está funcionando e o código de acesso vai chegar.\n',
                None,
                [opcoes['destino']],
            )
        except Exception as erro:  # noqa: BLE001 - mostra qualquer falha de envio de forma legível
            raise CommandError(
                f'Falha ao enviar: {erro.__class__.__name__}: {erro}\n'
                'Confira as variáveis de e-mail no .env (veja docs/PUBLICAR_PYTHONANYWHERE.md).'
            )
        if not enviados:
            raise CommandError('O provedor não aceitou a mensagem.')
        self.stdout.write(self.style.SUCCESS(
            f'E-mail enviado para {opcoes["destino"]}. Confira a caixa de entrada e o spam.'
        ))
