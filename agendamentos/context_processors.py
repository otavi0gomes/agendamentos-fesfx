from django.conf import settings

from .permissoes import pode_agendar


def permissoes(request):
    """Disponibiliza nos templates a versão do sistema e se o usuário pode criar agendamentos"""
    usuario = getattr(request, 'user', None)
    return {
        'pode_agendar': bool(usuario and usuario.is_authenticated and pode_agendar(usuario)),
        'versao': settings.VERSAO,
    }
