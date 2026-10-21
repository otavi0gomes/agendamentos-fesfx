"""Ambiente bloqueado num dia (manutenção) pela tela "Dias sem aula" """
from django.urls import reverse

from ..dias import esta_fechado, motivo_ambiente_bloqueado
from ..models import Agendamento, DiaSemAula
from ..services.recorrencia import em_conflito
from .base import BaseTestCase


class BloqueioDeAmbienteTests(BaseTestCase):
    def setUp(self):
        self.bloqueio = DiaSemAula.objects.create(data=self.daqui_5, ambiente=self.lab, descricao='Troca de computadores')

    def test_bloqueio_nao_fecha_a_escola(self):
        self.assertFalse(esta_fechado(self.daqui_5))
        self.assertIn('Troca de computadores', motivo_ambiente_bloqueado(self.daqui_5, self.lab))
        self.assertIsNone(motivo_ambiente_bloqueado(self.daqui_5, self.sala))

    def test_nao_deixa_reservar_o_ambiente_bloqueado(self):
        self.client.force_login(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario(data=self.daqui_5, ambiente=self.lab.pk))
        self.assertFalse(Agendamento.objects.exists())
        self.assertContains(resposta, 'indisponível')

    def test_outro_ambiente_no_mesmo_dia_continua_livre(self):
        self.client.force_login(self.professor)
        self.client.post(reverse('home'), self.dados_formulario(data=self.daqui_5, ambiente=self.sala.pk))
        self.assertTrue(Agendamento.objects.filter(ambiente=self.sala).exists())

    def test_serie_trata_o_dia_bloqueado_como_conflito(self):
        conflitos = em_conflito([self.amanha, self.daqui_5], self.lab, [self.manha_1])
        self.assertEqual(conflitos, [(self.daqui_5, self.manha_1)])

    def test_janela_de_reserva_mostra_tudo_ocupado(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('api_horarios_ocupados'), {'data': self.daqui_5.isoformat(), 'ambiente': self.lab.pk})
        dados = resposta.json()
        self.assertIn(self.manha_1.pk, dados['ocupados'])
        self.assertIn('Troca de computadores', dados['bloqueado'])

    def test_agenda_mostra_indisponivel_com_o_motivo(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, 'Indisponível')
        self.assertContains(resposta, 'Troca de computadores')

    def test_tela_dias_sem_aula_cria_bloqueio_de_um_ambiente(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('lista_dias_sem_aula'),
                         {'inicio': self.amanha.isoformat(), 'descricao': 'Dedetização', 'ambiente': self.sala.pk})
        dia = DiaSemAula.objects.get(data=self.amanha)
        self.assertEqual(dia.ambiente, self.sala)
        self.assertFalse(esta_fechado(self.amanha))
        resposta = self.client.get(reverse('lista_dias_sem_aula'))
        self.assertContains(resposta, 'Desbloquear')

    def test_feriado_e_bloqueio_no_mesmo_dia_convivem(self):
        DiaSemAula.objects.create(data=self.daqui_5, descricao='Feriado')
        self.assertTrue(esta_fechado(self.daqui_5))
