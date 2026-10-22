"""Convite de calendário (.ics) e "Avise-me se liberar" """
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from ..models import Agendamento, Ambiente, Horario, InteresseHorario
from ..permissoes import pode_agendar, pode_ver_todos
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


@login_required
@require_POST
def avisar_quando_liberar(request):
    """Liga ou desliga o aviso de um turno cheio (data, ambiente, turno)"""
    voltar = request.POST.get('voltar', '')
    if not url_has_allowed_host_and_scheme(voltar, {request.get_host()}, request.is_secure()):
        voltar = '/'
    data = request.POST.get('data', '')
    ambiente = Ambiente.objects.filter(pk=request.POST.get('ambiente') or 0, ativo=True).first()
    turno = request.POST.get('turno', '')
    try:
        data = timezone.datetime.strptime(data, '%Y-%m-%d').date()
    except ValueError:
        data = None
    if not pode_agendar(request.user) or not ambiente or not data or data < timezone.localdate() \
            or turno not in dict(Horario.TURNO_CHOICES):
        messages.error(request, 'Não foi possível registrar o aviso.')
        return redirect(voltar)
    interesse, criado = InteresseHorario.objects.get_or_create(
        usuario=request.user, data=data, ambiente=ambiente, turno=turno)
    nome_turno = dict(Horario.TURNO_CHOICES)[turno].lower()
    if criado:
        messages.success(request, f'Combinado: se liberar um horário no turno {nome_turno} do {ambiente.nome} '
                                  f'em {data:%d/%m}, você recebe um e-mail.')
    else:
        interesse.delete()
        messages.info(request, 'Aviso cancelado.')
    return redirect(voltar)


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
    resposta = HttpResponse(gerar_ics(reservas, nome='Reservas CSFX'), content_type=TIPO)
    resposta['Content-Disposition'] = 'inline; filename="reservas-csfx.ics"'
    resposta['Cache-Control'] = 'no-cache'
    return resposta
