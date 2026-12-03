"""Confere se o backup mais recente volta de verdade (um backup que não abre não serve para nada).

    python manage.py testar_backup                  (o mais recente da pasta de backups)
    python manage.py testar_backup caminho/do/arquivo.sqlite3
    python manage.py testar_backup --email          (avisa os administradores se der problema)

SQLite (site publicado): abre uma CÓPIA do arquivo (o backup não é alterado), roda a verificação de
integridade do SQLite, confere se tem todas as tabelas e migrações do banco em uso e compara a
quantidade de registros das tabelas principais. MySQL (escola): confere se o arquivo .sql está
completo (começa, cria as tabelas e termina com "Dump completed").
A tarefa diária roda este teste aos domingos e avisa os administradores se algo estiver errado.
"""
import os
import shutil
import sqlite3
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

# Tabelas cujo número de registros é comparado com o banco em uso
TABELAS_PRINCIPAIS = ['auth_user', 'agendamentos_agendamento', 'agendamentos_turma', 'agendamentos_ambiente',
                      'agendamentos_historicoreserva', 'agendamentos_chamado']
# O backup pode ser de até um dia antes: aceita até esta fração a menos de registros
FOLGA = 0.2


def pasta_de_backups():
    return Path(os.environ.get('BACKUP_PASTA') or settings.BASE_DIR / 'backups')


def backup_mais_recente(pasta=None):
    pasta = Path(pasta or pasta_de_backups())
    arquivos = sorted(list(pasta.glob('agendamentos-*.sqlite3')) + list(pasta.glob('agendamentos-*.sql')))
    return arquivos[-1] if arquivos else None


def _contagens_atuais(tabelas):
    with connection.cursor() as cursor:
        existentes = set(connection.introspection.table_names(cursor))
        resultado = {}
        for tabela in tabelas:
            if tabela in existentes:
                cursor.execute(f'SELECT COUNT(*) FROM {connection.ops.quote_name(tabela)}')
                resultado[tabela] = cursor.fetchone()[0]
        return resultado, existentes


def _migracoes_atuais():
    with connection.cursor() as cursor:
        cursor.execute('SELECT app, name FROM django_migrations')
        return set(cursor.fetchall())


def testar_sqlite(arquivo):
    """Devolve (problemas, resumo)"""
    problemas, resumo = [], []
    with tempfile.TemporaryDirectory() as pasta:
        copia = Path(pasta) / 'copia.sqlite3'
        shutil.copyfile(arquivo, copia)
        banco = sqlite3.connect(str(copia))
        try:
            integridade = banco.execute('PRAGMA integrity_check').fetchone()[0]
            if integridade != 'ok':
                problemas.append(f'Verificação de integridade do SQLite falhou: {integridade}')
            tabelas = {linha[0] for linha in banco.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            atuais, existentes = _contagens_atuais(TABELAS_PRINCIPAIS)
            faltando = sorted(t for t in existentes if t not in tabelas and not t.startswith('sqlite_'))
            if faltando:
                problemas.append(f'Tabelas que faltam no backup: {", ".join(faltando[:10])}')
            if 'django_migrations' in tabelas:
                no_backup = set(banco.execute('SELECT app, name FROM django_migrations').fetchall())
                faltam = _migracoes_atuais() - no_backup
                if faltam:
                    problemas.append(f'{len(faltam)} migração(ões) do banco em uso não estão no backup '
                                     f'(backup anterior à última atualização?)')
            for tabela, atual in atuais.items():
                if tabela not in tabelas:
                    continue
                no_backup = banco.execute(f'SELECT COUNT(*) FROM "{tabela}"').fetchone()[0]
                resumo.append(f'{tabela}: {no_backup} no backup, {atual} agora')
                if atual and no_backup < atual * (1 - FOLGA):
                    problemas.append(f'{tabela}: o backup tem {no_backup} registros, e o banco em uso tem {atual}')
        finally:
            banco.close()
    return problemas, resumo


def testar_sql(arquivo):
    problemas = []
    tamanho = arquivo.stat().st_size
    if tamanho < 1024:
        problemas.append(f'O arquivo tem só {tamanho} bytes')
    with open(arquivo, 'rb') as dump:
        inicio = dump.read(4096).decode('utf-8', 'replace')
        dump.seek(max(0, tamanho - 4096))
        fim = dump.read().decode('utf-8', 'replace')
    if 'MySQL dump' not in inicio and 'MariaDB dump' not in inicio:
        problemas.append('O arquivo não começa como um backup do mysqldump')
    if 'Dump completed' not in fim:
        problemas.append('O backup terminou pela metade (falta "Dump completed" no fim)')
    with open(arquivo, 'rb') as dump:
        if b'CREATE TABLE' not in dump.read():
            problemas.append('O arquivo não cria nenhuma tabela')
    return problemas, [f'{tamanho / 1024 / 1024:.1f} MB']


def testar(arquivo):
    arquivo = Path(arquivo)
    if not arquivo.exists():
        return [f'Arquivo não encontrado: {arquivo}'], []
    if arquivo.suffix == '.sqlite3':
        return testar_sqlite(arquivo)
    if arquivo.suffix == '.sql':
        return testar_sql(arquivo)
    return [f'Tipo de backup desconhecido: {arquivo.name}'], []


def avisar_administradores(arquivo, problemas):
    from ...services.envio import enviar_agora
    from .backup_banco import administradores_com_email
    destinos = [u.email for u in administradores_com_email()]
    if not destinos:
        return False
    corpo = (f'O teste de restauração do backup encontrou problemas.\n\nArquivo: {arquivo}\n\n'
             + '\n'.join(f'- {p}' for p in problemas)
             + '\n\nConfira o backup (python manage.py backup_banco) antes que ele seja necessário.\n')
    return enviar_agora('Backup com problema', corpo, destinos)


class Command(BaseCommand):
    help = 'Confere se o backup mais recente (ou o informado) volta inteiro'

    def add_arguments(self, parser):
        parser.add_argument('arquivo', nargs='?', help='Arquivo de backup (padrão: o mais recente)')
        parser.add_argument('--email', action='store_true', help='Avisa os administradores se houver problema')

    def handle(self, *args, **opcoes):
        arquivo = opcoes['arquivo'] or backup_mais_recente()
        if not arquivo:
            problemas, resumo = [f'Nenhum backup em {pasta_de_backups()}'], []
        else:
            problemas, resumo = testar(arquivo)
        for linha in resumo:
            self.stdout.write(f'  {linha}')
        if problemas:
            if opcoes['email']:
                avisar_administradores(arquivo, problemas)
            raise CommandError('Backup com problema:\n' + '\n'.join(f'- {p}' for p in problemas))
        self.stdout.write(self.style.SUCCESS(f'Backup em ordem: {arquivo}'))
