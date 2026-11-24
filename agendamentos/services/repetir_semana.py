"""Repetir uma semana: as reservas da própria pessoa numa semana (segunda a sábado), levadas
para o mesmo dia e horário da semana seguinte. Antes de criar, cada uma diz se pode ser repetida."""

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from ..config import horarios_em_uso, regras
from ..dias import ambientes_bloqueados, dias_sem_aula, horario_passou, motivo_fechado
from ..models import Agendamento
from ..ocupacao import guardados
from ..permissoes import turmas_permitidas
from ..usuarios import nome_exibicao


def segunda_da_semana(data):
    return data - timedelta(days=data.weekday())


def semana_de_origem(para, hoje=None):
    """A segunda-feira da semana que será copiada: para='esta' copia a semana passada para esta;
    para='proxima' copia esta semana para a próxima."""
    segunda = segunda_da_semana(hoje or timezone.localdate())
    return segunda if para == 'proxima' else segunda - timedelta(days=7)


def planejar(usuario, origem):
    """[{original, data, motivo}] na ordem; motivo vazio = pode repetir"""
    agora = timezone.localtime()
    hoje = agora.date()
    reservas = list(Agendamento.objects.com_relacionados()
                    .filter(usuario=usuario, data__range=(origem, origem + timedelta(days=5)))
                    .order_by('data', 'horario__inicio', 'ambiente__nome'))
    if not reservas:
        return []
    destino_inicio, destino_fim = origem + timedelta(days=7), origem + timedelta(days=12)
    datas = [destino_inicio + timedelta(days=n) for n in range(6)]
    ambientes = {r.ambiente_id for r in reservas}
    reservados = {}
    for data, amb, hor, dono in (Agendamento.objects.filter(data__in=datas, ambiente_id__in=ambientes)
                                 .values_list('data', 'ambiente_id', 'horario_id', 'usuario_id')):
        reservados[(data, amb, hor)] = dono
    guardados_outros = guardados(datas, ambientes, exceto_usuario=usuario)
    sem_aula = dias_sem_aula(destino_inicio, destino_fim)
    bloqueados = ambientes_bloqueados(destino_inicio, destino_fim)
    em_uso = set(horarios_em_uso().values_list('pk', flat=True))
    bloquear = regras().horario_bloqueia_ao_iniciar
    max_dias = regras().reserva_max_dias
    limite = hoje + timedelta(days=max_dias) if max_dias and not usuario.is_superuser else None
    permitidas = turmas_permitidas(usuario)

    plano = []
    for original in reservas:
        data = original.data + timedelta(days=7)
        chave = (data, original.ambiente_id, original.horario_id)
        motivo = ''
        if original.horario_id not in em_uso:
            motivo = 'Esse horário não está mais em uso.'
        elif data < hoje or (data == hoje and horario_passou(original.horario, agora.time(), bloquear)):
            motivo = 'Já passou.'
        elif motivo_fechado(data, sem_aula):
            motivo = motivo_fechado(data, sem_aula)
        elif not original.ambiente.ativo or (data, original.ambiente_id) in bloqueados:
            motivo = 'Ambiente fechado nesse dia.'
        elif limite and data > limite:
            motivo = f'Passa do limite de {max_dias} dias à frente.'
        elif not original.turma.ativo or original.turma.ano != data.year:
            motivo = 'Turma desativada ou de outro ano letivo.'
        elif permitidas is not None and original.turma_id not in permitidas:
            motivo = 'Essa turma não está mais ligada a você.'
        elif chave in reservados:
            motivo = 'Você já reservou.' if reservados[chave] == usuario.pk else 'Já reservado por outra pessoa.'
        elif chave in guardados_outros:
            motivo = 'Guardado para a lista de espera.'
        plano.append({'original': original, 'data': data, 'motivo': motivo})
    return plano


def repetir(usuario, origem, escolhidas):
    """Cria as reservas escolhidas (ids das originais) que ainda podem ser repetidas.
    Devolve (criadas, perdidas): perdidas = escolhidas que alguém reservou nesse meio-tempo."""
    from .lista_espera import marcar_aceitas
    escolhidas = set(escolhidas)
    criadas, perdidas = [], []
    professor = nome_exibicao(usuario)
    for item in planejar(usuario, origem):
        original = item['original']
        if original.pk not in escolhidas:
            continue
        if item['motivo']:
            perdidas.append(item)
            continue
        nova = Agendamento(usuario=usuario, data=item['data'], ambiente=original.ambiente, horario=original.horario,
                           professor=professor, turma=original.turma, aula=original.aula,
                           observacao=original.observacao)
        try:
            with transaction.atomic():
                nova.save()
        except IntegrityError:
            # Outra pessoa reservou entre a conferência e a gravação
            perdidas.append(item)
            continue
        criadas.append(nova)
    marcar_aceitas(criadas)
    return criadas, perdidas
