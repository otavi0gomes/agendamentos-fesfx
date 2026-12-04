"""O que espera a pessoa: check-in ou "Não utilizado" das aulas que já começaram e o sininho do topo
(api_pendencias), que mostra também as reservas para aprovação e os chamados em aberto para a equipe"""

from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from ..models import Agendamento
from ..permissoes import pode_agendar
from ..utils import requisicao_ajax

from .comum import _voltar_seguro


DIAS_PARA_CONFIRMAR_USO = 14


def _ja_comecou(agora=None):
    """Filtro das reservas cuja aula já começou"""
    agora = agora or timezone.localtime()
    return Q(data__lt=agora.date()) | Q(data=agora.date(), horario__inicio__lte=agora.time())


NO_CARD_CONFIRMAR_USO = 3


def _confirmar_uso(usuario):
    """Card "Confirme o uso": as 3 aulas mais recentes (dos últimos 14 dias) sem check-in nem "Não utilizado",
    e quantas são ao todo (para o "Ver todas" e o "Fazer check-in em todas")"""
    if not pode_agendar(usuario):
        return {'confirmar_uso': [], 'confirmar_uso_total': 0, 'mais_confirmar_uso': False}
    pendentes = (Agendamento.objects.com_relacionados()
                 .filter(usuario=usuario, uso='', aguardando_aprovacao=False,
                         data__gte=timezone.localdate() - timedelta(days=DIAS_PARA_CONFIRMAR_USO))
                 .filter(_ja_comecou()).order_by('-data', '-horario__inicio'))
    lista = list(pendentes[:NO_CARD_CONFIRMAR_USO])
    total = len(lista) if len(lista) < NO_CARD_CONFIRMAR_USO else pendentes.count()
    return {'confirmar_uso': lista, 'confirmar_uso_total': total, 'mais_confirmar_uso': total > len(lista)}


def pode_marcar_uso(usuario, agendamento):
    """O dono, ou a coordenação e o administrador, depois que a aula começou"""
    from ..permissoes import pode_ver_todos
    if not agendamento.ja_comecou:
        return False
    return agendamento.usuario_id == usuario.pk or pode_ver_todos(usuario)


@login_required
@require_POST
def marcar_uso(request, pk):
    """Usei / Não usei (ou limpar a resposta)"""
    agendamento = get_object_or_404(Agendamento.objects.select_related('horario'), pk=pk)
    if not pode_marcar_uso(request.user, agendamento):
        raise PermissionDenied('Só o dono da reserva (ou a coordenação) marca o uso, depois que a aula começa.')
    valor = request.POST.get('uso', '')
    if valor not in ('', Agendamento.USOU, Agendamento.NAO_USOU):
        raise PermissionDenied('Resposta inválida.')
    agendamento.uso = valor
    agendamento.uso_em = timezone.now() if valor else None
    agendamento.uso_por = request.user if valor else None
    agendamento.save(update_fields=['uso', 'uso_em', 'uso_por', 'atualizado_em'])
    texto = {'': 'Resposta apagada.', Agendamento.USOU: 'Check-in feito.',
             Agendamento.NAO_USOU: 'Anotado: não utilizado.'}[valor]
    if requisicao_ajax(request):
        return JsonResponse({'ok': True, 'uso': valor, 'mensagem': texto})
    messages.success(request, texto)
    return redirect(_voltar_seguro(request, 'home'))


@login_required
def confirmar_uso(request):
    """"Marcar todas como Usei" do card obrigatório (o card aparece por cima de qualquer página)"""
    from ..confirmar_uso import CHAVE, pendentes_obrigatorios
    seguir = request.POST.get('next') or request.GET.get('next') or ''
    if not url_has_allowed_host_and_scheme(seguir, {request.get_host()}, request.is_secure()):
        seguir = reverse('home')
    if request.method == 'POST' and request.POST.get('todas') == '1' and not hasattr(request, 'usuario_real'):
        total = pendentes_obrigatorios(request.user).update(uso=Agendamento.USOU, uso_em=timezone.now(),
                                                             uso_por=request.user)
        request.session.pop(CHAVE, None)
        messages.success(request, (f'Check-in feito em {total} aulas.' if total != 1
                                                  else '1 aula marcada como usada.'))
    return redirect(seguir)


def _plural(quantos, singular, plural):
    return f'{quantos} {singular if quantos == 1 else plural}'


@login_required
def api_pendencias(request):
    """O que espera a pessoa, no sininho do topo:
    - reservas para aprovação (Tecnologia Educacional e administrador, que respondem);
    - chamados em aberto (quem vê o Painel de controle);
    - aulas sem check-in nem "Não utilizado" (quem reserva).

    O sininho busca isto depois que a página abre (não pesa o carregamento das páginas).
    """
    from ..context_processors import pendentes_do_painel
    from ..permissoes import pode_ver_chamados
    usuario = request.user
    itens = []
    if pode_ver_chamados(usuario):
        painel = pendentes_do_painel(usuario)
        if painel['pedidos']:
            itens.append({'tipo': 'pedido', 'url': reverse('reservas_para_aprovacao'),
                          'texto': _plural(painel['pedidos'], 'reserva para aprovação', 'reservas para aprovação')})
        if painel['chamados']:
            itens.append({'tipo': 'chamado', 'url': reverse('painel_controle'),
                          'texto': _plural(painel['chamados'], 'chamado em aberto', 'chamados em aberto')})
    if pode_agendar(usuario):
        quantas = _confirmar_uso(usuario)['confirmar_uso_total']
        if quantas:
            itens.append({'tipo': 'uso', 'url': f'{reverse("home")}#titulo-confirmar-uso',
                          'texto': _plural(quantas, 'aula para confirmar o uso', 'aulas para confirmar o uso')})
    # Cada assunto conta um: cada linha diz quantos são (o número do sino é de assuntos, não de itens)
    return JsonResponse({'total': len(itens), 'itens': itens})
