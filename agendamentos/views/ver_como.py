"""Ligar e desligar o modo "Ver como" (só o administrador)"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from ..models import EventoSeguranca
from ..services import seguranca
from ..usuarios import nome_exibicao
from ..ver_como import CHAVE, logger
from .usuarios import superusuario_obrigatorio


@superusuario_obrigatorio
@require_POST
def ver_como(request, pk):
    alvo = get_object_or_404(User, pk=pk)
    if alvo.is_superuser or not alvo.is_active:
        messages.error(request, 'Só dá para ver como uma conta ativa que não seja da Tecnologia Educacional.')
        return redirect('editar_usuario', pk=pk)
    request.session[CHAVE] = alvo.pk
    logger.info('%s passou a ver o sistema como %s', request.user.username, alvo.username)
    seguranca.registrar(request, EventoSeguranca.VER_COMO, alvo=alvo.email or alvo.username)
    messages.info(request, f'Agora você vê o sistema como {nome_exibicao(alvo)}. Nada é salvo neste modo.')
    return redirect('home')


@login_required
@require_POST
def parar_ver_como(request):
    pk = request.session.pop(CHAVE, None)
    if pk and request.user.is_superuser:
        messages.success(request, 'Você voltou à sua conta.')
        return redirect('editar_usuario', pk=pk)
    return redirect('home')
