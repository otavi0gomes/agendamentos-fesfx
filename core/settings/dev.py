from django.core.management.utils import get_random_secret_key

from .base import *  # noqa: F401,F403
from .base import SECRET_KEY, os

DEBUG = True

# Sem DJANGO_SECRET_KEY no .env, gera uma chave por execução (as sessões
# caem a cada reinício do servidor, o que é aceitável em desenvolvimento)
SECRET_KEY = SECRET_KEY or get_random_secret_key()

# Em desenvolvimento os e-mails (inclusive o código de acesso) aparecem no terminal,
# a não ser que EMAIL_PROVEDOR ou EMAIL_BACKEND sejam definidos no .env para testar o envio real
if not (os.environ.get('EMAIL_PROVEDOR') or os.environ.get('EMAIL_BACKEND')):
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
