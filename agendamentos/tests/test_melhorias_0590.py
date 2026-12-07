"""0.59.0-alfa: bloqueio de login por conta, backup por e-mail, /saude/, resumo da semana,
repetir a semana, sugestão de ambiente livre e mapa de uso"""

import os
import tempfile
import time
from datetime import date, timedelta
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse

from ..management.commands import backup_banco, tarefas_diarias
from ..models import Agendamento, Configuracao, DiaSemAula, EventoSeguranca, HistoricoReserva, PerfilUsuario
from ..services.repetir_semana import planejar, semana_de_origem
from ..views.relatorios import mapa_de_uso
from .base import SENHA, BaseTestCase


@override_settings(MFA_ATIVO=False, LOGIN_MAX_TENTATIVAS=3, LOGIN_MAX_POR_CONTA=5, LOGIN_MAX_POR_REDE=8)
class BloqueioDeLoginPorContaTest(BaseTestCase):
    def setUp(self):
        cache.clear()

    def tentar(self, email, senha='errada', ip='10.0.0.1'):
        return self.client.post(reverse('login'), {'username': email, 'password': senha}, REMOTE_ADDR=ip)

    def bloqueado(self, resposta):
        return resposta.status_code == 200 and any('Muitas tentativas' in str(m) for m in resposta.context['messages'])

    def test_erros_de_uma_pessoa_nao_travam_os_colegas_da_mesma_rede(self):
        for _ in range(3):
            self.tentar('prof_a@example.com')
        self.assertTrue(self.bloqueado(self.tentar('prof_a@example.com', SENHA)))
        resposta = self.tentar('prof_b@example.com', SENHA)
        self.assertRedirects(resposta, reverse('home'), fetch_redirect_response=False)

    def test_a_mesma_conta_de_varias_redes_tambem_bloqueia(self):
        for n in range(5):
            self.tentar('prof_a@example.com', ip=f'10.0.1.{n}')
        self.assertTrue(self.bloqueado(self.tentar('prof_a@example.com', SENHA, ip='10.0.9.9')))

    def test_muitos_erros_da_mesma_rede_bloqueiam_a_rede(self):
        for n in range(8):
            self.tentar(f'pessoa{n}@example.com')
        self.assertTrue(self.bloqueado(self.tentar('prof_b@example.com', SENHA)))
        # Outra rede segue entrando
        resposta = self.tentar('prof_b@example.com', SENHA, ip='10.9.9.9')
        self.assertRedirects(resposta, reverse('home'), fetch_redirect_response=False)

    def test_senha_certa_zera_a_contagem_da_conta(self):
        for _ in range(2):
            self.tentar('prof_a@example.com')
        self.tentar('prof_a@example.com', SENHA)
        self.client.logout()
        for _ in range(2):
            self.tentar('prof_a@example.com')
        resposta = self.tentar('prof_a@example.com', SENHA)
        self.assertRedirects(resposta, reverse('home'), fetch_redirect_response=False)


