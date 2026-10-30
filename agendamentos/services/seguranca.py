"""Limite de tentativas de login, para dificultar ataques de força bruta"""

from django.conf import settings
from django.core.cache import cache


def _ip(request):
    return request.META.get('REMOTE_ADDR', 'desconhecido')


def _chaves(request, username):
    """Três contagens: a conta nesta rede, a conta em qualquer rede e a rede inteira"""
    username = (username or '').strip().lower()
    ip = _ip(request)
    return f'login-falhas:{username}:{ip}', f'login-falhas-conta:{username}', f'login-falhas-ip:{ip}'


def _limites():
    """(conta nesta rede, conta em qualquer rede, rede inteira).
    A escola toda sai pelo mesmo endereço: o limite da rede é bem maior, para os erros de
    uma pessoa não travarem a entrada das outras."""
    por_conta_e_rede = settings.LOGIN_MAX_TENTATIVAS
    return (por_conta_e_rede,
            getattr(settings, 'LOGIN_MAX_POR_CONTA', por_conta_e_rede * 3),
            getattr(settings, 'LOGIN_MAX_POR_REDE', por_conta_e_rede * 20))


def esta_bloqueado(request, username):
    return any(cache.get(chave, 0) >= limite for chave, limite in zip(_chaves(request, username), _limites()))


def registrar_falha(request, username):
    timeout = settings.LOGIN_BLOQUEIO_MINUTOS * 60
    for chave in _chaves(request, username):
        cache.add(chave, 0, timeout)
        try:
            cache.incr(chave)
        except ValueError:
            cache.set(chave, 1, timeout)


def limpar_falhas(request, username):
    """Senha certa: zera a contagem da conta (a da rede continua, para não apagar um ataque)"""
    cache.delete_many(_chaves(request, username)[:2])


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
