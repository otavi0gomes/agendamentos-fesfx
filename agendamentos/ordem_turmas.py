"""Ordem natural das turmas: 1º A, 2º A, ..., 9º A, 10, 11, ... (e não 10, 11, 1º A, 20, 2º A, como texto)

As listas de turmas (nova reserva, filtros, primeiro acesso, Usuários) saem do banco ordenadas por ano e
segmento, mas o banco compara o nome letra por letra. Aqui os números do nome contam como números.
"""


def chave_natural(texto):
    """"Turma 10" depois de "Turma 9" (a mesma regra das salas: models.ordem_natural)"""
    from .models import ordem_natural
    return ordem_natural(texto or '')


def chave_turma(turma, ano_decrescente=False):
    """Ano letivo, segmento (na ordem da escola) e o nome em ordem natural"""
    segmento = turma.segmento
    return (-turma.ano if ano_decrescente else turma.ano, segmento.ordem if segmento else 0,
            segmento.nome if segmento else '', chave_natural(turma.nome))


def ordenar_turmas(turmas, ano_decrescente=False):
    return sorted(turmas, key=lambda turma: chave_turma(turma, ano_decrescente))
