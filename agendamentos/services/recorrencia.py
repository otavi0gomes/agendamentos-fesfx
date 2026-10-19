import uuid
from dataclasses import dataclass, field
from datetime import timedelta

from django.db import IntegrityError, transaction

from ..models import Agendamento


@dataclass
class ResultadoCriacao:
    criados: list = field(default_factory=list)
    conflitos: list = field(default_factory=list)

    @property
    def bloqueado_por_conflito(self):
        return bool(self.conflitos) and not self.criados


def gerar_datas(inicio, recorrencia, quantidade, pular_fim_de_semana=False):
    """Datas de uma série a partir da primeira data.

    Na recorrência diária, sábados e domingos podem ser pulados sem contar
    como repetição; na semanal, a série cai sempre no mesmo dia da semana.
    """
    if recorrencia == Agendamento.NENHUMA or quantidade <= 1:
        return [inicio]

    passo = timedelta(days=7 if recorrencia == Agendamento.SEMANAL else 1)
    datas, atual = [], inicio
    while len(datas) < quantidade:
        if recorrencia == Agendamento.DIARIA and pular_fim_de_semana and atual.weekday() >= 5:
            atual += timedelta(days=1)
            continue
        datas.append(atual)
        atual += passo
    return datas


def datas_em_conflito(datas, ambiente, horario):
    return sorted(
        Agendamento.objects.filter(data__in=datas, ambiente=ambiente, horario=horario)
        .values_list('data', flat=True)
    )


def criar_agendamentos(dados, usuario, ignorar_conflitos=False):
    """Cria um agendamento ou uma série inteira.

    Se alguma data já estiver ocupada e ignorar_conflitos for False, nada é
    criado e as datas em conflito são devolvidas para o usuário decidir. Com
    ignorar_conflitos, cria só as datas livres. Tudo acontece numa transação:
    ou a série inteira (sem os conflitos) é salva, ou nada é.
    """
    datas = gerar_datas(
        dados['data'], dados['recorrencia'], dados['quantidade'], dados.get('pular_fim_de_semana', False)
    )
    conflitos = datas_em_conflito(datas, dados['ambiente'], dados['horario'])
    if conflitos and not ignorar_conflitos:
        return ResultadoCriacao(conflitos=conflitos)

    livres = [d for d in datas if d not in conflitos]
    serie = uuid.uuid4() if len(datas) > 1 else None
    professor = usuario.get_full_name() or usuario.first_name or usuario.username

    novos = [
        Agendamento(
            usuario=usuario,
            data=data,
            ambiente=dados['ambiente'],
            horario=dados['horario'],
            professor=professor,
            turma=dados['turma'],
            aula=dados['aula'],
            segmento=dados['segmento'],
            recorrencia=dados['recorrencia'],
            serie=serie,
        )
        for data in livres
    ]
    try:
        with transaction.atomic():
            for agendamento in novos:
                agendamento.save()
    except IntegrityError:
        # Outra pessoa reservou o mesmo horário entre a checagem e a gravação
        return ResultadoCriacao(conflitos=datas_em_conflito(datas, dados['ambiente'], dados['horario']))

    return ResultadoCriacao(criados=novos, conflitos=conflitos)
