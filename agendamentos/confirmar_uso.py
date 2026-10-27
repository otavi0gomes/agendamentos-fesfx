"""Confirmação de uso obrigatória ao entrar.

Quem entra no sistema com aulas suas já terminadas (últimos 14 dias) sem "Usei" ou "Não usei"
vai para a tela Confirme o uso e só segue depois de responder todas. Vale uma vez por login:
a marca fica na sessão e sai quando não há mais nada pendente.
"""
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.shortcuts import redirect
from django.urls import Resolver404, resolve, reverse
from django.utils import timezone

CHAVE = 'confirmar_uso'
DIAS = 14
# O que funciona enquanto há aulas para confirmar
LIBERADOS = {'confirmar_uso', 'marcar_uso', 'logout', 'parar_ver_como', 'manifesto'}


def pendentes_obrigatorios(usuario):
    """Aulas da pessoa que já terminaram nos últimos 14 dias e estão sem resposta"""
    from .models import Agendamento
    return (Agendamento.objects.filter(usuario=usuario, uso='', data__gte=timezone.localdate() - timedelta(days=DIAS))
            .passados())


def marcar_no_login(sender, request, user, **kwargs):
    """Sinal do login: se houver aulas para confirmar, guarda na sessão que a pessoa precisa responder"""
    if request is None or not getattr(settings, 'CONFIRMAR_USO_NO_LOGIN', True):
        return
    if pendentes_obrigatorios(user).exists():
        request.session[CHAVE] = True


class ConfirmarUsoMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and request.session.get(CHAVE):
            resposta = self._desviar(request)
            if resposta is not None:
                return resposta
        return self.get_response(request)

    def _desviar(self, request):
        if hasattr(request, 'usuario_real'):
            return None  # modo "Ver como": só visualização, não cobra a confirmação
        if request.path.startswith(settings.STATIC_URL) or _nome_da_rota(request) in LIBERADOS:
            return None
        if not pendentes_obrigatorios(request.user).exists():
            request.session.pop(CHAVE, None)
            return None
        destino = reverse('confirmar_uso')
        if request.method == 'GET':
            destino += '?' + urlencode({'next': request.get_full_path()})
        return redirect(destino)


def _nome_da_rota(request):
    try:
        return resolve(request.path_info).url_name
    except Resolver404:
        return None
