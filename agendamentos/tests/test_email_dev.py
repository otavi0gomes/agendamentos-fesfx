import io
import os
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path

from django.core.mail import send_mail
from django.test import SimpleTestCase, override_settings


class EmailDeDesenvolvimentoTest(SimpleTestCase):
    def test_mostra_no_terminal_e_salva_em_arquivo(self):
        with tempfile.TemporaryDirectory() as pasta:
            with override_settings(EMAIL_BACKEND='agendamentos.email_dev.ConsoleEArquivoBackend',
                                   EMAIL_FILE_PATH=pasta), self.assertNoLogs(level='ERROR'),                     redirect_stdout(io.StringIO()) as terminal:
                enviados = send_mail('123456 é o seu código de acesso', 'Seu código: 123456', None, ['a@example.com'])
            self.assertEqual(enviados, 1)
            self.assertIn('Seu código: 123456', terminal.getvalue())
            arquivos = list(Path(pasta).glob('*.txt'))
            self.assertEqual(len(arquivos), 1)
            conteudo = arquivos[0].read_text(encoding='utf-8')
            self.assertIn('Para: a@example.com', conteudo)
            self.assertIn('Assunto: 123456 é o seu código de acesso', conteudo)
            self.assertIn('Seu código: 123456', conteudo)

    def test_apaga_arquivos_com_mais_de_uma_semana(self):
        with tempfile.TemporaryDirectory() as pasta:
            antigo = Path(pasta) / 'antigo.txt'
            recente = Path(pasta) / 'recente.txt'
            for arquivo in (antigo, recente):
                arquivo.write_text('x', encoding='utf-8')
            oito_dias = time.time() - 8 * 86400
            os.utime(antigo, (oito_dias, oito_dias))
            with override_settings(EMAIL_BACKEND='agendamentos.email_dev.ConsoleEArquivoBackend',
                                   EMAIL_FILE_PATH=pasta), redirect_stdout(io.StringIO()):
                send_mail('Assunto', 'Corpo', None, ['a@example.com'])
            self.assertFalse(antigo.exists())
            self.assertTrue(recente.exists())
            self.assertEqual(len(list(Path(pasta).glob('*.txt'))), 2)
