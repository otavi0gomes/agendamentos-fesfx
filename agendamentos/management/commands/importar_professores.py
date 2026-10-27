"""Cadastra (ou atualiza) os professores a partir de uma lista de nomes.

Uma pessoa por linha, só o nome ou "nome; e-mail" (também aceita tabulação ou vírgula antes do e-mail):

    ANA MARIA DE SOUZA
    BRUNO CARVALHO; bruno.carvalho@csfx.com.br

    python manage.py importar_professores professores.txt
    python manage.py importar_professores professores.txt --mostrar   (só mostra, sem gravar)

- O nome é arrumado (Ana Maria de Souza) e a conta entra no grupo Professores.
- Quem já existe (mesmo nome, sem ligar para acento e maiúsculas, ou mesmo e-mail) é atualizado, não duplicado.
- Sem e-mail, a conta recebe um e-mail provisório (...@email-pendente.invalid), que não recebe nada:
  a pessoa aparece nas listas, mas só entra depois que o administrador colocar o e-mail certo em Usuários.
- Nenhum e-mail é enviado. O link para definir a senha sai pela tela Usuários.
"""
import re
import unicodedata

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ...forms_usuarios import grupo_professores
from ...models import PerfilUsuario
from ...usuarios import DOMINIO_PROVISORIO, normalizar_email, separar_nome
MINUSCULAS = {'de', 'da', 'do', 'das', 'dos', 'e', 'di', 'du'}
_EMAIL = re.compile(r'[^\s;,<>]+@[^\s;,<>]+\.[^\s;,<>]+')


def arrumar_nome(texto):
    """'ANA MARIA DE SOUZA.' -> 'Ana Maria de Souza'"""
    palavras = ' '.join(texto.replace('.', ' ').split()).lower().split(' ')
    return ' '.join(p if (i and p in MINUSCULAS) else p.capitalize() for i, p in enumerate(palavras) if p)


def chave(nome):
    """Para comparar nomes sem acento, maiúsculas nem espaços sobrando"""
    sem_acento = unicodedata.normalize('NFKD', nome).encode('ascii', 'ignore').decode()
    return ' '.join(sem_acento.lower().replace('.', ' ').split())


def email_provisorio(nome, usados):
    partes = chave(nome).split()
    base = '.'.join([partes[0], partes[-1]] if len(partes) > 1 else partes)
    base = re.sub(r'[^a-z0-9.]', '', base) or 'professor'
    candidato, n = f'{base}@{DOMINIO_PROVISORIO}', 2
    while candidato in usados:
        candidato, n = f'{base}{n}@{DOMINIO_PROVISORIO}', n + 1
    return candidato


def ler_linhas(texto):
    """[(nome, email ou '')] sem linhas vazias nem repetidas"""
    vistos, resultado = set(), []
    for linha in texto.splitlines():
        linha = linha.strip()
        if not linha or linha.startswith('#'):
            continue
        achado = _EMAIL.search(linha)
        email = normalizar_email(achado.group()) if achado else ''
        nome = arrumar_nome(re.sub(r'[;,\t]', ' ', linha.replace(achado.group(), '') if achado else linha))
        if nome and chave(nome) not in vistos:
            vistos.add(chave(nome))
            resultado.append((nome, email))
    return resultado


class Command(BaseCommand):
    help = 'Cadastra ou atualiza os professores a partir de uma lista de nomes (um por linha)'

    def add_arguments(self, parser):
        parser.add_argument('arquivo', help='Arquivo de texto (UTF-8) com um professor por linha')
        parser.add_argument('--mostrar', action='store_true', help='Só mostra o que faria, sem gravar')

    def handle(self, *args, **opcoes):
        try:
            with open(opcoes['arquivo'], encoding='utf-8-sig') as arquivo:
                linhas = ler_linhas(arquivo.read())
        except OSError as erro:
            raise CommandError(f'Não consegui ler o arquivo: {erro}')
        if not linhas:
            raise CommandError('O arquivo não tem nenhum nome.')

        grupo = grupo_professores()
        por_nome = {}
        for usuario in User.objects.all():
            por_nome.setdefault(chave(usuario.get_full_name()), usuario)
        usados = {e.lower() for e in User.objects.values_list('email', flat=True)}
        criados, atualizados, sem_email = [], [], 0

        with transaction.atomic():
            for nome, email in linhas:
                usuario = (User.objects.filter(email__iexact=email).first() if email else None) or por_nome.get(chave(nome))
                if usuario is None:
                    if not email:
                        email = email_provisorio(nome, usados)
                    elif email in usados:
                        self.stderr.write(f'{nome}: o e-mail {email} já é de outra conta; ficou de fora.')
                        continue
                    usuario = User(username=email, email=email)
                    usuario.set_unusable_password()
                    criados.append(nome)
                else:
                    trocar = email and usuario.email.endswith('@' + DOMINIO_PROVISORIO)
                    if trocar and email not in usados:
                        usados.discard(usuario.email)
                        usuario.email = email
                        if not usuario.is_superuser:
                            usuario.username = email
                    atualizados.append(nome)
                usados.add(usuario.email.lower())
                usuario.first_name, usuario.last_name = separar_nome(nome)
                usuario.is_active = True
                sem_email += usuario.email.endswith('@' + DOMINIO_PROVISORIO)
                if opcoes['mostrar']:
                    continue
                usuario.save()
                usuario.groups.add(grupo)
                # Conta criada pelo administrador: não precisa confirmar o e-mail (como em Usuários → Nova conta)
                PerfilUsuario.objects.update_or_create(usuario=usuario, defaults={'email_confirmado': True})
            if opcoes['mostrar']:
                transaction.set_rollback(True)

        prefixo = 'Faria: ' if opcoes['mostrar'] else ''
        self.stdout.write(self.style.SUCCESS(
            f'{prefixo}{len(criados)} professor(es) novo(s), {len(atualizados)} atualizado(s). '
            f'{sem_email} ainda com e-mail provisório (coloque o certo em Usuários para a pessoa poder entrar).'))
