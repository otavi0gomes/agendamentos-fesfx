"""Agenda do dia: a linha "agora" aparece durante toda a aula, aceite ela reserva ou não"""
from datetime import datetime, time
from unittest import mock

from django.urls import reverse
from django.utils import timezone

from ..models import Configuracao
from .base import BaseTestCase


class LinhaAgoraTests(BaseTestCase):
    def dia(self, hora, bloquear):
        Configuracao.objects.update_or_create(pk=1, defaults={'horario_bloqueia_ao_iniciar': bloquear})
        self.entrar(self.professor)
        momento = timezone.make_aware(datetime.combine(self.hoje, hora))
        with mock.patch('django.utils.timezone.now', return_value=momento):
            return self.client.get(reverse('disponibilidade'), {'visao': 'grade'})

    def linha_agora(self, resposta):
        return [linha for linha in resposta.context['linhas'] if linha['agora']]

    def test_com_bloquear_ao_iniciar_a_aula_de_agora_tem_a_linha(self):
        resposta = self.dia(time(7, 20), bloquear=True)  # 07:00 às 07:50, já não aceita reserva
        agora = self.linha_agora(resposta)
        self.assertEqual([linha['horario'] for linha in agora], [self.manha_1])
        self.assertTrue(agora[0]['encerrado'])
        self.assertContains(resposta, 'class="linha-andamento"')

    def test_nos_ultimos_15_minutos_a_linha_continua(self):
        resposta = self.dia(time(7, 45), bloquear=False)  # faltam 5 minutos: já não aceita reserva
        self.assertEqual([linha['horario'] for linha in self.linha_agora(resposta)], [self.manha_1])
        self.assertContains(resposta, 'class="linha-andamento"')

    def test_a_aula_de_agora_nao_conta_como_passada(self):
        resposta = self.dia(time(8, 0), bloquear=True)  # 07:50 às 08:40 acontecendo; só 07:00 passou
        self.assertEqual(resposta.context['recolher_passados'], 0)  # um só passado não recolhe

    def test_entre_aulas_nao_ha_linha_agora(self):
        resposta = self.dia(time(9, 40), bloquear=True)  # intervalo 09:30 às 09:50
        self.assertEqual(self.linha_agora(resposta), [])
