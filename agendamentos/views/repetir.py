"""Tela "Repetir a semana": as próprias reservas de uma semana copiadas para a semana seguinte"""

from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from ..models import HistoricoReserva
from ..permissoes import pode_agendar
from ..services import historico
from ..services.repetir_semana import planejar, repetir, semana_de_origem
from .comum import SESSAO_RESERVAS_NOVAS


def _para(request):
    """Qual cópia: da semana passada para esta (padrão até quinta) ou desta para a próxima (de sexta em diante)"""
    escolha = request.POST.get('para') or request.GET.get('para')
    if escolha in ('esta', 'proxima'):
        return escolha
    return 'proxima' if timezone.localdate().weekday() >= 4 else 'esta'


@login_required
def repetir_semana(request):
    if not pode_agendar(request.user):
        messages.error(request, 'Sua conta ainda não foi liberada para agendar. Fale com a coordenação.')
        return redirect('home')
    para = _para(request)
    origem = semana_de_origem(para)

    if request.method == 'POST':
        escolhidas = [int(v) for v in request.POST.getlist('reserva') if v.isdigit()]
        if not escolhidas:
            messages.warning(request, 'Marque pelo menos uma reserva para repetir.')
            return redirect(f'{request.path}?para={para}')
        criadas, perdidas = repetir(request.user, origem, escolhidas)
        if criadas:
            historico.registrar(criadas, HistoricoReserva.CRIADA, request.user,
                                f'Repetida da semana de {origem:%d/%m}')
            pedidos = [a for a in criadas if a.aguardando_aprovacao]
            if pedidos:
                from ..services.pedidos import avisar_novos
                avisar_novos(pedidos)
                messages.info(request, f'{len(pedidos)} passou do prazo e aguarda aprovação da Tecnologia Educacional.'
                              if len(pedidos) == 1 else
                              f'{len(pedidos)} passaram do prazo e aguardam aprovação da Tecnologia Educacional.')
            request.session[SESSAO_RESERVAS_NOVAS] = [a.pk for a in criadas][:50]
            messages.success(request, f'{len(criadas)} reserva{"s" if len(criadas) > 1 else ""} '
                                      f'criada{"s" if len(criadas) > 1 else ""}.')
        if perdidas:
            lista = '; '.join(f'{p["data"]:%d/%m} {p["original"].horario.inicio:%H:%M} ({p["original"].ambiente.nome})'
                              for p in perdidas)
            messages.warning(request, f'Ficaram de fora porque alguém reservou antes: {lista}.')
        return redirect('home')

    plano = planejar(request.user, origem)
    return render(request, 'agendamentos/repetir_semana.html', {
        'para': para,
        'origem': origem,
        'origem_fim': origem + timedelta(days=5),
        'destino': origem + timedelta(days=7),
        'destino_fim': origem + timedelta(days=12),
        'plano': plano,
        'podem': sum(1 for item in plano if not item['motivo']),
    })
