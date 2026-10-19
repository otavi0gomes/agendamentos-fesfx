import secrets

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from ...usuarios import normalizar_email, separar_nome


class Command(BaseCommand):
    help = 'Cria um professor de teste (entra com o e-mail) para uso em desenvolvimento'

    def add_arguments(self, parser):
        parser.add_argument('--email', default='teste@example.com', help='E-mail usado para entrar')
        parser.add_argument('--nome', default='Professor Teste')
        parser.add_argument('--senha', help='Se omitida, uma senha aleatória é gerada e exibida')

    def handle(self, *args, **opcoes):
        email = normalizar_email(opcoes['email'])
        if User.objects.filter(email__iexact=email).exists():
            self.stdout.write(self.style.WARNING(f'Já existe uma conta com o e-mail "{email}".'))
            return

        senha = opcoes['senha'] or secrets.token_urlsafe(12)
        nome, sobrenome = separar_nome(opcoes['nome'])
        usuario = User.objects.create_user(
            username=email, email=email, password=senha, first_name=nome, last_name=sobrenome,
        )
        usuario.groups.add(Group.objects.get(name=settings.GRUPO_PROFESSORES))
        self.stdout.write(self.style.SUCCESS(f'Professor "{email}" criado (entra com este e-mail).'))
        if not opcoes['senha']:
            self.stdout.write(f'Senha gerada: {senha}')
