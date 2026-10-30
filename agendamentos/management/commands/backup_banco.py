"""Cópia de segurança do banco, guardando só as mais recentes.

SQLite (site publicado): copia o arquivo com a API de backup do próprio SQLite, que
funciona mesmo com o site no ar. MySQL (escola): usa o mysqldump, se estiver instalado.

Pasta: BACKUP_PASTA (padrão: backups/ na pasta do projeto). Quantas manter: BACKUP_MANTER (padrão 7).
"""
import os
import shutil
import sqlite3
import subprocess
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


def fazer_backup(pasta=None, manter=None):
    """Cria a cópia e apaga as antigas. Devolve o caminho do arquivo criado."""
    banco = settings.DATABASES['default']
    pasta = Path(pasta or os.environ.get('BACKUP_PASTA') or settings.BASE_DIR / 'backups')
    manter = int(manter or os.environ.get('BACKUP_MANTER') or 7)
    pasta.mkdir(parents=True, exist_ok=True)
    carimbo = timezone.localtime().strftime('%Y%m%d-%H%M%S')

    if 'sqlite' in banco['ENGINE']:
        destino = pasta / f'agendamentos-{carimbo}.sqlite3'
        origem = sqlite3.connect(str(banco['NAME']))
        copia = sqlite3.connect(str(destino))
        try:
            with copia:
                origem.backup(copia)
        finally:
            copia.close()
            origem.close()
        padrao = 'agendamentos-*.sqlite3'
    elif 'mysql' in banco['ENGINE']:
        # No Windows o MySQL costuma não estar no PATH: procura também na pasta de instalação
        mysqldump = (os.environ.get('MYSQLDUMP') or shutil.which('mysqldump')
                     or next(iter(sorted(Path('C:/Program Files/MySQL').glob('*/bin/mysqldump.exe'))), None))
        if not mysqldump:
            raise CommandError('mysqldump não encontrado. Instale o cliente do MySQL, informe o caminho em '
                               'MYSQLDUMP no .env ou faça o backup pelo Workbench.')
        destino = pasta / f'agendamentos-{carimbo}.sql'
        # A senha vai pela variável de ambiente, para não aparecer na lista de processos
        ambiente = {**os.environ, 'MYSQL_PWD': banco.get('PASSWORD') or ''}
        with open(destino, 'wb') as saida:
            subprocess.run(
                [str(mysqldump), '-h', banco.get('HOST') or 'localhost', '-P', str(banco.get('PORT') or 3306),
                 '-u', banco.get('USER') or 'root', '--single-transaction', banco['NAME']],
                stdout=saida, env=ambiente, check=True,
            )
        padrao = 'agendamentos-*.sql'
    else:
        raise CommandError(f'Banco sem backup automático: {banco["ENGINE"]}')

    # Os nomes levam data e hora, então a ordem alfabética é a ordem de criação
    for antigo in sorted(pasta.glob(padrao))[:-manter]:
        antigo.unlink()
    return destino


# Acima disso o e-mail sai sem anexo (o Gmail e a maioria dos servidores recusam mais de 20-25 MB)
MAX_ANEXO_MB = 15


def administradores_com_email():
    from django.contrib.auth.models import User
    return list(User.objects.filter(is_active=True, is_superuser=True).exclude(email='').order_by('pk'))


def enviar_backup_por_email(caminho):
    """Manda a cópia compactada (.zip) para cada administrador ativo. Devolve quantos e-mails saíram."""
    import io
    import zipfile
    from django.urls import reverse
    from ...models import EventoSeguranca
    from ...services import seguranca
    from ...services.avisos import link
    from ...services.envio import enviar_agora

    destinos = administradores_com_email()
    if not destinos:
        return 0
    caminho = Path(caminho)
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, 'w', zipfile.ZIP_DEFLATED) as pacote:
        pacote.write(caminho, caminho.name)
    conteudo = memoria.getvalue()
    tamanho_mb = len(conteudo) / (1024 * 1024)
    quando = timezone.localtime()
    endereco = link(reverse('manutencao'))
    tamanho = f'{tamanho_mb:.1f} MB'.replace('.', ',') if tamanho_mb >= 1 else f'{len(conteudo) // 1024 or 1} KB'
    if tamanho_mb <= MAX_ANEXO_MB:
        anexos = [(f'{caminho.stem}.zip', conteudo, 'application/zip')]
        corpo = (f'Segue a cópia do banco de {quando:%d/%m/%Y às %H:%M} ({tamanho} compactado).\n\n'
                 'Guarde este e-mail: se o servidor tiver problema, o sistema pode ser refeito a partir deste arquivo '
                 '(veja "Restaurar um backup" em docs/PUBLICAR_PYTHONANYWHERE.md).\n\n'
                 'O arquivo traz todas as contas e reservas. Não encaminhe para ninguém.\n')
    else:
        anexos = []
        corpo = (f'O backup de {quando:%d/%m/%Y às %H:%M} foi feito, mas ficou grande demais para o e-mail '
                 f'({tamanho} compactado). Baixe em Configurações → Backup.\n'
                 + (f'\n{endereco}\n' if endereco else ''))
    enviados = 0
    for admin in destinos:
        if enviar_agora(f'Backup do sistema de agendamentos — {quando:%d/%m/%Y}', corpo, [admin.email], anexos):
            enviados += 1
            seguranca.registrar(None, EventoSeguranca.BACKUP, usuario=admin, alvo=admin.email,
                                detalhe='Cópia enviada por e-mail' if anexos else 'Aviso por e-mail (arquivo grande demais)')
    return enviados


class Command(BaseCommand):
    help = 'Faz uma cópia de segurança do banco e mantém só as mais recentes'

    def add_arguments(self, parser):
        parser.add_argument('--pasta', help='Onde guardar (padrão: BACKUP_PASTA ou backups/)')
        parser.add_argument('--manter', type=int, help='Quantas cópias manter (padrão: BACKUP_MANTER ou 7)')

    def handle(self, *args, **opcoes):
        destino = fazer_backup(opcoes.get('pasta'), opcoes.get('manter'))
        self.stdout.write(self.style.SUCCESS(f'Backup criado: {destino}'))
