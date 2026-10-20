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
from django.core.mail import send_mail
from django.db import transaction

logger = logging.getLogger(__name__)


def _enviar(assunto, corpo, destinos):
    try:
        send_mail(assunto, corpo, None, destinos)
    except Exception:  # noqa: BLE001 - um aviso que falhou não pode derrubar nada
        logger.exception('Falha ao enviar o aviso "%s" para %s', assunto, ', '.join(destinos))


def enviar_depois(assunto, corpo, destinos):
    destinos = [d for d in destinos if d]
    if not destinos:
        return
    if not settings.EMAIL_EM_SEGUNDO_PLANO:
        _enviar(assunto, corpo, destinos)
        return
    transaction.on_commit(
        lambda: threading.Thread(target=_enviar, args=(assunto, corpo, destinos), daemon=True).start()
    )
