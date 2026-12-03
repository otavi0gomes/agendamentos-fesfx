"""Backup do banco (comando backup_banco) e aviso de erro por e-mail"""
import shutil
import sqlite3
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase

from ..management.commands.backup_banco import fazer_backup


class BackupTests(SimpleTestCase):
    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.pasta, ignore_errors=True)
        self.banco = self.pasta / 'origem.sqlite3'
        with sqlite3.connect(self.banco) as con:
            con.execute('create table t (x)')
            con.execute("insert into t values ('reserva')")

    def configuracao(self):
        return {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': self.banco}}

    def test_copia_o_banco_sqlite(self):
        with mock.patch.dict(settings.DATABASES, self.configuracao()):
            destino = fazer_backup(self.pasta / 'copias', 7)
        with sqlite3.connect(destino) as con:
            self.assertEqual(con.execute('select x from t').fetchone(), ('reserva',))

    def test_mantem_so_as_mais_recentes(self):
        copias = self.pasta / 'copias'
        copias.mkdir()
        for n in range(5):
            (copias / f'agendamentos-2026010{n}-000000.sqlite3').write_text('antigo')
        with mock.patch.dict(settings.DATABASES, self.configuracao()):
            destino = fazer_backup(copias, 3)
        restantes = sorted(p.name for p in copias.iterdir())
        self.assertEqual(len(restantes), 3)
        self.assertIn(destino.name, restantes)
        self.assertNotIn('agendamentos-20260100-000000.sqlite3', restantes)


class AvisoDeErroTests(SimpleTestCase):
    def test_admins_vem_do_env(self):
        from core.settings.base import env_list
        with mock.patch.dict('os.environ', {'ADMINS': 'ti@escola.com, coord@escola.com'}):
            self.assertEqual(env_list('ADMINS'), ['ti@escola.com', 'coord@escola.com'])

    def test_producao_manda_erros_por_email(self):
        import importlib
        import os
        with mock.patch.dict(os.environ, {'DJANGO_SECRET_KEY': 'x' * 50}):
            prod = importlib.import_module('core.settings.prod')
        manipulador = prod.LOGGING['handlers']['email_admins']
        self.assertEqual(manipulador['class'], 'agendamentos.avisos_de_erro.AvisoDeErroHandler')
        self.assertIn('email_admins', prod.LOGGING['loggers']['django.request']['handlers'])
        # Falhas fora das páginas (avisos em segundo plano, tarefa diária) também chegam
        self.assertIn('email_admins', prod.LOGGING['loggers']['agendamentos']['handlers'])
