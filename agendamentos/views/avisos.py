"""Convite de calendário (.ics) e "Avise-me se liberar" """
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone

from ..models import Agendamento
from ..permissoes import pode_ver_todos
from ..services.convite import TIPO, gerar_ics


@login_required
def convite_calendario(request, pk=None):
    """Uma reserva (pk) ou todas as próximas reservas da pessoa, como arquivo de calendário"""
    reservas = Agendamento.objects.com_relacionados()
    if pk is None:
        reservas = list(reservas.filter(usuario=request.user).futuros())
        nome = 'minhas-reservas.ics'
    else:
        reserva = get_object_or_404(reservas, pk=pk)
        if reserva.usuario_id != request.user.pk and not pode_ver_todos(request.user):
            raise Http404
        reservas, nome = [reserva], f'reserva-{reserva.data:%Y-%m-%d}.ics'
    resposta = HttpResponse(gerar_ics(reservas), content_type=TIPO)
    resposta['Content-Disposition'] = f'attachment; filename="{nome}"'
    return resposta


def calendario_assinatura(request, token):
    """Calendário que o Google Agenda ou o Outlook acompanham: as reservas da pessoa (30 dias para trás
    e todas as futuras). Não pede login; quem tem o endereço vê as reservas, por isso ele é longo e
    pode ser trocado em Meu perfil."""
    from ..models import PerfilUsuario
    perfil = PerfilUsuario.objects.select_related('usuario').filter(token_calendario=token).first() if token else None
    if perfil is None or not perfil.usuario.is_active:
        raise Http404
    desde = timezone.localdate() - timezone.timedelta(days=30)
    reservas = (Agendamento.objects.com_relacionados().filter(usuario=perfil.usuario, data__gte=desde)
                .order_by('data', 'horario__inicio')[:1000])
    resposta = HttpResponse(gerar_ics(reservas, nome='Reservas FESFX'), content_type=TIPO)
    resposta['Content-Disposition'] = 'inline; filename="reservas-csfx.ics"'
    resposta['Cache-Control'] = 'no-cache'
    return resposta
