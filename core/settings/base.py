"""
Configurações comuns a todos os ambientes.

Os ambientes ficam em módulos próprios:
- core.settings.dev   desenvolvimento local (padrão do manage.py)
- core.settings.prod  produção (padrão do wsgi/asgi)
- core.settings.test  testes automatizados (SQLite em memória)

Valores sensíveis vêm do arquivo .env na raiz do projeto.
"""

import os
from pathlib import Path

from django.utils.csp import CSP
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent

load_dotenv(BASE_DIR / '.env')


def env_bool(nome, padrao=False):
    return os.environ.get(nome, str(padrao)).strip().lower() in ('1', 'true', 'sim', 'yes')


def env_list(nome, padrao=''):
    return [item.strip() for item in os.environ.get(nome, padrao).split(',') if item.strip()]


SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')

DEBUG = False

ALLOWED_HOSTS = env_list('ALLOWED_HOSTS', 'localhost,127.0.0.1')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'agendamentos',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'agendamentos.cabecalhos.CabecalhosDeSegurancaMiddleware',
    'django.middleware.csp.ContentSecurityPolicyMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    # Modo "Ver como" do administrador (precisa vir depois do login e das mensagens)
    'agendamentos.ver_como.VerComoMiddleware',
    # Confirmar o uso das aulas recentes antes de seguir (só logo depois do login)
    'agendamentos.turmas_obrigatorias.TurmasObrigatoriasMiddleware',
    'agendamentos.confirmar_uso.ConfirmarUsoMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.csp',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'agendamentos.context_processors.permissoes',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': os.environ.get('DB_ENGINE', 'django.db.backends.mysql'),
        'NAME': os.environ.get('DB_NAME', 'agenda_db'),
        'USER': os.environ.get('DB_USER', 'root'),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '3306'),
        # Reaproveita a conexão por até 4 min (o MySQL do PythonAnywhere fecha as ociosas em 5 min)
        'CONN_MAX_AGE': int(os.environ.get('DB_CONN_MAX_AGE', '240')),
        'CONN_HEALTH_CHECKS': True,
    }
}
if 'mysql' in DATABASES['default']['ENGINE']:
    # Acentos e emojis em qualquer servidor MySQL, mesmo que o banco tenha sido criado com latin1
    DATABASES['default']['OPTIONS'] = {
        'charset': 'utf8mb4',
        # Modo estrito: texto grande demais ou data inválida dão erro, em vez de serem cortados sem aviso
        # (acrescentado aos modos que o servidor já usa, sem tirar nenhum)
        'init_command': "SET sql_mode=CONCAT_WS(',', @@SESSION.sql_mode, 'STRICT_TRANS_TABLES')",
    }
elif 'sqlite' in DATABASES['default']['ENGINE']:
    # SQLite: um arquivo só (usado no PythonAnywhere gratuito, que não oferece MySQL).
    # Caminho relativo vale a partir da pasta do projeto.
    nome = Path(os.environ.get('DB_NAME', 'db.sqlite3'))
    DATABASES['default']['NAME'] = nome if nome.is_absolute() else BASE_DIR / nome
    DATABASES['default'].pop('CONN_MAX_AGE')
    DATABASES['default']['OPTIONS'] = {
        # Quem grava pega a vez logo no início da transação e os outros esperam até
        # 20 s, em vez de falhar com "database is locked" quando duas pessoas salvam juntas
        'transaction_mode': 'IMMEDIATE',
        'timeout': 20,
    }

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Senhas guardadas com Argon2 (o mais resistente a quem tentar adivinhar a partir do banco).
# As senhas antigas (PBKDF2) continuam valendo e são convertidas no próximo login de cada pessoa.
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.Argon2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
    'django.contrib.auth.hashers.ScryptPasswordHasher',
]

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'pt-br'
TIME_ZONE = 'America/Sao_Paulo'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Política de segurança de conteúdo (CSP): o navegador só executa scripts e carrega
# estilos/fontes dos endereços abaixo. Um script injetado numa página (ex.: por um
# campo mal escapado) não roda. O único script escrito no HTML (tema) leva o nonce.
SECURE_CSP = {
    'default-src': [CSP.SELF],
    'script-src': [CSP.SELF, CSP.NONCE, 'https://cdnjs.cloudflare.com'],
    # A fonte Poppins fica no próprio sistema (static/agendamentos/fontes/): estilos e fontes só daqui
    'style-src': [CSP.SELF],
    'font-src': [CSP.SELF],
    'img-src': [CSP.SELF, 'data:'],
    'connect-src': [CSP.SELF],
    'object-src': [CSP.NONE],
    'base-uri': [CSP.SELF],
    'form-action': [CSP.SELF],
    'frame-ancestors': [CSP.NONE],
}