class BackupPorEmailTest(BaseTestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.arquivo = Path(self.pasta.name) / 'agendamentos-20261021-180000.sqlite3'
        self.arquivo.write_bytes(b'conteudo do banco ' * 100)

    def test_envia_zip_para_cada_administrador_e_registra(self):
        enviados = backup_banco.enviar_backup_por_email(self.arquivo)
        self.assertEqual(enviados, 1)
        self.assertEqual(mail.outbox[0].to, ['admin@example.com'])
        nome, conteudo, tipo = mail.outbox[0].attachments[0]
        self.assertEqual((nome, tipo), ('agendamentos-20261021-180000.zip', 'application/zip'))
        self.assertTrue(conteudo.startswith(b'PK'))
        self.assertTrue(EventoSeguranca.objects.filter(tipo=EventoSeguranca.BACKUP, usuario=self.admin,
                                                       detalhe='Cópia enviada por e-mail').exists())

    def test_professor_e_coordenacao_nao_recebem(self):
        backup_banco.enviar_backup_por_email(self.arquivo)
        destinos = [d for m in mail.outbox for d in m.to]
        self.assertNotIn('prof_a@example.com', destinos)
        self.assertNotIn('coord@example.com', destinos)

    def test_arquivo_grande_demais_vai_sem_anexo(self):
        with mock.patch.object(backup_banco, 'MAX_ANEXO_MB', 0):
            backup_banco.enviar_backup_por_email(self.arquivo)
        self.assertEqual(mail.outbox[0].attachments, [])
        self.assertIn('grande demais', mail.outbox[0].body)

    def _rodar_tarefa(self):
        with mock.patch.object(tarefas_diarias, 'fazer_backup', return_value=self.arquivo):
            call_command('tarefas_diarias', '--sem-lembretes', stdout=StringIO())

    def test_tarefa_diaria_envia_quando_ligado(self):
        self._rodar_tarefa()
        self.assertEqual(len(mail.outbox), 1)

    def test_tarefa_diaria_nao_envia_quando_desligado(self):
        Configuracao(backup_por_email=False).save()
        self._rodar_tarefa()
        self.assertEqual(len(mail.outbox), 0)


class SaudeTest(BaseTestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        ambiente = mock.patch.dict(os.environ, {'BACKUP_PASTA': self.pasta.name})
        ambiente.start()
        self.addCleanup(ambiente.stop)

    def test_responde_sem_login_e_sem_dados(self):
        resposta = self.client.get(reverse('saude'))
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.json()
        self.assertEqual(dados['situacao'], 'ok')
        self.assertEqual(dados['banco'], 'ok')
        self.assertEqual(dados['backup'], 'nenhum')
        # Só isso: nada de reservas nem de contas (a versão entrou em 07/12/2026 para o script de atualização)
        self.assertEqual(set(dados), {'situacao', 'banco', 'backup', 'horas_desde_o_backup', 'versao'})
        self.assertIn('no-cache', resposta['Cache-Control'])

    def test_backup_recente_e_atrasado(self):
        arquivo = Path(self.pasta.name) / 'agendamentos-1.sqlite3'
        arquivo.write_bytes(b'x')
        self.assertEqual(self.client.get(reverse('saude')).json()['backup'], 'ok')
        dois_dias = time.time() - 48 * 3600
        os.utime(arquivo, (dois_dias, dois_dias))
        dados = self.client.get(reverse('saude')).json()
        self.assertEqual(dados['backup'], 'atrasado')
        self.assertGreaterEqual(dados['horas_desde_o_backup'], 47)

    def test_banco_fora_responde_503(self):
        with mock.patch('agendamentos.views.saude.connection.cursor', side_effect=Exception('caiu')):
            resposta = self.client.get(reverse('saude'))
        self.assertEqual(resposta.status_code, 503)
        self.assertEqual(resposta.json()['situacao'], 'fora')


class ResumoDaSemanaTest(BaseTestCase):
    # Semana de segunda 26/10 a sábado 31/10 (o relógio dos testes está na quarta 21/10)
    SEGUNDA = date(2026, 10, 26)

    def test_um_email_por_professor_com_as_reservas_da_semana(self):
        self.criar_agendamento(data=self.SEGUNDA, horario=self.manha_1)
        self.criar_agendamento(data=self.SEGUNDA + timedelta(days=3), horario=self.tarde_1, ambiente=self.sala)
        self.criar_agendamento(data=self.SEGUNDA + timedelta(days=7))  # semana seguinte: não entra
        enviados = tarefas_diarias.enviar_resumos_da_semana(self.SEGUNDA)
        self.assertEqual(enviados, 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, ['prof_a@example.com'])
        self.assertEqual(email.subject, 'Sua semana: 2 reservas de 26/10 a 31/10')
        self.assertIn('Segunda, 26/10', email.body)
        self.assertIn('Quinta, 29/10', email.body)
        self.assertNotIn('02/11', email.body)
        self.assertTrue(email.attachments[0][0].endswith('.ics'))

    def test_quem_desligou_o_lembrete_nao_recebe(self):
        PerfilUsuario.objects.update_or_create(usuario=self.professor, defaults={'receber_lembrete': False})
        self.criar_agendamento(data=self.SEGUNDA)
        self.assertEqual(tarefas_diarias.enviar_resumos_da_semana(self.SEGUNDA), 0)

    def _rodar_no_dia(self, dia):
        with mock.patch.object(tarefas_diarias.timezone, 'localdate', return_value=dia):
            call_command('tarefas_diarias', '--sem-backup', stdout=StringIO())

    def test_tarefa_manda_so_no_domingo(self):
        self.criar_agendamento(data=self.SEGUNDA)
        Configuracao(lembrete_vespera=False).save()
        self._rodar_no_dia(self.SEGUNDA - timedelta(days=2))  # sábado
        self.assertEqual(len(mail.outbox), 0)
        self._rodar_no_dia(self.SEGUNDA - timedelta(days=1))  # domingo
        self.assertEqual(len(mail.outbox), 1)

    def test_tarefa_respeita_a_configuracao(self):
        self.criar_agendamento(data=self.SEGUNDA)
        Configuracao(lembrete_vespera=False, resumo_semanal=False).save()
        self._rodar_no_dia(self.SEGUNDA - timedelta(days=1))
        self.assertEqual(len(mail.outbox), 0)


class RepetirSemanaTest(BaseTestCase):
    # Hoje (testes): quarta 21/10, 06:30. Semana passada: 12/10 a 17/10; esta: 19/10 a 24/10.
    def setUp(self):
        self.turma_1a = self.turma('1A')

    def reserva(self, data, **campos):
        return self.criar_agendamento(data=data, turma=self.turma_1a, **campos)

    def test_planeja_com_o_motivo_de_cada_uma(self):
        livre = self.reserva(date(2026, 10, 15), horario=self.manha_1)            # qui -> 22/10
        passou = self.reserva(date(2026, 10, 12), horario=self.manha_1)           # seg -> 19/10 (passou)
        ocupada = self.reserva(date(2026, 10, 16), horario=self.manha_1)          # sex -> 23/10
        self.criar_agendamento(usuario=self.outro_professor, data=date(2026, 10, 23), horario=self.manha_1)
        minha = self.reserva(date(2026, 10, 16), horario=self.manha_2)            # sex -> 23/10
        self.reserva(date(2026, 10, 23), horario=self.manha_2)
        fechado = self.reserva(date(2026, 10, 17), horario=self.manha_1)          # sáb -> 24/10
        DiaSemAula.objects.create(data=date(2026, 10, 24), descricao='Recesso')
        self.criar_agendamento(usuario=self.outro_professor, data=date(2026, 10, 14), horario=self.tarde_1)

        plano = {item['original'].pk: item for item in planejar(self.professor, semana_de_origem('esta'))}
        self.assertEqual(set(plano), {livre.pk, passou.pk, ocupada.pk, minha.pk, fechado.pk})
        self.assertEqual(plano[livre.pk]['motivo'], '')
        self.assertEqual(plano[livre.pk]['data'], date(2026, 10, 22))
        self.assertEqual(plano[passou.pk]['motivo'], 'Já passou.')
        self.assertEqual(plano[ocupada.pk]['motivo'], 'Já reservado por outra pessoa.')
        self.assertEqual(plano[minha.pk]['motivo'], 'Você já reservou.')
        self.assertIn('Recesso', plano[fechado.pk]['motivo'])

    def test_turma_desativada_nao_repete(self):
        original = self.reserva(date(2026, 10, 15))
        self.turma_1a.ativo = False
        self.turma_1a.save()
        plano = planejar(self.professor, semana_de_origem('esta'))
        self.assertEqual(plano[0]['motivo'], 'Turma desativada ou de outro ano letivo.')
        self.assertEqual(plano[0]['original'], original)

    def test_tela_mostra_e_cria_so_as_marcadas(self):
        a = self.reserva(date(2026, 10, 15), horario=self.manha_1)
        b = self.reserva(date(2026, 10, 15), horario=self.manha_2)
        self.entrar(self.professor)
        resposta = self.client.get(reverse('repetir_semana') + '?para=esta')
        self.assertContains(resposta, 'Repetir as marcadas')
        self.assertContains(resposta, 'Quinta-feira, 22/10')
        resposta = self.client.post(reverse('repetir_semana'), {'para': 'esta', 'reserva': [a.pk]})
        self.assertRedirects(resposta, reverse('home'), fetch_redirect_response=False)
        nova = Agendamento.objects.get(data=date(2026, 10, 22))
        self.assertEqual((nova.horario, nova.turma, nova.aula, nova.usuario), (a.horario, a.turma, a.aula, self.professor))
        self.assertFalse(Agendamento.objects.filter(data=date(2026, 10, 22), horario=b.horario).exists())
        self.assertTrue(HistoricoReserva.objects.filter(numero_reserva=nova.pk, acao=HistoricoReserva.CRIADA).exists())

    def test_quem_reservou_antes_fica_e_a_tela_avisa(self):
        a = self.reserva(date(2026, 10, 15))
        self.criar_agendamento(usuario=self.outro_professor, data=date(2026, 10, 22))
        self.entrar(self.professor)
        resposta = self.client.post(reverse('repetir_semana'), {'para': 'esta', 'reserva': [a.pk]}, follow=True)
        self.assertContains(resposta, 'Ficaram de fora')
        self.assertEqual(Agendamento.objects.filter(data=date(2026, 10, 22)).count(), 1)

    def test_nao_copia_reserva_de_outra_pessoa(self):
        alheia = self.criar_agendamento(usuario=self.outro_professor, data=date(2026, 10, 15))
        self.entrar(self.professor)
        self.client.post(reverse('repetir_semana'), {'para': 'esta', 'reserva': [alheia.pk]})
        self.assertFalse(Agendamento.objects.filter(data=date(2026, 10, 22)).exists())

    def test_desta_semana_para_a_proxima(self):
        self.reserva(date(2026, 10, 22))
        self.entrar(self.professor)
        self.client.post(reverse('repetir_semana'), {'para': 'proxima',
                                                     'reserva': [Agendamento.objects.get().pk]})
        self.assertTrue(Agendamento.objects.filter(data=date(2026, 10, 29)).exists())

    def test_sem_permissao_volta_para_reservas(self):
        self.entrar(self.sem_permissao)
        self.assertRedirects(self.client.get(reverse('repetir_semana')), reverse('home'), fetch_redirect_response=False)

    def test_menu_da_pagina_reservas_tem_o_atalho(self):
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('home')), reverse('repetir_semana'))


