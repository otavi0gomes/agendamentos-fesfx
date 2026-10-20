import tempfile
from pathlib import Path

from django.core.mail import send_mail
from django.test import SimpleTestCase, override_settings


class EmailDeDesenvolvimentoTest(SimpleTestCase):
    def test_mostra_no_terminal_e_salva_em_arquivo(self):
        with tempfile.TemporaryDirectory() as pasta:
            with override_settings(EMAIL_BACKEND='agendamentos.email_dev.ConsoleEArquivoBackend',
                                   EMAIL_FILE_PATH=pasta), self.assertNoLogs(level='ERROR'):
                enviados = send_mail('123456 é o seu código de acesso', 'Seu código: 123456', None, ['a@example.com'])
            self.assertEqual(enviados, 1)
            arquivos = list(Path(pasta).glob('*.txt'))
            self.assertEqual(len(arquivos), 1)
            conteudo = arquivos[0].read_text(encoding='utf-8')
            self.assertIn('Para: a@example.com', conteudo)
            self.assertIn('Assunto: 123456 é o seu código de acesso', conteudo)
            self.assertIn('Seu código: 123456', conteudo)
