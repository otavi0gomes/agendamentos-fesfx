"""Erros de lógica achados na revisão do código contra o docs/REGRAS.md"""
from datetime import timedelta

from django.core import mail
from django.urls import reverse

from ..models import Agendamento, HistoricoReserva, InteresseHorario, OfertaHorario
from .base import BaseTestCase


class DesfazerComListaDeEsperaTests(BaseTestCase):
    """Regra 4.3: a reserva só volta se o horário ainda estiver livre. Guardado para a fila não é livre."""

    def setUp(self):
        self.reserva = self.criar_agendamento(usuario=self.admin, horario=self.manha_2, professor='Admin')
        self.entrar(self.admin)

    def test_desfazer_nao_passa_por_cima_do_horario_guardado_para_a_fila(self):
        InteresseHorario.objects.create(usuario=self.professor, data=self.daqui_5, ambiente=self.lab, turno='MATUTINO')
        self.client.post(reverse('deletar_agendamento', args=[self.reserva.pk]))
        oferta = OfertaHorario.objects.get()
        self.assertEqual(oferta.situacao, OfertaHorario.ABERTA)
        resposta = self.client.post(reverse('desfazer_exclusao'), follow=True)
        self.assertFalse(Agendamento.objects.filter(data=self.daqui_5, ambiente=self.lab, horario=self.manha_2).exists())
        self.assertContains(resposta, 'guardado para a lista de espera')
        # Quem estava na fila continua com o horário guardado e consegue reservar
        self.entrar(self.professor)
        self.client.post(reverse('home'), self.dados_formulario())
        self.assertTrue(Agendamento.objects.filter(usuario=self.professor, horario=self.manha_2).exists())

    def test_sem_fila_o_desfazer_continua_funcionando(self):
        self.client.post(reverse('deletar_agendamento', args=[self.reserva.pk]))
        self.client.post(reverse('desfazer_exclusao'))
        self.assertTrue(Agendamento.objects.filter(pk=self.reserva.pk).exists())

    def test_guardado_para_o_proprio_dono_nao_impede(self):
        # A coordenação exclui a reserva do professor; se o horário ficar guardado para o próprio dono, volta
        reserva = self.criar_agendamento(horario=self.manha_3)
        OfertaHorario.objects.create(usuario=self.professor, data=reserva.data, ambiente=reserva.ambiente,
                                     horario=self.tarde_1, expira_em=reserva.inicio)
        self.client.post(reverse('deletar_agendamento', args=[reserva.pk]))
        self.client.post(reverse('desfazer_exclusao'))
        self.assertTrue(Agendamento.objects.filter(pk=reserva.pk).exists())


class DesativarContaTests(BaseTestCase):
    """Regra 9.1: toda reserva excluída fica registrada, também as liberadas ao desativar a conta"""

    def test_reservas_liberadas_ficam_no_historico(self):
        futura = self.criar_agendamento()
        passada = self.criar_agendamento(data=self.hoje - timedelta(days=3))
        self.entrar(self.admin)
        self.client.post(reverse('desativar_usuario', args=[self.professor.pk]), {'liberar': '1'})
        self.assertFalse(Agendamento.objects.filter(pk=futura.pk).exists())
        self.assertTrue(Agendamento.objects.filter(pk=passada.pk).exists())
        registro = HistoricoReserva.objects.filter(numero_reserva=futura.pk, acao=HistoricoReserva.EXCLUIDA).first()
        self.assertIsNotNone(registro)
        self.assertEqual(registro.autor, self.admin)
        self.assertIn('Conta desativada', registro.detalhes)

    def test_desativar_tira_a_pessoa_da_fila_e_passa_o_horario_guardado(self):
        InteresseHorario.objects.create(usuario=self.professor, data=self.daqui_5, ambiente=self.lab, turno='MATUTINO')
        InteresseHorario.objects.create(usuario=self.outro_professor, data=self.daqui_5, ambiente=self.sala, turno='MATUTINO')
        oferta = OfertaHorario.objects.create(usuario=self.professor, data=self.daqui_5, ambiente=self.sala,
                                              horario=self.manha_2, expira_em=self.criar_agendamento().inicio)
        mail.outbox.clear()
        self.entrar(self.admin)
        self.client.post(reverse('desativar_usuario', args=[self.professor.pk]))
        self.assertFalse(InteresseHorario.objects.filter(usuario=self.professor).exists())
        oferta.refresh_from_db()
        self.assertNotEqual(oferta.situacao, OfertaHorario.ABERTA)
        # O horário guardado passou para o próximo da fila
        self.assertTrue(OfertaHorario.objects.filter(usuario=self.outro_professor, situacao=OfertaHorario.ABERTA).exists())


class DiaSemAulaNoPassadoTests(BaseTestCase):
    """Regra 5.3: marcar um dia sem aula cancela só as reservas que ainda não terminaram"""

    def test_dia_que_ja_passou_nao_apaga_o_que_aconteceu(self):
        ontem = self.hoje - timedelta(days=1)
        passada = self.criar_agendamento(data=ontem)
        futura = self.criar_agendamento()
        self.entrar(self.admin)
        mail.outbox.clear()
        self.client.post(reverse('lista_dias_sem_aula'),
                         {'inicio': ontem.isoformat(), 'fim': self.daqui_5.isoformat(), 'descricao': 'Recesso'})
        self.assertTrue(Agendamento.objects.filter(pk=passada.pk).exists())
        self.assertFalse(Agendamento.objects.filter(pk=futura.pk).exists())
        self.assertFalse(HistoricoReserva.objects.filter(numero_reserva=passada.pk, acao=HistoricoReserva.EXCLUIDA).exists())
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn(f'{ontem:%d/%m/%Y}', mail.outbox[0].body)
