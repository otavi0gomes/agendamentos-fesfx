"""Limite de tentativas de login, para dificultar ataques de força bruta"""

from django.conf import settings
from django.core.cache import cache


def _ip(request):
    return request.META.get('REMOTE_ADDR', 'desconhecido')


def _chaves(request, username):
    username = (username or '').strip().lower()
    return f'login-falhas:{username}:{_ip(request)}', f'login-falhas-ip:{_ip(request)}'


def esta_bloqueado(request, username):
    chave_usuario, chave_ip = _chaves(request, username)
    limite = settings.LOGIN_MAX_TENTATIVAS
    # Um mesmo IP tentando vários usuários também é bloqueado, com limite maior
    return cache.get(chave_usuario, 0) >= limite or cache.get(chave_ip, 0) >= limite * 4


def registrar_falha(request, username):
    timeout = settings.LOGIN_BLOQUEIO_MINUTOS * 60
    for chave in _chaves(request, username):
        cache.add(chave, 0, timeout)
        try:
            cache.incr(chave)
        except ValueError:
            cache.set(chave, 1, timeout)


def limpar_falhas(request, username):
    cache.delete(_chaves(request, username)[0])


# ----- Registro de segurança -----

def registrar(request, tipo, usuario=None, alvo='', detalhe=''):
    """Grava um evento no registro de segurança. Nunca derruba a tela: se falhar, só avisa no log."""
    import logging
    from ..models import EventoSeguranca
    try:
        if usuario is None and request is not None and getattr(request, 'user', None) is not None \
                and request.user.is_authenticated:
            usuario = getattr(request, 'usuario_real', None) or request.user
        EventoSeguranca.objects.create(
            tipo=tipo, usuario=usuario, alvo=(alvo or '')[:150], detalhe=(detalhe or '')[:200],
            ip=_ip(request)[:45] if request is not None else '',
        )
    except Exception:  # noqa: BLE001 - o registro não pode impedir o login nem o backup
        logging.getLogger(__name__).exception('Não foi possível gravar o evento de segurança %s', tipo)


def registrar_bloqueio_uma_vez(request, username):
    """Durante um bloqueio, cada nova tentativa não vira uma linha nova: grava só a primeira"""
    from ..models import EventoSeguranca
    chave = f'bloqueio-registrado:{(username or "").strip().lower()}:{_ip(request)}'
    if cache.add(chave, 1, settings.LOGIN_BLOQUEIO_MINUTOS * 60):
        registrar(request, EventoSeguranca.BLOQUEIO, alvo=username,
                  detalhe=f'{settings.LOGIN_MAX_TENTATIVAS} tentativas erradas; bloqueado por {settings.LOGIN_BLOQUEIO_MINUTOS} min')


def apagar_antigos():
    """Apaga o que passou de 180 dias (tarefa diária). Devolve quantos apagou."""
    from datetime import timedelta
    from django.utils import timezone
    from ..models import EventoSeguranca
    limite = timezone.now() - timedelta(days=EventoSeguranca.DIAS_GUARDADOS)
    return EventoSeguranca.objects.filter(quando__lt=limite).delete()[0]
