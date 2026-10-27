"""Lista de espera ("Avise-me se liberar"): quando um horário libera, ele fica guardado por um tempo
(Configurações → Regras; padrão 1 hora, ou até a aula começar) para o primeiro da fila. Se ele não reservar, passa para o próximo.

Não há tarefa rodando o tempo todo (a conta gratuita do PythonAnywhere não tem): as ofertas
vencidas são passadas adiante quando alguém abre a Agenda, a página Reservas ou tenta reservar.
"""
from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone

MINIMO = timedelta(minutes=15)  # com menos que isso até a aula, avisa todos da fila de uma vez


def _inicio_da_aula(data, horario):
    return timezone.make_aware(datetime.combine(data, horario.inicio))


def _ainda_da(data, ambiente, horario):
    """O horário continua livre, o dia aberto e a aula ainda não começou?"""
    from ..dias import motivo_ambiente_bloqueado, motivo_fechado
    from ..models import Agendamento
    if _inicio_da_aula(data, horario) <= timezone.now():
        return False
    if motivo_fechado(data) or motivo_ambiente_bloqueado(data, ambiente):
        return False
    return not Agendamento.objects.filter(data=data, ambiente=ambiente, horario=horario).exists()


def oferecer(data, ambiente, horario, exceto_usuario_id=None):
    """Um horário liberou: guarda para o primeiro da fila daquele ambiente, dia e turno.

    Equipamentos não têm fila (várias pessoas cabem no mesmo horário) e, perto da aula, não dá
    para guardar: nesses casos todos da fila recebem o e-mail e quem reservar primeiro fica.
    Devolve a oferta criada, ou None.
    """
    from ..models import InteresseHorario, OfertaHorario
    from .avisos import avisar_liberacao, avisar_oferta

    fila = [i for i in InteresseHorario.objects.filter(data=data, ambiente=ambiente, turno=horario.turno)
            .exclude(usuario_id=exceto_usuario_id).select_related('usuario').order_by('criado_em', 'pk')
            if i.usuario.is_active]
    if not fila:
        return None
    agora = timezone.now()
    inicio = _inicio_da_aula(data, horario)
    if ambiente.eh_equipamento or inicio - agora < MINIMO:
        for interesse in fila:
            avisar_liberacao(interesse.usuario, data, ambiente, horario)
        InteresseHorario.objects.filter(pk__in=[i.pk for i in fila]).delete()
        return None
    from ..config import regras
    primeiro = fila[0]
    prazo = timedelta(minutes=regras().prazo_lista_espera)  # Configurações → Regras (padrão: 1 hora)
    oferta = OfertaHorario.objects.create(
        usuario=primeiro.usuario, data=data, ambiente=ambiente, horario=horario,
        expira_em=min(agora + prazo, inicio),
    )
    primeiro.delete()  # cada pessoa recebe a oferta uma vez
    avisar_oferta(oferta)
    return oferta


def _passar_adiante(oferta):
    if _ainda_da(oferta.data, oferta.ambiente, oferta.horario):
        oferecer(oferta.data, oferta.ambiente, oferta.horario)


def processar_vencidas():
    """Ofertas cujo prazo acabou: marca como vencidas e oferece ao próximo da fila"""
    from ..models import OfertaHorario
    vencidas = OfertaHorario.objects.filter(situacao=OfertaHorario.ABERTA, expira_em__lte=timezone.now())
    if not vencidas.exists():
        return 0
    total = 0
    for oferta in vencidas.select_related('ambiente', 'horario'):
        # Marca primeiro (e só se ainda estiver aberta), para duas páginas abertas ao mesmo tempo
        # não oferecerem o mesmo horário duas vezes
        with transaction.atomic():
            mudou = OfertaHorario.objects.filter(pk=oferta.pk, situacao=OfertaHorario.ABERTA).update(
                situacao=OfertaHorario.EXPIRADA)
        if mudou:
            total += 1
            _passar_adiante(oferta)
    return total


def recusar(oferta):
    """"Não preciso": o horário passa para o próximo da fila na hora"""
    from ..models import OfertaHorario
    mudou = OfertaHorario.objects.filter(pk=oferta.pk, situacao=OfertaHorario.ABERTA).update(
        situacao=OfertaHorario.RECUSADA)
    if mudou:
        _passar_adiante(oferta)
    return bool(mudou)


def marcar_aceitas(agendamentos):
    """A pessoa reservou o horário que estava guardado para ela"""
    from ..models import OfertaHorario
    for agendamento in agendamentos:
        OfertaHorario.objects.filter(
            situacao=OfertaHorario.ABERTA, usuario_id=agendamento.usuario_id, data=agendamento.data,
            ambiente_id=agendamento.ambiente_id, horario_id=agendamento.horario_id,
        ).update(situacao=OfertaHorario.ACEITA)


def abertas_de(usuario):
    """As ofertas que esperam a resposta da pessoa (para os botões na página Reservas)"""
    from ..models import OfertaHorario
    processar_vencidas()
    return list(OfertaHorario.objects.filter(
        usuario=usuario, situacao=OfertaHorario.ABERTA, expira_em__gt=timezone.now(),
    ).select_related('ambiente', 'horario').order_by('expira_em'))
