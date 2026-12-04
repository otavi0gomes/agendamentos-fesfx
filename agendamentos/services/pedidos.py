"""Pedidos de reserva: reservas feitas pelo professor depois do prazo (prazo_reserva.py), que a Tecnologia
Educacional ou o administrador aprova ou recusa no Painel de controle (docs/REGRAS.md, "Prazo para reservar")."""
from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from ..models import Agendamento, HistoricoReserva
from ..usuarios import nome_exibicao
from . import historico
from .avisos import _enviar, descrever, link


def pode_aprovar(usuario):
    """Quem aprova e recusa: o administrador e a equipe de Tecnologia Educacional"""
    return usuario.is_authenticated and (
        usuario.is_superuser or usuario.groups.filter(name=settings.GRUPO_TECNOLOGIA).exists())


def pendentes():
    """Os pedidos que ainda esperam resposta (os que a aula já acabou expiram antes: expirar_vencidos)"""
    return (Agendamento.objects.com_relacionados().filter(aguardando_aprovacao=True)
            .order_by('data', 'horario__inicio', 'ambiente__nome'))


def avisar_novos(pedidos):
    """Pedido novo: e-mail para a equipe de Tecnologia Educacional (ou os administradores) e o push do Painel"""
    from django.contrib.auth.models import User

    from . import push
    from .chamados import equipe
    if not pedidos:
        return
    lista = '\n'.join(f'- {descrever(p)}' for p in pedidos)
    professor = pedidos[0].professor
    endereco = link(reverse('reservas_para_aprovacao'))
    assunto = (f'Pedido de reserva: {professor}' if len(pedidos) == 1
               else f'{len(pedidos)} pedidos de reserva: {professor}')
    for pessoa in equipe():
        _enviar(pessoa, assunto,
                f'{professor} reservou depois do prazo e precisa da sua aprovação:\n\n{lista}\n\n'
                'Aprove ou recuse em Painel de controle → Reservas para aprovação.' + (f'\n{endereco}\n' if endereco else '\n'), sempre=True)
    aprovadores = User.objects.filter(is_active=True).filter(
        is_superuser=True) | User.objects.filter(is_active=True, groups__name=settings.GRUPO_TECNOLOGIA)
    primeiro = pedidos[0]
    push.enviar(aprovadores.distinct(), 'Pedido de reserva',
                f'{professor} · {primeiro.ambiente.nome} · {primeiro.data:%d/%m} {primeiro.horario.inicio:%H:%M}',
                reverse('reservas_para_aprovacao'), marca='pedidos')


def aprovar(pedido, autor):
    pedido.aguardando_aprovacao = False
    pedido.save(update_fields=['aguardando_aprovacao'])
    historico.registrar([pedido], HistoricoReserva.ALTERADA, autor, f'Pedido aprovado por {nome_exibicao(autor)}')
    if pedido.usuario:
        _enviar(pedido.usuario, 'Reserva aprovada',
                f'Olá! {nome_exibicao(autor)} aprovou a sua reserva:\n\n- {descrever(pedido)}\n', sempre=True)


def recusar(pedido, autor, motivo=''):
    """Recusar apaga a reserva (o horário volta a ficar livre); fica no histórico e o professor recebe um e-mail"""
    texto = f'Pedido recusado por {nome_exibicao(autor)}' + (f': {motivo}' if motivo else '')
    dono = pedido.usuario
    descricao = descrever(pedido)
    with transaction.atomic():
        historico.registrar([pedido], HistoricoReserva.EXCLUIDA, autor, texto)
        pedido.delete()
    if dono:
        _enviar(dono, 'Reserva não aprovada',
                f'Olá! A sua reserva não foi aprovada:\n\n- {descricao}\n'
                + (f'\nMotivo: {motivo}\n' if motivo else '')
                + '\nO horário ficou livre de novo.\n', sempre=True)


def expirar_vencidos(agora=None):
    """Pedido sem resposta até o fim da aula: sai (o professor é avisado). Devolve quantos."""
    agora = timezone.localtime(agora)
    vencidos = [p for p in pendentes().filter(data__lte=agora.date()) if p.fim <= agora]
    for pedido in vencidos:
        dono, descricao = pedido.usuario, descrever(pedido)
        with transaction.atomic():
            historico.registrar([pedido], HistoricoReserva.EXCLUIDA, None, 'Pedido sem resposta até o fim da aula')
            pedido.delete()
        if dono:
            _enviar(dono, 'Pedido de reserva sem resposta',
                    f'Ninguém respondeu o seu pedido a tempo, e a aula já acabou:\n\n- {descricao}\n', sempre=True)
    return len(vencidos)
