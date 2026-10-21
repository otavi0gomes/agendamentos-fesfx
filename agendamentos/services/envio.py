"""Envio de avisos por e-mail sem prender quem clicou.

Os avisos (reserva feita, alterada, excluída, transferida...) saem numa thread
depois que a gravação no banco termina. Se o servidor de e-mail estiver lento, a
tela responde na hora. O código de acesso do login não passa por aqui: ele sai
na hora, porque a tela precisa avisar se o envio falhou.

EMAIL_EM_SEGUNDO_PLANO=false volta a enviar na hora (os testes usam assim).
"""

import logging
import threading

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import transaction

logger = logging.getLogger(__name__)


def enviar_agora(assunto, corpo, destinos, anexos=None):
    """Envia na hora; devolve True se saiu. anexos: [(nome, conteúdo, tipo)], ex.: o convite .ics"""
    try:
        mensagem = EmailMessage(assunto, corpo, None, destinos)
        for nome, conteudo, tipo in anexos or []:
            mensagem.attach(nome, conteudo, tipo)
        mensagem.send()
        return True
    except Exception:  # noqa: BLE001 - um aviso que falhou não pode derrubar nada
        logger.exception('Falha ao enviar o aviso "%s" para %s', assunto, ', '.join(destinos))
        return False



def enviar_depois(assunto, corpo, destinos, anexos=None):
    destinos = [d for d in destinos if d]
    if not destinos:
        return
    if not settings.EMAIL_EM_SEGUNDO_PLANO:
        enviar_agora(assunto, corpo, destinos, anexos)
        return
    transaction.on_commit(
        lambda: threading.Thread(target=enviar_agora, args=(assunto, corpo, destinos, anexos), daemon=True).start()
    )
