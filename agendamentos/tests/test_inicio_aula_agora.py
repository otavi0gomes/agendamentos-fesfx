"""Início: destaque "Sua aula agora" só durante uma aula da própria pessoa"""
from datetime import datetime, time
from unittest import mock

from django.urls import reverse
from django.utils import timezone

from ..models import Agendamento
from .base import BaseTestCase


class AulaAgoraNoInicioTests(BaseTestCase):
    def inicio(self, hora, usuario=None):
        self.entrar(usuario or self.professor)
        momento = timezone.make_aware(datetime.combine(self.hoje, hora))
        with mock.patch('django.utils.timezone.now', return_value=momento):
            return self.client.get(reverse('home'))

    def test_durante_a_aula_aparece_o_destaque(self):
        reserva = self.criar_agendamento(data=self.hoje, horario=self.manha_1, aula='Robótica')
        resposta = self.inicio(time(7, 20))
        self.assertContains(resposta, 'class="cartao aula-agora"')
        self.assertContains(resposta, 'Sua aula agora · 07:00–07:50')
        self.assertContains(resposta, 'Termina em 30 min')
        self.assertContains(resposta, reverse('marcar_uso', args=[reserva.pk]))

    def test_com_uso_confirmado_mostra_a_etiqueta(self):
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, uso=Agendamento.USOU)
        resposta = self.inicio(time(7, 20))
        self.assertContains(resposta, 'Uso confirmado')
        self.assertNotContains(resposta, 'Estou aqui (Usei)')

    def test_fora_da_aula_o_inicio_fica_normal(self):
        self.criar_agendamento(data=self.hoje, horario=self.manha_1)
        self.assertNotContains(self.inicio(time(6, 50)), 'class="cartao aula-agora"')  # antes de começar
        self.assertNotContains(self.inicio(time(7, 50)), 'class="cartao aula-agora"')  # acabou às 07:50

    def test_aula_de_outra_pessoa_nao_aparece(self):
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, usuario=self.outro_professor)
        self.assertNotContains(self.inicio(time(7, 20)), 'class="cartao aula-agora"')
        self.assertNotContains(self.inicio(time(7, 20), self.admin), 'class="cartao aula-agora"')
