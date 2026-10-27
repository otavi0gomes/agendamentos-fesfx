"""Troca de horário entre professores (docs/REGRAS.md, "Troca de horário entre professores").

Aceito o pedido, as duas reservas trocam de dia, horário e ambiente; cada uma continua com a
turma, a aula e o professor dela (e com o histórico e a série). Só ambientes comuns: num equipamento
as unidades de cada reserva teriam de caber no outro horário.
"""
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from ..models import Agendamento, HistoricoReserva, PedidoTroca
from ..usuarios import nome_exibicao


class TrocaInvalida(Exception):
    """O pedido não pode ser feito ou aceito; a mensagem diz o motivo"""


def da_para_trocar(agendamento):
    """A reserva pode entrar numa troca? (ainda não começou, ambiente comum, tem dono ativo)"""
    return (not agendamento.ja_comecou and not agendamento.ambiente.eh_equipamento
            and agendamento.usuario_id is not None and agendamento.usuario.is_active)


def _em_pedido_aberto(agendamento_ids):
    return set(PedidoTroca.objects.filter(situacao=PedidoTroca.PENDENTE, oferecida_id__in=agendamento_ids)
               .values_list('oferecida_id', flat=True))


def para_oferecer(usuario, pedida):
    """As reservas da pessoa que dá para oferecer em troca (as do mesmo dia primeiro)"""
    reservas = [a for a in Agendamento.objects.futuros().filter(usuario=usuario, ambiente__unidades__isnull=True)
                .exclude(pk=pedida.pk).com_relacionados().order_by('data', 'horario__inicio')[:60]
                if not a.ja_comecou]
    ocupadas = _em_pedido_aberto([a.pk for a in reservas])
    reservas = [a for a in reservas if a.pk not in ocupadas]
    return sorted(reservas, key=lambda a: (a.data != pedida.data, a.data, a.horario.inicio))


def avisos_de_lugar(reserva, data, horario, ambiente, excluir):
    """A turma ou o professor da reserva já está em outro ambiente nesse dia e horário?"""
    filtro = Q(turma_id=reserva.turma_id)
    if reserva.usuario_id:
        filtro |= Q(usuario_id=reserva.usuario_id)
    outros = (Agendamento.objects.filter(data=data, horario=horario).exclude(ambiente=ambiente)
              .exclude(pk__in=excluir).filter(filtro).select_related('ambiente', 'turma')[:3])
    linhas = []
    for outro in outros:
        quem = f'a turma {outro.turma}' if outro.turma_id == reserva.turma_id else 'você'
        linhas.append(f'{quem} já está no {outro.ambiente.nome} em {data:%d/%m}, {horario.inicio:%H:%M}')
    return linhas


def avisos_para_quem_propoe(oferecida, pedida):
    return avisos_de_lugar(oferecida, pedida.data, pedida.horario, pedida.ambiente, [oferecida.pk, pedida.pk])


def avisos_para_quem_responde(pedido):
    a, b = pedido.oferecida, pedido.pedida
    return avisos_de_lugar(b, a.data, a.horario, a.ambiente, [a.pk, b.pk])


def propor(solicitante, oferecida, pedida, recado=''):
    """Cria o pedido (e avisa o outro professor). TrocaInvalida se não der."""
    if oferecida.usuario_id != solicitante.pk:
        raise TrocaInvalida('Escolha uma reserva sua para oferecer.')
    if pedida.usuario_id == solicitante.pk:
        raise TrocaInvalida('Esta reserva já é sua.')
    if not da_para_trocar(pedida):
        raise TrocaInvalida('Este horário não pode ser trocado (a aula já começou, é um equipamento ou a reserva não tem dono).')
    if not da_para_trocar(oferecida):
        raise TrocaInvalida('A reserva escolhida não pode ser trocada (a aula já começou ou é um equipamento).')
    if _em_pedido_aberto([oferecida.pk]):
        raise TrocaInvalida('Essa reserva já está oferecida em outro pedido de troca. Cancele aquele antes.')
    if PedidoTroca.objects.filter(situacao=PedidoTroca.PENDENTE, oferecida=pedida, pedida=oferecida).exists():
        raise TrocaInvalida('O outro professor já propôs esta mesma troca para você: aceite o pedido na página Reservas.')
    pedido = PedidoTroca.objects.create(
        oferecida=oferecida, pedida=pedida, solicitante=solicitante, destinatario=pedida.usuario,
        recado=(recado or '').strip()[:200],
        lugar_oferecida=PedidoTroca.lugar(oferecida), lugar_pedida=PedidoTroca.lugar(pedida),
    )
    from .avisos import avisar_pedido_troca
    avisar_pedido_troca(pedido)
    return pedido


def motivo_invalido(pedido):
    """Por que o pedido não vale mais (ou None se ainda vale)"""
    a, b = pedido.oferecida, pedido.pedida
    if a.ja_comecou or b.ja_comecou:
        return 'uma das aulas já começou'
    if PedidoTroca.lugar(a) != pedido.lugar_oferecida or PedidoTroca.lugar(b) != pedido.lugar_pedida:
        return 'uma das reservas mudou de dia, horário ou ambiente'
    if a.usuario_id != pedido.solicitante_id or b.usuario_id != pedido.destinatario_id:
        return 'uma das reservas passou para outro professor'
    if a.ambiente.eh_equipamento or b.ambiente.eh_equipamento:
        return 'uma das reservas virou equipamento'
    return None


