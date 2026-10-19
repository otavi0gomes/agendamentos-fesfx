from django.conf import settings


def pode_agendar(usuario):
    """Superusuários e membros do grupo Professores podem criar agendamentos"""
    if usuario.is_superuser:
        return True
    return usuario.groups.filter(name=settings.GRUPO_PROFESSORES).exists()


def pode_criar_recorrencia(usuario):
    return usuario.is_superuser


def pode_ver_todos(usuario):
    """Coordenação (staff) vê e gerencia os agendamentos de todos"""
    return usuario.is_superuser or usuario.is_staff


def pode_alterar(usuario, agendamento):
    return agendamento.usuario_id == usuario.id or pode_ver_todos(usuario)
