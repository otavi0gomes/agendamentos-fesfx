"""Quanto de cada horário já está reservado.

Ambiente comum: uma reserva por horário. Equipamento (ambiente com "unidades"): várias reservas
no mesmo horário, desde que a soma das unidades caiba. Também diz quais horários estão guardados
para a lista de espera (ver services/lista_espera.py).
"""
from collections import defaultdict

from django.utils import timezone

from .models import Agendamento, OfertaHorario


def uso_dos_horarios(datas, ambiente_ids, horario_ids=None, excluir=()):
    """{(data, ambiente_id, horario_id): {'unidades': soma, 'vagas': {vagas em uso}}}"""
    reservas = Agendamento.objects.filter(data__in=list(datas), ambiente_id__in=list(ambiente_ids))
    if horario_ids is not None:
        reservas = reservas.filter(horario_id__in=list(horario_ids))
    excluir = [pk for pk in excluir if pk]
    if excluir:
        reservas = reservas.exclude(pk__in=excluir)
    uso = defaultdict(lambda: {'unidades': 0, 'vagas': set()})
    for data, ambiente_id, horario_id, unidades, vaga in reservas.values_list(
            'data', 'ambiente_id', 'horario_id', 'unidades', 'vaga'):
        item = uso[(data, ambiente_id, horario_id)]
        item['unidades'] += unidades
        item['vagas'].add(vaga)
    return uso


def cabe(ambiente, usadas, pedidas=1):
    """Ainda cabe uma reserva de `pedidas` unidades? (ambiente comum: só se estiver vazio)"""
    if not ambiente.eh_equipamento:
        return usadas == 0
    return usadas + pedidas <= ambiente.unidades


def livres(ambiente, usadas):
    return max(0, ambiente.total_unidades - usadas)


def proxima_vaga(vagas, ambiente):
    """A menor vaga ainda não usada no horário. Ambiente comum: sempre 1, para o banco recusar
    uma segunda reserva no mesmo horário (mesmo se duas pessoas salvarem no mesmo instante)."""
    if not ambiente.eh_equipamento:
        return 1
    vaga = 1
    while vaga in vagas:
        vaga += 1
    return vaga


def travar(ambiente):
    """Dentro de uma transação: um equipamento só é gravado por uma pessoa de cada vez.

    Ambiente comum não precisa (o banco já recusa a segunda reserva no horário). No equipamento,
    duas pessoas podiam conferir o que sobrou ao mesmo tempo e as duas caberem só na conta de
    cada uma; com a trava, a segunda espera a primeira terminar e confere de novo.
    (MySQL: trava a linha do ambiente. SQLite: a transação já começa com o banco travado para escrita.)
    """
    if ambiente.eh_equipamento:
        from .models import Ambiente
        list(Ambiente.objects.select_for_update().filter(pk=ambiente.pk))


def guardados(datas, ambiente_ids, exceto_usuario=None):
    """Horários guardados para alguém da lista de espera: {(data, ambiente_id, horario_id): oferta}.
    O que está guardado para `exceto_usuario` não conta (para ele o horário está livre)."""
    from .services.lista_espera import processar_vencidas
    abertas = OfertaHorario.objects.filter(
        situacao=OfertaHorario.ABERTA, data__in=list(datas), ambiente_id__in=list(ambiente_ids))
    ofertas = list(abertas)
    agora = timezone.now()
    if any(o.expira_em <= agora for o in ofertas):
        # Alguma venceu: passa para o próximo da fila antes de responder (quase nunca acontece)
        processar_vencidas()
        ofertas = list(abertas.all())
    return {(o.data, o.ambiente_id, o.horario_id): o for o in ofertas
            if o.expira_em > agora and (exceto_usuario is None or o.usuario_id != exceto_usuario.pk)}


def motivo_conflito(data, ambiente, horario, unidades=1, dono=None, excluir=()):
    """Por que não dá para reservar esse horário (texto), ou None se dá"""
    uso = uso_dos_horarios([data], [ambiente.pk], [horario.pk], excluir).get((data, ambiente.pk, horario.pk))
    usadas = uso['unidades'] if uso else 0
    if not cabe(ambiente, usadas, unidades):
        if ambiente.eh_equipamento:
            sobra = livres(ambiente, usadas)
            if not sobra:
                return f'{ambiente} não tem unidades livres em {data:%d/%m/%Y}, das {horario}.'
            return (f'{ambiente} tem só {sobra} de {ambiente.unidades} unidades livres em {data:%d/%m/%Y}, '
                    f'das {horario}. Peça no máximo {sobra}.')
        return f'{ambiente} já está reservado em {data:%d/%m/%Y}, das {horario}. Escolha outro horário ou ambiente.'
    oferta = guardados([data], [ambiente.pk], exceto_usuario=dono).get((data, ambiente.pk, horario.pk))
    if oferta:
        return (f'Este horário ({data:%d/%m}, {horario.inicio:%H:%M}) está guardado para a lista de espera até '
                f'{timezone.localtime(oferta.expira_em):%H:%M}. Depois disso, se ninguém reservar, fica livre.')
    return None
