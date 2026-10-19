"""
Django test settings for core project.
Herda de settings.py mas sobrescreve banco de dados para usar SQLite em testes.
"""

from .settings import *

# Use SQLite para testes
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',  # Usar banco em memória para testes rápidos
    }
}

# Desabilitar algumas middleware/features pesado em testes
DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1']
