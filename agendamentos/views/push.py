"""Notificação push dos chamados: o service worker e a inscrição de cada aparelho (ver services/push.py)"""

import json

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST

from ..models import InscricaoPush
from ..permissoes import pode_ver_chamados

SERVICE_WORKER = settings.BASE_DIR / 'agendamentos' / 'static' / 'agendamentos' / 'js' / 'sw_push.js'


def service_worker(request):
    """O service worker precisa ser servido da raiz do site (/sw.js) para valer em todas as páginas"""
    resposta = HttpResponse(SERVICE_WORKER.read_text(encoding='utf-8'), content_type='application/javascript; charset=utf-8')
    resposta['Cache-Control'] = 'no-cache'
    resposta['Service-Worker-Allowed'] = '/'
    return resposta


def _dados(request):
    try:
        return json.loads(request.body or b'{}')
    except ValueError:
        return {}


@login_required
@require_POST
def inscrever(request):
    if not pode_ver_chamados(request.user):
        raise PermissionDenied('Só quem acompanha os chamados recebe o push.')
    dados = _dados(request)
    endpoint = str(dados.get('endpoint') or '')
    chaves = dados.get('keys') or {}
    if not endpoint.startswith('https://') or not chaves.get('p256dh') or not chaves.get('auth') or len(endpoint) > InscricaoPush._meta.get_field('endpoint').max_length:
        return JsonResponse({'erro': 'Inscrição inválida.'}, status=400)
    InscricaoPush.objects.update_or_create(endpoint=endpoint, defaults={
        'usuario': request.user, 'p256dh': str(chaves['p256dh'])[:200], 'auth': str(chaves['auth'])[:100],
        'navegador': request.headers.get('User-Agent', '')[:200],
    })
    return JsonResponse({'ok': True})


@login_required
@require_POST
def cancelar(request):
    endpoint = str(_dados(request).get('endpoint') or '')
    InscricaoPush.objects.filter(usuario=request.user, endpoint=endpoint).delete()
    return JsonResponse({'ok': True})
