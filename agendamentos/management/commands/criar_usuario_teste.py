import secrets

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Cria um usuário de teste (professor) para uso em desenvolvimento'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='teste')
        parser.add_argument('--email', default='teste@example.com')
        parser.add_argument('--senha', help='Se omitida, uma senha aleatória é gerada e exibida')

    def handle(self, *args, **opcoes):
        username = opcoes['username']
        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.WARNING(f'Usuário "{username}" já existe.'))
            return

        senha = opcoes['senha'] or secrets.token_urlsafe(12)
        User.objects.create_user(
            username=username,
            email=opcoes['email'],
            password=senha,
            first_name='Usuário Teste',
            is_staff=True,
        )
        self.stdout.write(self.style.SUCCESS(f'Usuário "{username}" criado.'))
        if not opcoes['senha']:
            self.stdout.write(f'Senha gerada: {senha}')
