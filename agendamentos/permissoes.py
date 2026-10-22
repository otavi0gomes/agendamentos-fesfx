from django.conf import settings


def pode_agendar(usuario):
    """Administrador, coordenação (staff) e membros do grupo Professores criam reservas"""
    if usuario.is_superuser or usuario.is_staff:
        return True
    return usuario.groups.filter(name=settings.GRUPO_PROFESSORES).exists()


def pode_criar_recorrencia(usuario):
    return usuario.is_superuser


def pode_ver_todos(usuario):
    """Coordenação (staff) vê e gerencia os agendamentos de todos"""
    return usuario.is_superuser or usuario.is_staff


def pode_alterar(usuario, agendamento):
    return agendamento.usuario_id == usuario.id or pode_ver_todos(usuario)


def pode_excluir(usuario, agendamento):
    """Reservas que já aconteceram fazem parte do histórico: só a coordenação exclui"""
    if not pode_alterar(usuario, agendamento):
        return False
    return not agendamento.ja_passou or pode_ver_todos(usuario)
