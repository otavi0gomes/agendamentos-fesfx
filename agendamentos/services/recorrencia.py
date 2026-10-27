import uuid
from dataclasses import dataclass, field
from datetime import timedelta

from django.db import IntegrityError, transaction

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


def em_conflito(datas, ambiente, horarios, unidades=1, dono=None, excluir=()):
    """Pares (data, horário) em que a reserva não cabe nesse ambiente, em ordem.

    Ambiente comum: já tem reserva. Equipamento: as unidades pedidas não cabem no que sobrou.
    Também contam os dias de manutenção e os horários guardados para outra pessoa da lista de espera.
    """
    from ..ocupacao import cabe, guardados, uso_dos_horarios
    por_id = {h.pk: h for h in horarios}
    uso = uso_dos_horarios(datas, [ambiente.pk], por_id, excluir)
    pares = {(data, horario_id) for (data, _amb, horario_id), item in uso.items()
             if not cabe(ambiente, item['unidades'], unidades)}
    if datas:
        pares |= {(data, horario_id) for (data, _amb, horario_id) in guardados(datas, [ambiente.pk], dono)
                  if horario_id in por_id}
        # Dias em que o ambiente está bloqueado (manutenção) contam como ocupados em todos os horários
        bloqueados = ambientes_bloqueados(min(datas), max(datas), ambiente)
        pares |= {(data, h.pk) for data in datas if (data, ambiente.pk) in bloqueados for h in horarios}
    return sorted(((data, por_id[horario_id]) for data, horario_id in pares), key=lambda par: (par[0], par[1].inicio))


def unidades_pedidas(dados):
    """Quantas unidades a reserva usa (ambiente comum: sempre 1)"""
    ambiente = dados['ambiente']
    return (dados.get('unidades') or 1) if ambiente.eh_equipamento else 1


def criar_agendamentos(dados, usuario, ignorar_conflitos=False):
    """Cria uma reserva, várias no mesmo dia (vários horários) ou uma série inteira.

    É criada uma reserva para cada combinação de data e horário. Se alguma já
    estiver ocupada e ignorar_conflitos for False, nada é criado e os
    conflitos são devolvidos para o usuário decidir. Com ignorar_conflitos,
    cria só as livres. Tudo acontece numa transação: ou o grupo inteiro (sem
    os conflitos) é salvo, ou nada é.
    """
    from ..ocupacao import proxima_vaga, travar, uso_dos_horarios
    from .lista_espera import marcar_aceitas
    datas = gerar_datas(
        dados['data'], dados['recorrencia'], dados['quantidade'], dados.get('pular_fim_de_semana', False)
    )
    horarios = dados.get('horarios') or [dados['horario']]
    ambiente = dados['ambiente']
    unidades = unidades_pedidas(dados)
    conflitos = em_conflito(datas, ambiente, horarios, unidades, dono=usuario)
    if conflitos and not ignorar_conflitos:
        return ResultadoCriacao(conflitos=conflitos)

    ocupados = {(data, horario.pk) for data, horario in conflitos}
    livres = [(d, h) for d in datas for h in horarios if (d, h.pk) not in ocupados]
    serie = uuid.uuid4() if len(datas) * len(horarios) > 1 else None
    professor = nome_exibicao(usuario)
    uso = uso_dos_horarios(datas, [ambiente.pk], [h.pk for h in horarios])

    novos = [
        Agendamento(
            usuario=usuario,
            data=data,
            ambiente=ambiente,
            horario=horario,
            professor=professor,
            turma=dados['turma'],
            aula=dados['aula'],
            recorrencia=dados['recorrencia'],
            serie=serie,
            unidades=unidades,
            vaga=proxima_vaga(uso[(data, ambiente.pk, horario.pk)]['vagas'], ambiente),
        )
        for data, horario in livres
    ]
    try:
        with transaction.atomic():
            if ambiente.eh_equipamento:
                # Confere de novo com o equipamento travado: alguém pode ter reservado agora há pouco
                travar(ambiente)
                agora = {(d, h.pk) for d, h in em_conflito(datas, ambiente, horarios, unidades, dono=usuario)}
                if agora - ocupados:
                    raise IntegrityError('o equipamento encheu enquanto a reserva era gravada')
                uso = uso_dos_horarios(datas, [ambiente.pk], [h.pk for h in horarios])
                for agendamento in novos:
                    agendamento.vaga = proxima_vaga(uso[(agendamento.data, ambiente.pk, agendamento.horario.pk)]['vagas'], ambiente)
            for agendamento in novos:
                agendamento.save()
    except IntegrityError:
        # Outra pessoa reservou o mesmo horário entre a checagem e a gravação
        return ResultadoCriacao(conflitos=em_conflito(datas, ambiente, horarios, unidades, dono=usuario))

    marcar_aceitas(novos)
    return ResultadoCriacao(criados=novos, conflitos=conflitos)