# Sessão: computadores da escola são compartilhados. A sessão termina ao fechar o
# navegador e também depois de SESSAO_HORAS sem uso (cada página aberta renova o prazo).
SESSION_COOKIE_AGE = int(os.environ.get('SESSAO_HORAS', '8')) * 3600
SESSION_EXPIRE_AT_BROWSER_CLOSE = env_bool('SESSAO_FECHA_COM_NAVEGADOR', True)
SESSION_SAVE_EVERY_REQUEST = True

# Login pelo e-mail; nome de usuário só para o administrador
AUTHENTICATION_BACKENDS = ['agendamentos.backends.EmailOuUsuarioBackend']

LOGIN_URL = 'login'
# Endereço das telas internas do Django (padrão admin/). Um nome menos óbvio afasta robôs que procuram /admin/.
ADMIN_URL = os.environ.get('ADMIN_URL', 'admin').strip('/') + '/'
LOGIN_REDIRECT_URL = 'home'
LOGOUT_REDIRECT_URL = 'login'

# E-mail (recuperação de senha e avisos). Em dev as mensagens vão para o console.
#
# EMAIL_PROVEDOR escolhe como os e-mails saem:
#   smtp     servidor SMTP (padrão; ex.: Gmail com "senha de app", e-mail da escola)
#   brevo    API do Brevo (plano gratuito; útil onde o SMTP é bloqueado)
#   mailgun  API do Mailgun (exige domínio próprio)
#   console  imprime no terminal (desenvolvimento)
EMAIL_PROVEDOR = os.environ.get('EMAIL_PROVEDOR', 'smtp').strip().lower()
_BACKENDS_EMAIL = {
    'smtp': 'django.core.mail.backends.smtp.EmailBackend',
    'brevo': 'anymail.backends.brevo.EmailBackend',
    'mailgun': 'anymail.backends.mailgun.EmailBackend',
    'console': 'django.core.mail.backends.console.EmailBackend',
}
EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND') or _BACKENDS_EMAIL.get(EMAIL_PROVEDOR, _BACKENDS_EMAIL['smtp'])
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'localhost')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_TLS = env_bool('EMAIL_USE_TLS', True)
# Sem isso, um servidor de e-mail fora do ar deixaria o login travado esperando
EMAIL_TIMEOUT = int(os.environ.get('EMAIL_TIMEOUT', '15'))
ANYMAIL = {
    'BREVO_API_KEY': os.environ.get('BREVO_API_KEY', ''),
    'MAILGUN_API_KEY': os.environ.get('MAILGUN_API_KEY', ''),
    'MAILGUN_SENDER_DOMAIN': os.environ.get('MAILGUN_SENDER_DOMAIN', ''),
}
# Remetente: precisa ser um endereço aceito pelo provedor (no Gmail, a própria conta)
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'no-reply@csfx.com')
SERVER_EMAIL = DEFAULT_FROM_EMAIL
# Quem recebe um e-mail quando o site dá erro (500), separados por vírgula. Vazio: os administradores do sistema.
ADMINS = env_list('ADMINS', '')

# Avisos por e-mail saem em segundo plano, sem atrasar a tela (ver agendamentos/services/envio.py)
EMAIL_EM_SEGUNDO_PLANO = env_bool('EMAIL_EM_SEGUNDO_PLANO', True)

# Proteção contra força bruta no login
LOGIN_MAX_TENTATIVAS = int(os.environ.get('LOGIN_MAX_TENTATIVAS', '5'))
LOGIN_BLOQUEIO_MINUTOS = int(os.environ.get('LOGIN_BLOQUEIO_MINUTOS', '15'))
# A mesma conta de qualquer rede, e a rede inteira (a escola toda sai pelo mesmo endereço)
LOGIN_MAX_POR_CONTA = int(os.environ.get('LOGIN_MAX_POR_CONTA', '15'))
LOGIN_MAX_POR_REDE = int(os.environ.get('LOGIN_MAX_POR_REDE', '100'))

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

# Verificação em duas etapas (código enviado por e-mail no login)
MFA_ATIVO = env_bool('MFA_ATIVO', True)
MFA_CODIGO_MINUTOS = int(os.environ.get('MFA_CODIGO_MINUTOS', '10'))
MFA_MAX_TENTATIVAS = int(os.environ.get('MFA_MAX_TENTATIVAS', '5'))
MFA_REENVIO_SEGUNDOS = int(os.environ.get('MFA_REENVIO_SEGUNDOS', '60'))
MFA_MAX_CODIGOS_POR_HORA = int(os.environ.get('MFA_MAX_CODIGOS_POR_HORA', '6'))
MFA_CONFIAR_DIAS = int(os.environ.get('MFA_CONFIAR_DIAS', '30'))

# Cadastro aberto: só aceita e-mails destes domínios (ex.: csfx.com.br,escola.org).
# Vazio = qualquer domínio.
CADASTRO_DOMINIOS = [d.lower().lstrip('@') for d in env_list('CADASTRO_DOMINIOS', '')]

# Dias da semana em que a escola fecha e não há reservas (0 = segunda ... 6 = domingo)
DIAS_FECHADOS = [int(dia) for dia in env_list('DIAS_FECHADOS', '6')]

