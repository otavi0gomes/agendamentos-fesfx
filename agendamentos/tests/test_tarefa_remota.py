"""Tarefa diária chamada pelo computador da escola (conta sem tarefa agendada)"""
from unittest import mock

from django.core.cache import cache
from django.core.management import CommandError
from django.test import override_settings
from django.urls import reverse

from ..models import EventoSeguranca
from .base import BaseTestCase

CHAVE = 'chave-de-teste-da-tarefa'


@override_settings(TAREFAS_CHAVE=CHAVE)
class TarefaRemotaTests(BaseTestCase):
    def setUp(self):
        cache.clear()
        self.url = reverse('api_tarefas_diarias')

    def chamar(self, chave=CHAVE):
        return self.client.post(self.url, HTTP_AUTHORIZATION=f'Bearer {chave}')

    @override_settings(TAREFAS_CHAVE='')
    def test_sem_chave_configurada_o_endereco_nao_existe(self):
        self.assertEqual(self.chamar('qualquer').status_code, 404)

    def test_chave_errada_e_recusada_e_registrada(self):
        with mock.patch('django.core.management.call_command') as comando:
            resposta = self.chamar('errada')
        self.assertEqual(resposta.status_code, 403)
        comando.assert_not_called()
        self.assertTrue(EventoSeguranca.objects.filter(detalhe__icontains='tarefa diária').exists())

    def test_so_aceita_post(self):
        self.assertEqual(self.client.get(self.url, HTTP_AUTHORIZATION=f'Bearer {CHAVE}').status_code, 405)

    def test_roda_a_tarefa_uma_vez_por_dia(self):
        def falso(nome, stdout=None, **_):
            stdout.write('Backup: arquivo\nTarefas do dia concluídas.\n')
        with mock.patch('django.core.management.call_command', side_effect=falso) as comando:
            primeira = self.chamar()
            segunda = self.chamar()
        self.assertEqual(primeira.status_code, 200)
        self.assertEqual(primeira.json()['saida'], ['Backup: arquivo', 'Tarefas do dia concluídas.'])
        self.assertEqual(segunda.status_code, 409)
        self.assertEqual(comando.call_count, 1)
        comando.assert_called_with('tarefas_diarias', stdout=mock.ANY)

    def test_se_falhar_pode_tentar_de_novo_no_mesmo_dia(self):
        with mock.patch('django.core.management.call_command', side_effect=CommandError('Falhou: backup')):
            resposta = self.chamar()
        self.assertEqual(resposta.status_code, 500)
        self.assertIn('backup', resposta.json()['erro'])
        with mock.patch('django.core.management.call_command') as comando:
            self.assertEqual(self.chamar().status_code, 200)
        comando.assert_called_once()

    def test_de_verdade_faz_o_backup(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as pasta, mock.patch.dict('os.environ', {'BACKUP_PASTA': pasta}), \
                mock.patch('agendamentos.management.commands.tarefas_diarias.fazer_backup',
                           return_value=Path(pasta) / 'agendamentos-teste.sqlite3') as backup:
            (Path(pasta) / 'agendamentos-teste.sqlite3').write_bytes(b'banco')  # a cópia por e-mail compacta o arquivo
            resposta = self.chamar()
        self.assertEqual(resposta.status_code, 200, resposta.content)
        backup.assert_called_once()
        self.assertTrue(any('Tarefas do dia concluídas' in linha for linha in resposta.json()['saida']))
