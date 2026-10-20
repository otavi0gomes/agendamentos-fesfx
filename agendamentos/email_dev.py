"""Envio de e-mail para desenvolvimento: mostra no terminal e salva em arquivo.

Cada mensagem (inclusive o código de acesso) aparece no terminal do runserver e
também é gravada em EMAIL_FILE_PATH (pasta emails_dev/), um arquivo por e-mail,
para ser aberta mesmo quando o terminal do servidor não está à vista.
Arquivos com mais de EMAIL_DEV_DIAS dias (padrão 7) são apagados a cada envio.
"""

import time
from pathlib import Path

from django.conf import settings
from django.core.mail.backends.console import EmailBackend as ConsoleBackend
from django.utils import timezone


class ConsoleEArquivoBackend(ConsoleBackend):
    def send_messages(self, email_messages):
        enviados = super().send_messages(email_messages)
        pasta = Path(settings.EMAIL_FILE_PATH)
        pasta.mkdir(parents=True, exist_ok=True)
        self._apagar_antigos(pasta)
        for indice, mensagem in enumerate(email_messages or []):
            nome = f'{timezone.localtime():%Y%m%d-%H%M%S-%f}-{indice}.txt'
            texto = (
                f'Para: {", ".join(mensagem.to)}\n'
                f'Assunto: {mensagem.subject}\n'
                f'Data: {timezone.localtime():%d/%m/%Y %H:%M:%S}\n\n'
                f'{mensagem.body}'
            )
            (pasta / nome).write_text(texto, encoding='utf-8')
        return enviados

    @staticmethod
    def _apagar_antigos(pasta):
        limite = time.time() - getattr(settings, 'EMAIL_DEV_DIAS', 7) * 86400
        for arquivo in pasta.glob('*.txt'):
            try:
                if arquivo.stat().st_mtime < limite:
                    arquivo.unlink()
            except OSError:
                pass  # outro processo pode ter apagado ou estar usando o arquivo