# Até quantos dias à frente professores e coordenação podem reservar (o administrador não tem limite)
RESERVA_MAX_DIAS = int(os.environ.get('RESERVA_MAX_DIAS', '60'))

# Hoje, o horário deixa de aceitar reserva quando começa (true) ou só quando termina (false)
HORARIO_BLOQUEIA_AO_INICIAR = env_bool('HORARIO_BLOQUEIA_AO_INICIAR', True)

# Turno da noite: false esconde os horários noturnos da reserva, da Agenda e da página pública
NOTURNO_ATIVO = env_bool('NOTURNO_ATIVO', True)

# Lembrete por e-mail na véspera (enviado pela tarefa diária: python manage.py tarefas_diarias)
LEMBRETE_VESPERA = env_bool('LEMBRETE_VESPERA', True)
# Domingo: cada professor recebe as reservas da semana que começa
RESUMO_SEMANAL = env_bool('RESUMO_SEMANAL', True)
# Depois do backup diário, uma cópia compactada vai para o e-mail dos administradores
BACKUP_POR_EMAIL = env_bool('BACKUP_POR_EMAIL', True)

# Endereço do site, para os links nos e-mails enviados fora de uma página (lembrete, "avise-me")
SITE_URL = os.environ.get('SITE_URL', '').strip().rstrip('/')

# Página "Horários dos ambientes" (/agenda-publica/): mostra a ocupação sem login
AGENDA_PUBLICA = env_bool('AGENDA_PUBLICA', True)
# Ao entrar, quem tem aulas recentes sem "Usei/Não usei" precisa responder antes de seguir
CONFIRMAR_USO_NO_LOGIN = env_bool('CONFIRMAR_USO_NO_LOGIN', True)
# Professor sem turmas ligadas escolhe as suas no primeiro acesso (docs/REGRAS.md, Contas e acesso, 14)
TURMAS_NO_PRIMEIRO_ACESSO = env_bool('TURMAS_NO_PRIMEIRO_ACESSO', True)
# Lista de espera: minutos que um horário liberado fica guardado para o primeiro da fila
PRAZO_LISTA_ESPERA = int(os.environ.get('PRAZO_LISTA_ESPERA', '60'))
# Ligar os computadores antes da aula (Wake-on-LAN); Configurações → Regras vale mais
LIGAR_COMPUTADORES = os.environ.get('LIGAR_COMPUTADORES', 'False').lower() in ('1', 'true', 'sim', 'yes')
MINUTOS_LIGAR_ANTES = int(os.environ.get('MINUTOS_LIGAR_ANTES', '10'))
# Chave que o programa scripts/ligar_computadores.py usa para perguntar ao site o que ligar (vazio = desligado)
WOL_CHAVE = os.environ.get('WOL_CHAVE', '')
# Chave do programa scripts/tarefa_diaria_remota.py (computador da escola): roda a tarefa diária pelo site.
# Vazio = endereço desligado. Para contas sem tarefa agendada (PythonAnywhere gratuito).
TAREFAS_CHAVE = os.environ.get('TAREFAS_CHAVE', '')

# Ambiente que já vem escolhido na nova reserva (código do ambiente)
AMBIENTE_PADRAO = os.environ.get('AMBIENTE_PADRAO', 'LAB_INFO')

# Cópia de teste (homologação): o texto aparece numa faixa no topo de todas as páginas e no título
# da aba, para ninguém confundir com o site de verdade. Vazio no site publicado.
AMBIENTE_AVISO = os.environ.get('AMBIENTE_AVISO', '').strip()

# Nome do grupo cujos membros podem criar agendamentos
GRUPO_PROFESSORES = 'Professores'

# Grupo da equipe que atende os chamados das salas de aula (ver docs/REGRAS.md)
GRUPO_TECNOLOGIA = 'Tecnologia Educacional'
# Notificação push dos chamados (chega com o sistema fechado). Gere as chaves uma vez com
# python manage.py gerar_chaves_push e cole no .env. Sem as chaves, o push fica desligado
# (continuam o som e a notificação com uma página do sistema aberta).
WEBPUSH_CHAVE_PUBLICA = os.environ.get('WEBPUSH_CHAVE_PUBLICA', '')
WEBPUSH_CHAVE_PRIVADA = os.environ.get('WEBPUSH_CHAVE_PRIVADA', '')
# Chamados pelo QR das salas (sem login): máximo por rede. A escola toda sai pelo mesmo
# endereço de internet, por isso os limites são altos.
CHAMADOS_MAX_POR_HORA = int(os.environ.get('CHAMADOS_MAX_POR_HORA', '20'))
CHAMADOS_MAX_POR_DIA = int(os.environ.get('CHAMADOS_MAX_POR_DIA', '60'))

# Versão do sistema (ver CHANGELOG.md). Vai no endereço do CSS/JS para o
# navegador baixar os arquivos novos a cada versão em vez de usar o cache.
VERSAO = '0.89.7-alfa'
