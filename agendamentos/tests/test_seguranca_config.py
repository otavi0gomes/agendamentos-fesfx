"""Configurações de segurança que valem fora dos testes (os testes usam um hash rápido)"""

import importlib
import os
from unittest import mock

from django.contrib.auth.hashers import check_password, identify_hasher, make_password
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches, reverse


def _base(**env):
    """Carrega core/settings/base.py de novo com estas variáveis de ambiente"""
    with mock.patch.dict(os.environ, env):
        import core.settings.base as base
        return importlib.reload(base)


class ConfiguracaoDeSegurancaTest(SimpleTestCase):
    def tearDown(self):
        _base()

    def test_senhas_com_argon2_e_antigas_ainda_valem(self):
        base = _base()
        self.assertEqual(base.PASSWORD_HASHERS[0], 'django.contrib.auth.hashers.Argon2PasswordHasher')
        self.assertIn('django.contrib.auth.hashers.PBKDF2PasswordHasher', base.PASSWORD_HASHERS)
        with self.settings(PASSWORD_HASHERS=base.PASSWORD_HASHERS):
            nova = make_password('uma-senha-qualquer-123')
            self.assertEqual(identify_hasher(nova).algorithm, 'argon2')
            antiga = make_password('outra-senha-456', hasher='pbkdf2_sha256')
            self.assertTrue(check_password('outra-senha-456', antiga))

    def test_mysql_em_modo_estrito(self):
        base = _base(DB_ENGINE='django.db.backends.mysql')
        opcoes = base.DATABASES['default']['OPTIONS']
        self.assertIn('STRICT_TRANS_TABLES', opcoes['init_command'])
        self.assertEqual(opcoes['charset'], 'utf8mb4')

    def test_endereco_do_admin_configuravel(self):
        self.assertEqual(_base().ADMIN_URL, 'admin/')
        self.assertEqual(_base(ADMIN_URL='/painel-interno/').ADMIN_URL, 'painel-interno/')


class EnderecoDoAdminTest(SimpleTestCase):
    def tearDown(self):
        clear_url_caches()
        import core.urls
        importlib.reload(core.urls)

    @override_settings(ADMIN_URL='painel-interno/')
    def test_admin_no_endereco_escolhido(self):
        import core.urls
        importlib.reload(core.urls)
        clear_url_caches()
        self.assertEqual(reverse('admin:index'), '/painel-interno/')
