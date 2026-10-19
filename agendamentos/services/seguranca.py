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
