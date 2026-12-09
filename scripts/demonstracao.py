"""Site de demonstração, para apresentar o sistema sem mexer nos dados reais.

Roda o sistema no próprio computador com um banco separado (demonstracao.sqlite3, fora do git), a faixa
"DEMONSTRAÇÃO" no topo de todas as páginas, entrada sem o código por e-mail e os e-mails só em emails_dev/.

    python scripts/demonstracao.py preparar            banco novo com ~4 meses de dados de exemplo (apaga o anterior)
    python scripts/demonstracao.py createsuperuser     cria a sua conta de administrador (você digita a senha)
    python scripts/demonstracao.py runserver 8010      abre em http://127.0.0.1:8010
    python scripts/demonstracao.py <comando>           qualquer outro comando do manage.py, no banco da demonstração
"""
import os
import sys
from pathlib import Path

PROJETO = Path(__file__).resolve().parent.parent
BANCO = PROJETO / 'demonstracao.sqlite3'

# Valem mais que o .env do projeto (o .env não sobrescreve o que já existe no ambiente)
os.environ.update({
    'DJANGO_SETTINGS_MODULE': 'core.settings.dev',
    'DB_ENGINE': 'django.db.backends.sqlite3',
    'DB_NAME': str(BANCO),
    'AMBIENTE_AVISO': 'DEMONSTRAÇÃO',
    'MFA_ATIVO': 'false',
    'EMAIL_PROVEDOR': '',
    'EMAIL_BACKEND': '',
})
sys.path.insert(0, str(PROJETO))
os.chdir(PROJETO)


def main(argumentos):
    from django.core.management import execute_from_command_line
    if argumentos[:1] == ['preparar']:
        if BANCO.exists():
            BANCO.unlink()
        execute_from_command_line(['manage.py', 'migrate', '--noinput', '-v', '0'])
        execute_from_command_line(['manage.py', 'popular_demo', '--apresentacao', *argumentos[1:]])
        print('\nPronto. Agora crie a sua conta (python scripts/demonstracao.py createsuperuser)'
              ' e abra o site (python scripts/demonstracao.py runserver 8010).')
        return
    execute_from_command_line(['manage.py', *argumentos])


if __name__ == '__main__':
    main(sys.argv[1:] or ['help'])
