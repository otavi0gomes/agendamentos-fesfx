from django.core.management.utils import get_random_secret_key

from .base import *  # noqa: F401,F403
from .base import SECRET_KEY, os

DEBUG = True

# Sem DJANGO_SECRET_KEY no .env, gera uma chave por execução (as sessões
# caem a cada reinício do servidor, o que é aceitável em desenvolvimento)
SECRET_KEY = SECRET_KEY or get_random_secret_key()

EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