class AmbienteBloqueadoSugereOutroTest(BaseTestCase):
    def test_email_traz_os_outros_ambientes_livres(self):
        self.criar_agendamento(ambiente=self.lab, horario=self.manha_1)
        # A sala já está ocupada nesse horário: não pode ser sugerida
        self.criar_agendamento(usuario=self.outro_professor, ambiente=self.sala, horario=self.manha_1)
        self.entrar(self.admin)
        self.client.post(reverse('lista_dias_sem_aula'), {
            'inicio': self.daqui_5.isoformat(), 'descricao': 'Manutenção', 'ambiente': self.lab.pk})
        email = next(m for m in mail.outbox if m.to == ['prof_a@example.com'])
        self.assertIn('Livre no mesmo horário:', email.body)
        self.assertIn(self.anfiteatro.nome, email.body)
        linha = next(l for l in email.body.splitlines() if 'Livre no mesmo horário' in l)
        self.assertNotIn(self.sala.nome, linha)
        self.assertNotIn(self.lab.nome, linha)

    def test_dia_inteiro_sem_aula_nao_sugere(self):
        self.criar_agendamento()
        self.entrar(self.admin)
        self.client.post(reverse('lista_dias_sem_aula'), {'inicio': self.daqui_5.isoformat(), 'descricao': 'Feriado'})
        email = next(m for m in mail.outbox if m.to == ['prof_a@example.com'])
        self.assertNotIn('Livre no mesmo horário', email.body)


