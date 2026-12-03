import tempfile
from pathlib import Path

from .base import *  # noqa: F401,F403

DEBUG = False
SECRET_KEY = 'chave-apenas-para-testes'
ALLOWED_HOSTS = ['testserver', 'localhost', '127.0.0.1']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
        # Mesmas opções do SQLite de produção (PythonAnywhere gratuito)
        'OPTIONS': {'transaction_mode': 'IMMEDIATE', 'timeout': 20},
        # O banco dos testes fica num arquivo temporário (apagado no fim), não só na memória: assim o
        # servidor dos testes de ponta a ponta atende pedidos ao mesmo tempo (o sininho, a busca e o
        # aviso dos chamados), cada um com a sua conexão, como no site de verdade.
        'TEST': {'NAME': str(Path(tempfile.gettempdir()) / 'agendamentos_testes.sqlite3')},
    }
}

# Hash rápido para os testes não perderem tempo com PBKDF2
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
# Nos testes os avisos saem na hora, para aparecerem em mail.outbox
EMAIL_EM_SEGUNDO_PLANO = False
# Sem memória das configurações: cada teste lê o banco (ou o override_settings) na hora
CONFIG_SEGUNDOS_EM_MEMORIA = 0
# Relógio fixo nos testes (quarta-feira, 06:30); veja core/executor_testes.py
TEST_RUNNER = 'core.executor_testes.ExecutorComDataFixa'
# A confirmação de uso obrigatória fica desligada nos testes (os dela ligam com override_settings)
CONFIRMAR_USO_NO_LOGIN = False
# A escolha de turmas no primeiro acesso também (os testes dela ligam com override_settings)
TURMAS_NO_PRIMEIRO_ACESSO = False
