"""Confirmação de uso obrigatória ao entrar.

Quem entra no sistema com aulas suas já terminadas (últimos 14 dias) sem "Usei" ou "Não usei"
vê o card "Confirme o uso" por cima de qualquer página, sem como fechar, até responder todas.
Enquanto isso, nada é salvo fora do card (os envios de outros formulários voltam para a página).
Vale uma vez por login: a marca fica na sessão e sai quando não há mais nada pendente.
"""
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import Resolver404, resolve, reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .utils import requisicao_ajax

CHAVE = 'confirmar_uso'
DIAS = 14
# O que funciona enquanto há aulas para confirmar (o resto só pode ser visto). As turmas do primeiro
# acesso vêm antes: aquela tela não mostra o card, e sem elas o professor ficaria preso entre as duas.
LIBERADOS = {'confirmar_uso', 'marcar_uso', 'logout', 'parar_ver_como', 'manifesto', 'escolher_turmas'}
METODOS_DE_LEITURA = {'GET', 'HEAD', 'OPTIONS'}


def pendentes_obrigatorios(usuario):
    """Aulas da pessoa que já terminaram nos últimos 14 dias e estão sem resposta"""
    from .models import Agendamento
    return (Agendamento.objects.filter(usuario=usuario, uso='', aguardando_aprovacao=False,
                                       data__gte=timezone.localdate() - timedelta(days=DIAS))
            .passados())


def marcar_no_login(sender, request, user, **kwargs):
    """Sinal do login: se houver aulas para confirmar, guarda na sessão que a pessoa precisa responder"""
    from .config import regras
    if request is None or not regras().confirmar_uso_no_login:
        return
    if pendentes_obrigatorios(user).exists():
        request.session[CHAVE] = True


class ConfirmarUsoMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and request.session.get(CHAVE) and not hasattr(request, 'usuario_real'):
            resposta = self._conferir(request)
            if resposta is not None:
                return resposta
        return self.get_response(request)

    def _conferir(self, request):
        if request.path.startswith(settings.STATIC_URL):
            return None
        pendentes = list(pendentes_obrigatorios(request.user)
                         .select_related('ambiente', 'horario', 'turma').order_by('-data', '-horario__inicio'))
        if not pendentes:
            request.session.pop(CHAVE, None)
            return None
        if request.method in METODOS_DE_LEITURA or _nome_da_rota(request) in LIBERADOS:
            request.uso_obrigatorio = pendentes  # o base_app.html mostra o card por cima da página
            return None
        # Outro envio (reservar, excluir...) espera as respostas
        texto = 'Antes de continuar, faça o check-in (ou marque "Não utilizado") nas aulas do card "Confirme o uso".'
        if requisicao_ajax(request):
            return JsonResponse({'erro': texto}, status=409)
        messages.warning(request, texto)
        voltar = request.META.get('HTTP_REFERER', '')
        if not url_has_allowed_host_and_scheme(voltar, {request.get_host()}, request.is_secure()):
            voltar = reverse('home')
        return redirect(voltar)


def _nome_da_rota(request):
    try:
        return resolve(request.path_info).url_name
    except Resolver404:
        return None
