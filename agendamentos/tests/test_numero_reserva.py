"""Número interno de cada reserva (#245) e o histórico dela, mesmo depois de excluída"""
from django.urls import reverse

from ..models import Agendamento, HistoricoReserva
from .base import BaseTestCase


class NumeroReservaTests(BaseTestCase):
    def setUp(self):
        self.reserva = self.criar_agendamento(aula='Robótica')

    def test_numero_aparece_no_card_so_para_a_coordenacao(self):
        url = reverse('historico_da_reserva', args=[self.reserva.pk])
        # Para o professor, o número interno no card é ruído
        self.client.force_login(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), f'>#{self.reserva.pk}</a>')
        # A coordenação usa o número (e o histórico da reserva) para atender os professores
        self.client.force_login(self.coordenador)
        resposta = self.client.get(reverse('reservas'), {'todos': '1'})
        self.assertContains(resposta, f'href="{url}" data-historico-reserva')
        self.assertContains(resposta, f'>#{self.reserva.pk}</a>')
        self.assertEqual(self.reserva.numero, self.reserva.pk)

    def test_janela_com_resumo_e_historico(self):
        self.client.force_login(self.professor)
        self.client.post(reverse('editar_agendamento', args=[self.reserva.pk]),
                         self.dados_formulario(aula='Robótica 2', horario=self.reserva.horario_id))
        resposta = self.client.get(reverse('historico_da_reserva', args=[self.reserva.pk]), {'parcial': '1'})
        self.assertEqual(resposta['X-Janela-Historico'], '1')
        self.assertContains(resposta, f'Reserva #{self.reserva.pk}')
        self.assertContains(resposta, 'Robótica 2')
        self.assertContains(resposta, 'Alterada')

    def test_continua_depois_de_excluida_e_volta_com_o_mesmo_numero(self):
        numero = self.reserva.pk
        self.client.force_login(self.coordenador)
        self.client.post(reverse('deletar_agendamento', args=[numero]))
        self.assertFalse(Agendamento.objects.filter(pk=numero).exists())
        self.assertTrue(HistoricoReserva.objects.filter(numero_reserva=numero, acao=HistoricoReserva.EXCLUIDA).exists())
        resposta = self.client.get(reverse('historico_da_reserva', args=[numero]))
        self.assertContains(resposta, 'Esta reserva foi excluída')
        # Desfazer: a reserva volta com o mesmo número, e o histórico continua junto
        self.client.post(reverse('desfazer_exclusao'))
        self.assertTrue(Agendamento.objects.filter(pk=numero).exists())
        acoes = list(HistoricoReserva.objects.filter(numero_reserva=numero).values_list('acao', flat=True))
        self.assertIn(HistoricoReserva.RESTAURADA, acoes)
        self.assertIn(HistoricoReserva.EXCLUIDA, acoes)

    def test_outro_professor_nao_ve(self):
        self.client.force_login(self.outro_professor)
        self.assertEqual(self.client.get(reverse('historico_da_reserva', args=[self.reserva.pk])).status_code, 403)

    def test_numero_que_nunca_existiu(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('historico_da_reserva', args=[999999])).status_code, 404)

    def test_numero_nas_alteracoes_de_reservas(self):
        self.client.force_login(self.coordenador)
        self.client.post(reverse('deletar_agendamento', args=[self.reserva.pk]))
        resposta = self.client.get(reverse('historico_alteracoes'))
        self.assertContains(resposta, f'>#{self.reserva.pk}</a>')
