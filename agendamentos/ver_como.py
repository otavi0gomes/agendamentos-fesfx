"""Modo "Ver como": o administrador vê o sistema como outra pessoa, para conferir permissões e telas.

Enquanto o modo está ligado, request.user é a pessoa escolhida e request.usuario_real é o
administrador. É só visualização: qualquer envio de formulário (POST) é recusado, para nada ser
salvo em nome de outra pessoa. Só "Voltar a ser administrador" e "Sair" funcionam.
"""
import logging

from django.contrib import messages
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import Resolver404, resolve
from django.utils.http import url_has_allowed_host_and_scheme

from .utils import requisicao_ajax

CHAVE = 'ver_como'
LIBERADOS = {'parar_ver_como', 'logout'}  # funcionam como o administrador de verdade
METODOS_DE_LEITURA = {'GET', 'HEAD', 'OPTIONS'}
logger = logging.getLogger(__name__)


def pessoa_escolhida(request):
    """A pessoa do modo "Ver como", ou None (e desliga o modo se ele não vale mais)"""
    pk = request.session.get(CHAVE)
    if not pk or not request.user.is_authenticated:
        return None
    alvo = None
    if request.user.is_superuser:
        alvo = User.objects.filter(pk=pk, is_active=True, is_superuser=False).first()
    if alvo is None:
        request.session.pop(CHAVE, None)
    return alvo


class VerComoMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        alvo = pessoa_escolhida(request)
        if alvo is not None and _nome_da_rota(request) not in LIBERADOS:
            request.usuario_real = request.user
            request.user = alvo
            if request.method not in METODOS_DE_LEITURA:
                return _recusar(request)
        return self.get_response(request)


def _nome_da_rota(request):
    try:
        return resolve(request.path_info).url_name
    except Resolver404:
        return None


def _recusar(request):
    texto = 'No modo "Ver como" nada é salvo. Para fazer alterações, volte a ser administrador.'
    if requisicao_ajax(request):
        return JsonResponse({'erro': texto}, status=403)
    messages.warning(request, texto)
    voltar = request.META.get('HTTP_REFERER', '')
    if not url_has_allowed_host_and_scheme(voltar, {request.get_host()}, request.is_secure()):
        voltar = '/'
    return redirect(voltar)
