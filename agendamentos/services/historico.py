"""Histórico de alterações das reservas: quem fez o quê, quando e o que mudou.

Cada criação, alteração, troca de professor, exclusão e restauração vira uma linha
em HistoricoReserva. A linha guarda um retrato em texto da reserva, então continua
legível mesmo depois que a reserva é excluída.
"""

from ..models import HistoricoReserva
from ..usuarios import nome_exibicao

# Campos comparados na edição, com o nome que aparece no histórico
CAMPOS = [
    ('data', 'Data', lambda a: f'{a.data:%d/%m/%Y}'),
    ('horario', 'Horário', lambda a: str(a.horario)),
    ('ambiente', 'Ambiente', lambda a: a.ambiente.nome),
    ('turma', 'Turma', lambda a: f'{a.turma.nome} · {a.turma.segmento.nome}'),
    ('aula', 'Aula', lambda a: a.aula),
    ('unidades', 'Unidades', lambda a: str(a.unidades) if a.ambiente.eh_equipamento else '1'),
    ('professor', 'Professor', lambda a: a.professor),
]


def retrato(agendamento):
    """Os campos da reserva em texto, para comparar antes e depois"""
    return {nome: mostrar(agendamento) for nome, _, mostrar in CAMPOS}


def diferencas(antes, depois):
    rotulos = {nome: rotulo for nome, rotulo, _ in CAMPOS}
    return '; '.join(f'{rotulos[c]}: {antes[c]} → {depois[c]}' for c in antes if antes[c] != depois.get(c))


def descrever(agendamento):
    return (f'{agendamento.data:%d/%m/%Y}, {agendamento.horario} — {agendamento.ambiente.nome} '
            f'({agendamento.turma.nome}, {agendamento.aula}) · {agendamento.professor}')


def registrar(agendamentos, acao, autor, detalhes=''):
    """Uma linha por reserva. autor pode ser None (ex.: comando do servidor)."""
    HistoricoReserva.objects.bulk_create([
        HistoricoReserva(
            agendamento=a, numero_reserva=a.pk, acao=acao, reserva=descrever(a), detalhes=detalhes[:1000],
            autor=autor if autor and autor.pk else None,
            autor_nome=nome_exibicao(autor) if autor and autor.pk else 'Sistema',
        )
        for a in agendamentos
    ])
