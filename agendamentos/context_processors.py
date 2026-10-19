from django.conf import settings

from .permissoes import pode_agendar, pode_ver_todos


def permissoes(request):
    """Disponibiliza nos templates a versão do sistema e o que o usuário logado pode fazer"""
    usuario = getattr(request, 'user', None)
    logado = bool(usuario and usuario.is_authenticated)
    return {
        'pode_agendar': logado and pode_agendar(usuario),
        'pode_ver_todos': logado and pode_ver_todos(usuario),
        'versao': settings.VERSAO,
    }
