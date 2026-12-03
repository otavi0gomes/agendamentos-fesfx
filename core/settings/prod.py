from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403
from .base import ALLOWED_HOSTS, MIDDLEWARE, SECRET_KEY, env_bool, env_list, os

DEBUG = False

if not SECRET_KEY:
    raise ImproperlyConfigured('Defina DJANGO_SECRET_KEY no .env para rodar em produção.')

# ----- HTTPS -----
# No PythonAnywhere o HTTPS é feito na frente da aplicação ("Force HTTPS" na aba Web)
# e o pedido chega com X-Forwarded-Proto. Por isso o redirecionamento fica desligado
# por padrão e o Django confia no cabeçalho do proxy para saber que a conexão é segura.
SECURE_SSL_REDIRECT = env_bool('SECURE_SSL_REDIRECT', False)
if env_bool('CONFIAR_PROXY_HTTPS', True):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(os.environ.get('SECURE_HSTS_SECONDS', '31536000'))
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool('SECURE_HSTS_INCLUDE_SUBDOMAINS', False)
SECURE_HSTS_PRELOAD = env_bool('SECURE_HSTS_PRELOAD', False)
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'

# Formulários enviados de https://<domínio> (sem isso o Django recusa com erro 403)
CSRF_TRUSTED_ORIGINS = env_list(
    'CSRF_TRUSTED_ORIGINS',
    ','.join(f'https://{host}' for host in ALLOWED_HOSTS if host not in ('localhost', '127.0.0.1')),
)

# ----- Arquivos estáticos (CSS, JS, logo) servidos pelo WhiteNoise -----
MIDDLEWARE = [MIDDLEWARE[0], 'whitenoise.middleware.WhiteNoiseMiddleware', *MIDDLEWARE[1:]]
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}

# ----- Cache no banco: o limite de tentativas de login vale para todos os processos -----
# Criar a tabela uma vez com: python manage.py createcachetable
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'cache_agendamentos',
    }
}

# ----- Erros vão para o log do servidor (no PythonAnywhere: "error log" na aba Web) -----
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {'class': 'logging.StreamHandler'},
        # ... e também chegam por e-mail (sem as senhas e os dados da sessão): para ADMINS do .env ou,
        # sem ele, para os administradores do sistema; o mesmo erro, no máximo a cada 30 minutos
        'email_admins': {'class': 'agendamentos.avisos_de_erro.AvisoDeErroHandler', 'level': 'ERROR'},
    },
    'loggers': {
        'django': {'handlers': ['console'], 'level': os.environ.get('LOG_NIVEL', 'WARNING')},
        'django.request': {'handlers': ['console', 'email_admins'], 'level': 'ERROR', 'propagate': False},
        # Falhas fora das páginas: envio de avisos em segundo plano, tarefa diária, chamados
        'agendamentos': {'handlers': ['console', 'email_admins'], 'level': 'ERROR', 'propagate': False},
    },
}