def _com_relacionados():
    return PedidoTroca.objects.select_related(
        'oferecida__ambiente', 'oferecida__horario', 'oferecida__turma__segmento', 'oferecida__usuario',
        'pedida__ambiente', 'pedida__horario', 'pedida__turma__segmento', 'pedida__usuario', 'solicitante',
    )


def _abertos(filtro):
    """Os pedidos pendentes do filtro; os que deixaram de valer são marcados na hora"""
    validos, invalidos = [], []
    for pedido in _com_relacionados().filter(filtro, situacao=PedidoTroca.PENDENTE).order_by('criada_em'):
        if motivo_invalido(pedido):
            invalidos.append(pedido.pk)
        else:
            validos.append(pedido)
    if invalidos:
        PedidoTroca.objects.filter(pk__in=invalidos, situacao=PedidoTroca.PENDENTE).update(
            situacao=PedidoTroca.INVALIDA, respondida_em=timezone.now())
    return validos


def recebidos(usuario):
    pedidos = _abertos(Q(destinatario=usuario))
    for pedido in pedidos:
        pedido.avisos = avisos_para_quem_responde(pedido)
    return pedidos


def enviados(usuario):
    return _abertos(Q(solicitante=usuario))


def aceitar(pedido, usuario):
    """Troca as duas reservas de lugar. Devolve o pedido; TrocaInvalida se não der mais."""
    if pedido.destinatario_id != usuario.pk:
        raise TrocaInvalida('Só o professor que recebeu o pedido pode aceitar.')
    with transaction.atomic():
        # Trava as duas reservas: ninguém altera nem troca de novo enquanto isso
        ids = [pedido.oferecida_id, pedido.pedida_id]
        list(Agendamento.objects.select_for_update().filter(pk__in=ids).values_list('pk', flat=True))
        travadas = {a.pk: a for a in Agendamento.objects.filter(pk__in=ids).com_relacionados()}
        if len(travadas) < 2:
            raise TrocaInvalida('Uma das reservas foi excluída.')
        pedido.oferecida, pedido.pedida = travadas[pedido.oferecida_id], travadas[pedido.pedida_id]
        mudou = PedidoTroca.objects.filter(pk=pedido.pk, situacao=PedidoTroca.PENDENTE).update(
            situacao=PedidoTroca.ACEITA, respondida_em=timezone.now())
        if not mudou:
            raise TrocaInvalida('Este pedido já foi respondido ou cancelado.')
        motivo = motivo_invalido(pedido)
        if motivo:
            PedidoTroca.objects.filter(pk=pedido.pk).update(situacao=PedidoTroca.INVALIDA)
            raise TrocaInvalida(f'O pedido não vale mais: {motivo}.')
        a, b = pedido.oferecida, pedido.pedida
        lugar_a = {'data': a.data, 'ambiente_id': a.ambiente_id, 'horario_id': a.horario_id}
        lugar_b = {'data': b.data, 'ambiente_id': b.ambiente_id, 'horario_id': b.horario_id}
        agora = timezone.now()
        # Em três passos, para o banco nunca ver duas reservas no mesmo lugar (a vaga 0 é só de passagem)
        Agendamento.objects.filter(pk=a.pk).update(vaga=0)
        Agendamento.objects.filter(pk=b.pk).update(vaga=1, atualizado_em=agora, **lugar_a)
        Agendamento.objects.filter(pk=a.pk).update(vaga=1, atualizado_em=agora, **lugar_b)
        # Outros pedidos com estas reservas deixam de valer
        PedidoTroca.objects.filter(situacao=PedidoTroca.PENDENTE).filter(
            Q(oferecida__in=[a.pk, b.pk]) | Q(pedida__in=[a.pk, b.pk])).update(
            situacao=PedidoTroca.INVALIDA, respondida_em=agora)
        novas = {r.pk: r for r in Agendamento.objects.filter(pk__in=[a.pk, b.pk]).com_relacionados()}
        _registrar(novas[a.pk], b, pedido.destinatario, usuario)
        _registrar(novas[b.pk], a, pedido.solicitante, usuario)
    pedido.oferecida, pedido.pedida = novas[a.pk], novas[b.pk]
    from .avisos import avisar_resposta_troca
    avisar_resposta_troca(pedido, aceito=True)
    return pedido


def _registrar(reserva, antes_da_outra, outro, autor):
    from . import historico
    historico.registrar([reserva], HistoricoReserva.TROCADA, autor,
                        f'Troca com {nome_exibicao(outro)}: agora em {reserva.data:%d/%m/%Y}, {reserva.horario}, '
                        f'{reserva.ambiente.nome}')


def recusar(pedido, usuario):
    if pedido.destinatario_id != usuario.pk:
        raise TrocaInvalida('Só o professor que recebeu o pedido pode recusar.')
    mudou = PedidoTroca.objects.filter(pk=pedido.pk, situacao=PedidoTroca.PENDENTE).update(
        situacao=PedidoTroca.RECUSADA, respondida_em=timezone.now())
    if mudou:
        from .avisos import avisar_resposta_troca
        avisar_resposta_troca(pedido, aceito=False)
    return bool(mudou)


def cancelar(pedido, usuario):
    if pedido.solicitante_id != usuario.pk:
        raise TrocaInvalida('Só quem propôs pode cancelar o pedido.')
    return bool(PedidoTroca.objects.filter(pk=pedido.pk, situacao=PedidoTroca.PENDENTE).update(
        situacao=PedidoTroca.CANCELADA, respondida_em=timezone.now()))
