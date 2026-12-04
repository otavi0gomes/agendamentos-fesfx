import uuid
from dataclasses import dataclass, field
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from ..dias import ambientes_bloqueados, dias_sem_aula, esta_fechado
from ..models import Agendamento
from ..usuarios import nome_exibicao


@dataclass
class ResultadoCriacao:
    criados: list = field(default_factory=list)
    conflitos: list = field(default_factory=list)

    @property
    def bloqueado_por_conflito(self):
        return bool(self.conflitos) and not self.criados


def gerar_datas(inicio, recorrencia, quantidade, pular_fim_de_semana=False):
    """Datas de uma série a partir da primeira data.

    Dias em que a escola fecha (domingo, feriados, recessos) são pulados sem
    contar como repetição; na diária, sábados e domingos também quando pedido.
    Na semanal, a série cai sempre no mesmo dia da semana.
    """
    if recorrencia == Agendamento.NENHUMA or quantidade <= 1:
        return [inicio]

    passo = timedelta(days=7 if recorrencia == Agendamento.SEMANAL else 1)
    cadastrados = dias_sem_aula(inicio)  # feriados e recessos, numa consulta só
    datas, atual = [], inicio
    limite = inicio + timedelta(days=7 * 400)  # nunca gira para sempre (ex.: semanal num dia sempre fechado)
    while len(datas) < quantidade and atual <= limite:
        pular = esta_fechado(atual, cadastrados)
        if recorrencia == Agendamento.DIARIA and pular_fim_de_semana and atual.weekday() >= 5:
            pular = True
        if pular:
            # Dia fechado não conta como repetição (na semanal, a série segue para a semana seguinte)
            atual += passo
            continue
        datas.append(atual)
        atual += passo
    return datas


def em_conflito(datas, ambiente, horarios, dono=None, excluir=()):
    """Pares (data, horário) em que o ambiente já está reservado, em ordem.

    Também contam os dias de manutenção.
    """
    from ..ocupacao import ocupados
    por_id = {h.pk: h for h in horarios}
    pares = {(data, horario_id) for (data, _amb, horario_id) in ocupados(datas, [ambiente.pk], por_id, excluir)}
    if datas:
        # Dias em que o ambiente está bloqueado (manutenção) contam como ocupados em todos os horários
        bloqueados = ambientes_bloqueados(min(datas), max(datas), ambiente)
        pares |= {(data, h.pk) for data in datas if (data, ambiente.pk) in bloqueados for h in horarios}
    return sorted(((data, por_id[horario_id]) for data, horario_id in pares), key=lambda par: (par[0], par[1].inicio))


def criar_agendamentos(dados, usuario, ignorar_conflitos=False, autor=None):
    """Cria uma reserva, várias no mesmo dia (vários horários) ou uma série inteira.

    É criada uma reserva para cada combinação de data e horário. Se alguma já
    estiver ocupada e ignorar_conflitos for False, nada é criado e os
    conflitos são devolvidos para o usuário decidir. Com ignorar_conflitos,
    cria só as livres. Tudo acontece numa transação: ou o grupo inteiro (sem
    os conflitos) é salvo, ou nada é.

    Reservado pelo professor depois do prazo (prazo_reserva.py), cada reserva vira um pedido
    (aguardando_aprovacao). `autor` é quem está reservando (padrão: o próprio dono).
    """
    from ..prazo_reserva import precisa_aprovacao
    datas = gerar_datas(
        dados['data'], dados['recorrencia'], dados['quantidade'], dados.get('pular_fim_de_semana', False)
    )
    horarios = dados.get('horarios') or [dados['horario']]
    ambiente = dados['ambiente']
    conflitos = em_conflito(datas, ambiente, horarios, dono=usuario)
    if conflitos and not ignorar_conflitos:
        return ResultadoCriacao(conflitos=conflitos)

    ocupados = {(data, horario.pk) for data, horario in conflitos}
    livres = [(d, h) for d in datas for h in horarios if (d, h.pk) not in ocupados]
    serie = uuid.uuid4() if len(datas) * len(horarios) > 1 else None
    professor = nome_exibicao(usuario)
    agora = timezone.now()

    novos = [
        Agendamento(
            usuario=usuario,
            data=data,
            ambiente=ambiente,
            horario=horario,
            professor=professor,
            turma=dados['turma'],
            aula=dados['aula'],
            observacao=dados.get('observacao', ''),
            recorrencia=dados['recorrencia'],
            serie=serie,
            aguardando_aprovacao=precisa_aprovacao(autor or usuario, data, horario, agora),
        )
        for data, horario in livres
    ]
    try:
        with transaction.atomic():
            for agendamento in novos:
                agendamento.save()
    except IntegrityError:
        # Outra pessoa reservou o mesmo horário entre a checagem e a gravação
        return ResultadoCriacao(conflitos=em_conflito(datas, ambiente, horarios, dono=usuario))

    return ResultadoCriacao(criados=novos, conflitos=conflitos)
