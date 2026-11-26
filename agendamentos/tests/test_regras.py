import uuid
from datetime import timedelta

from django.conf import settings
from django.core import mail
from django.urls import reverse

from ..models import Agendamento
from .base import BaseTestCase


class ReservasPassadasTest(BaseTestCase):
    def setUp(self):
        self.passada = self.criar_agendamento(data=self.hoje - timedelta(days=2), aula='Aula Antiga')

    def test_professor_nao_exclui_reserva_que_ja_aconteceu(self):
        self.entrar(self.professor)
        resposta = self.client.post(reverse('deletar_agendamento', args=[self.passada.pk]))
        self.assertEqual(resposta.status_code, 403)
        self.assertContains(resposta, 'fazem parte do histórico', status_code=403)
        self.assertTrue(Agendamento.objects.filter(pk=self.passada.pk).exists())

    def test_cartao_de_reserva_passada_nao_tem_editar_nem_excluir_para_professor(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('reservas'), {'busca': 'Antiga', 'filtrar': '1'})
        self.assertContains(resposta, 'já aconteceu')
        self.assertNotContains(resposta, reverse('deletar_agendamento', args=[self.passada.pk]))
        self.assertNotContains(resposta, reverse('editar_agendamento', args=[self.passada.pk]))

    def test_coordenacao_exclui_reserva_passada(self):
        self.entrar(self.coordenador)
        self.client.post(reverse('deletar_agendamento', args=[self.passada.pk]))
        self.assertFalse(Agendamento.objects.filter(pk=self.passada.pk).exists())

    def test_excluir_serie_nao_apaga_o_que_ja_aconteceu(self):
        serie = uuid.uuid4()
        self.passada.serie = serie
        self.passada.save()
        futura_1 = self.criar_agendamento(data=self.amanha, serie=serie)
        futura_2 = self.criar_agendamento(data=self.daqui_5, serie=serie)
        # Excluir a série saindo de uma reserva futura leva as futuras e deixa a passada no histórico
        self.entrar(self.coordenador)
        self.client.post(reverse('deletar_agendamento', args=[futura_1.pk]), {'serie': '1'})
        self.assertTrue(Agendamento.objects.filter(pk=self.passada.pk).exists())
        self.assertFalse(Agendamento.objects.filter(pk__in=[futura_1.pk, futura_2.pk]).exists())


class AvisosAoDonoTest(BaseTestCase):
    def setUp(self):
        self.reserva = self.criar_agendamento(horario=self.manha_1)

    def test_coordenacao_edita_e_o_dono_e_avisado(self):
        self.entrar(self.coordenador)
        self.client.post(reverse('editar_agendamento', args=[self.reserva.pk]),
                         self.dados_formulario(horario=self.manha_2.pk, aula='Aula Mudada'))
        self.assertEqual(mail.outbox[-1].to, ['prof_a@example.com'])
        self.assertIn('foi alterada', mail.outbox[-1].subject)
        self.assertIn('07:00', mail.outbox[-1].body)
        self.assertIn('07:50', mail.outbox[-1].body)

    def test_coordenacao_exclui_e_o_dono_e_avisado(self):
        self.entrar(self.coordenador)
        self.client.post(reverse('deletar_agendamento', args=[self.reserva.pk]))
        self.assertEqual(mail.outbox[-1].to, ['prof_a@example.com'])
        self.assertIn('cancelado', mail.outbox[-1].subject)

    def test_dono_alterando_a_propria_reserva_nao_recebe_aviso(self):
        self.entrar(self.professor)
        self.client.post(reverse('editar_agendamento', args=[self.reserva.pk]),
                         self.dados_formulario(horario=self.manha_2.pk))
        self.client.post(reverse('deletar_agendamento', args=[self.reserva.pk]))
        self.assertEqual(len(mail.outbox), 0)


class SessaoTest(BaseTestCase):
    def test_sessao_curta_e_fecha_com_o_navegador(self):
        self.assertEqual(settings.SESSION_COOKIE_AGE, 8 * 3600)
        self.assertTrue(settings.SESSION_EXPIRE_AT_BROWSER_CLOSE)
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'))
        cookie = resposta.cookies.get(settings.SESSION_COOKIE_NAME)
        self.assertIsNotNone(cookie)
        self.assertEqual(cookie['max-age'], '')  # cookie de sessão: some ao fechar o navegador


class AvisosEmSegundoPlanoTest(BaseTestCase):
    def test_aviso_sai_numa_thread_depois_de_gravar(self):
        from unittest import mock
        from django.test import override_settings
        reserva = self.criar_agendamento(horario=self.manha_1)
        self.entrar(self.coordenador)
        with override_settings(EMAIL_EM_SEGUNDO_PLANO=True), \
                mock.patch('agendamentos.services.envio.threading.Thread') as thread, \
                self.captureOnCommitCallbacks(execute=True):
            resposta = self.client.post(reverse('deletar_agendamento', args=[reserva.pk]))
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(len(mail.outbox), 0)  # não saiu durante o clique
        thread.assert_called_once()
        self.assertEqual(thread.call_args.kwargs['args'][2], ['prof_a@example.com'])
        thread.return_value.start.assert_called_once()

    def test_falha_no_envio_nao_derruba_nada(self):
        from unittest import mock
        from ..services.envio import enviar_agora
        with mock.patch('agendamentos.services.envio.EmailMessage.send', side_effect=OSError('sem rede')), \
                self.assertLogs('agendamentos.services.envio', level='ERROR'):
            self.assertFalse(enviar_agora("Assunto", "Corpo", ["a@example.com"]))
