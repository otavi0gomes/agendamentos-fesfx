from django.conf import settings


def pode_agendar(usuario):
    """Administrador, coordenação (staff) e membros do grupo Professores criam reservas"""
    if usuario.is_superuser or usuario.is_staff:
        return True
    return usuario.groups.filter(name=settings.GRUPO_PROFESSORES).exists()


def turmas_permitidas(usuario):
    """As turmas ativas do ano atual em diante ligadas à pessoa (Usuários → Editar), ou None se ela vê todas.

    O administrador sempre vê todas; sem nenhuma turma ligada que ainda valha, também (para não
    ficar sem poder reservar na virada do ano).
    """
    if not usuario or not usuario.is_authenticated or usuario.is_superuser:
        return None
    from django.utils import timezone
    from .models import PerfilUsuario
    ids = set(PerfilUsuario.turmas.through.objects.filter(
        perfilusuario__usuario=usuario, turma__ativo=True, turma__ano__gte=timezone.localdate().year,
    ).values_list('turma_id', flat=True))
    return ids or None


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


def pode_atender_chamados(usuario):
    """Equipe de Tecnologia Educacional e administrador: assumem, resolvem e fecham chamados"""
    if not usuario or not usuario.is_authenticated:
        return False
    return usuario.is_superuser or usuario.groups.filter(name=settings.GRUPO_TECNOLOGIA).exists()


def pode_ver_chamados(usuario):
    """Quem vê todos os chamados das salas: a equipe, o administrador e a coordenação (só ver)"""
    return pode_atender_chamados(usuario) or bool(usuario and usuario.is_authenticated and usuario.is_staff)
