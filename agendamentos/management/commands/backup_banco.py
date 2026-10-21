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


class Command(BaseCommand):
    help = 'Faz uma cópia de segurança do banco e mantém só as mais recentes'

    def add_arguments(self, parser):
        parser.add_argument('--pasta', help='Onde guardar (padrão: BACKUP_PASTA ou backups/)')
        parser.add_argument('--manter', type=int, help='Quantas cópias manter (padrão: BACKUP_MANTER ou 7)')

    def handle(self, *args, **opcoes):
        destino = fazer_backup(opcoes.get('pasta'), opcoes.get('manter'))
        self.stdout.write(self.style.SUCCESS(f'Backup criado: {destino}'))