class MapaDeUsoTest(BaseTestCase):
    def test_parte_reservada_por_horario_e_dia_da_semana(self):
        quinta = date(2026, 10, 22)
        self.criar_agendamento(data=quinta, horario=self.manha_1, ambiente=self.lab)
        self.criar_agendamento(data=quinta, horario=self.manha_1, ambiente=self.sala, usuario=self.outro_professor)
        mapa = mapa_de_uso(quinta, quinta)
        self.assertEqual(mapa['dias'], ['Quinta'])
        linha = next(l for l in mapa['linhas'] if l['horario'] == self.manha_1)
        n_ambientes = linha['celulas'][0]['capacidade']
        self.assertEqual(linha['celulas'][0]['reservas'], 2)
        self.assertEqual(linha['celulas'][0]['porcentagem'], round(200 / n_ambientes))
        self.assertIn('Quinta 07:50', mapa['sem_reserva'])
        self.assertNotIn('Quinta 07:00', mapa['sem_reserva'])

    def test_so_o_ambiente_do_filtro(self):
        quinta = date(2026, 10, 22)
        self.criar_agendamento(data=quinta, horario=self.manha_1, ambiente=self.lab)
        mapa = mapa_de_uso(quinta, quinta, self.sala)
        linha = next(l for l in mapa['linhas'] if l['horario'] == self.manha_1)
        self.assertEqual((linha['celulas'][0]['reservas'], linha['celulas'][0]['porcentagem']), (0, 0))

    def test_aparece_para_coordenacao_e_nao_para_professor(self):
        self.entrar(self.admin)
        self.assertContains(self.client.get(reverse('relatorios')), 'Mapa de uso')
        self.entrar(self.professor)
        self.assertNotContains(self.client.get(reverse('relatorios')), 'Mapa de uso')
