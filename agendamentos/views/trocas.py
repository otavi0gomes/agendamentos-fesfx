"""Troca de horário entre professores: propor (a partir da Agenda), aceitar, recusar e cancelar"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from ..models import Agendamento, PedidoTroca
from ..permissoes import pode_agendar, pode_ver_todos
from ..services import trocas
from .comum import _voltar_seguro


def _voltar(request):
    voltar = request.POST.get('voltar') or request.GET.get('voltar') or ''
    if voltar and url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()},
                                                  require_https=request.is_secure()):
        return voltar
    return reverse('disponibilidade')


@login_required
def propor_troca(request, pk):
    """Escolher uma reserva sua para oferecer em troca do horário de outro professor"""
    if not pode_agendar(request.user):
        raise PermissionDenied
    pedida = get_object_or_404(Agendamento.objects.com_relacionados(), pk=pk)
    voltar = _voltar(request)
    if pedida.usuario_id == request.user.pk:
        messages.info(request, 'Esta reserva já é sua.')
        return redirect(voltar)
    if not trocas.da_para_trocar(pedida):
        messages.error(request, 'Este horário não pode ser trocado: a aula já começou, é um equipamento '
                                'ou a reserva não tem dono.')
        return redirect(voltar)
    opcoes = trocas.para_oferecer(request.user, pedida)
    erro, avisos, escolhida = '', [], None
    if request.method == 'POST':
        escolhida = next((a for a in opcoes if str(a.pk) == request.POST.get('oferecida')), None)
        if escolhida is None:
            erro = 'Escolha uma das suas reservas para oferecer.'
        else:
            avisos = trocas.avisos_para_quem_propoe(escolhida, pedida)
            if avisos and not request.POST.get('confirmar'):
                erro = ('Atenção: ' + '; '.join(avisos) + '. Confira se não é engano; '
                        'se for de propósito, marque "Propor mesmo assim".')
            else:
                try:
                    trocas.propor(request.user, escolhida, pedida, request.POST.get('recado', ''))
                except trocas.TrocaInvalida as motivo:
                    erro = str(motivo)
                else:
                    messages.success(request, 'Pedido de troca enviado. O outro professor recebe um e-mail; '
                                              'a resposta aparece na página Reservas.')
                    return redirect(voltar)
    return render(request, 'agendamentos/propor_troca.html', {
        'pedida': pedida, 'opcoes': opcoes, 'voltar': voltar, 'erro': erro, 'pede_confirmar': bool(avisos),
        'escolhida': escolhida, 'recado': request.POST.get('recado', ''),
        # O professor só vê "Reservado" nos horários dos outros; a coordenação vê tudo
        'mostrar_dono': pode_ver_todos(request.user),
    }, status=400 if erro else 200)


@login_required
@require_POST
def responder_troca(request, pk):
    pedido = get_object_or_404(PedidoTroca.objects.select_related('oferecida', 'pedida'), pk=pk,
                               destinatario=request.user)
    try:
        if request.POST.get('acao') == 'aceitar':
            trocas.aceitar(pedido, request.user)
            messages.success(request, 'Troca feita: as duas reservas já estão nos horários novos.')
        elif trocas.recusar(pedido, request.user):
            messages.info(request, 'Pedido de troca recusado. Quem propôs recebe um aviso.')
    except trocas.TrocaInvalida as motivo:
        messages.error(request, str(motivo))
    return redirect(_voltar_seguro(request, 'home'))


@login_required
@require_POST
def cancelar_troca(request, pk):
    pedido = get_object_or_404(PedidoTroca, pk=pk, solicitante=request.user)
    if trocas.cancelar(pedido, request.user):
        messages.info(request, 'Pedido de troca cancelado.')
    return redirect(_voltar_seguro(request, 'home'))
