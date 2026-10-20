"""Avisos por e-mail ao dono de uma reserva criada, alterada ou excluída por outra pessoa"""

import logging
from collections import defaultdict

from django.core.mail import send_mail

from ..usuarios import nome_exibicao

logger = logging.getLogger(__name__)


def descrever(agendamento):
    return (f'{agendamento.data:%d/%m/%Y}, {agendamento.horario} — {agendamento.ambiente.nome} '
            f'({agendamento.turma}, {agendamento.aula})')


def _enviar(destinatario, assunto, corpo):
    if not destinatario.email or not destinatario.is_active:
        return
    try:
        send_mail(assunto, corpo, None, [destinatario.email])
    except Exception:  # noqa: BLE001 - o aviso não pode impedir a alteração
        logger.exception('Falha ao avisar o usuário %s', destinatario.pk)


def avisar_criacao(dono, agendamentos, autor):
    """O administrador reservou em nome de outra pessoa"""
    if not agendamentos or dono.pk == autor.pk:
        return
    lista = '\n'.join(f'- {descrever(a)}' for a in agendamentos)
    _enviar(
        dono,
        'Reserva feita para você' if len(agendamentos) == 1 else f'{len(agendamentos)} reservas feitas para você',
        f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
        f'{nome_exibicao(autor)} fez {"esta reserva" if len(agendamentos) == 1 else "estas reservas"} '
        f'em seu nome no Sistema de Agendamentos CSFX:\n\n{lista}\n\n'
        'Ela aparece na sua agenda, e você pode editar ou excluir como qualquer reserva sua.\n',
    )


def avisar_transferencia(antigo, agendamento, autor):
    """O administrador passou a reserva para outro professor: avisa quem era o dono"""
    if antigo is None or antigo.pk == autor.pk:
        return
    _enviar(
        antigo,
        'Sua reserva passou para outro professor',
        f'Olá{", " + antigo.first_name if antigo.first_name else ""}!\n\n'
        f'{nome_exibicao(autor)} passou esta reserva para {agendamento.professor}:\n\n'
        f'- {descrever(agendamento)}\n\n'
        'Ela não aparece mais na sua agenda. Se tiver dúvidas, fale com a coordenação.\n',
    )


def avisar_alteracao(dono, antes, depois, autor):
    """antes: texto da reserva antes da edição; depois: a reserva já salva"""
    if dono is None or dono.pk == autor.pk:
        return
    _enviar(
        dono,
        'Sua reserva foi alterada',
        f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
        f'{nome_exibicao(autor)} alterou uma reserva sua no Sistema de Agendamentos CSFX.\n\n'
        f'Antes:  {antes}\nAgora:  {descrever(depois)}\n\n'
        'Se tiver dúvidas, fale com quem fez a alteração ou com a coordenação.\n',
    )


def avisar_exclusao(agendamentos, autor):
    """Uma mensagem por dono, listando as reservas dele que foram excluídas por outra pessoa"""
    por_dono = defaultdict(list)
    for agendamento in agendamentos:
        if agendamento.usuario_id and agendamento.usuario_id != autor.pk:
            por_dono[agendamento.usuario].append(descrever(agendamento))
    for dono, linhas in por_dono.items():
        lista = '\n'.join(f'- {linha}' for linha in linhas)
        _enviar(
            dono,
            'Reserva excluída' if len(linhas) == 1 else f'{len(linhas)} reservas excluídas',
            f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
            f'{nome_exibicao(autor)} excluiu {"esta reserva sua" if len(linhas) == 1 else "estas reservas suas"} '
            f'no Sistema de Agendamentos CSFX:\n\n{lista}\n\n'
            'O horário ficou livre. Se precisar dele, faça uma nova reserva.\n',
        )
