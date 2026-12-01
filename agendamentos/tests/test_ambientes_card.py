"""Configurações → Ambientes: botão "+ Novo ambiente" e o formulário num card (janela)"""
from django.urls import reverse

from ..models import Ambiente
from .base import BaseTestCase


class AmbientesCardTests(BaseTestCase):
    def setUp(self):
        self.entrar(self.admin)

    def test_lista_com_botao_e_card_fechado(self):
        resposta = self.client.get(reverse('lista_ambientes'))
        self.assertContains(resposta, 'data-abrir-modal="modal-ambiente"')
        self.assertContains(resposta, '+ Novo ambiente')
        self.assertContains(resposta, 'class="modal" id="modal-ambiente"')  # fechado até clicar

    def test_editar_e_novo_pelo_endereco_abrem_o_card(self):
        resposta = self.client.get(reverse('editar_ambiente', args=[self.lab.pk]))
        self.assertContains(resposta, 'class="modal aberto" id="modal-ambiente"')
        self.assertContains(resposta, f'Editar {self.lab.nome}')
        self.assertContains(resposta, reverse('lista_ambientes') + '?novo=1')
        self.assertContains(self.client.get(reverse('lista_ambientes') + '?novo=1'), 'class="modal aberto" id="modal-ambiente"')

    def test_erro_ao_criar_reabre_o_card(self):
        resposta = self.client.post(reverse('lista_ambientes'), {'nome': ''})
        self.assertContains(resposta, 'class="modal aberto" id="modal-ambiente"')

    def test_criar_pelo_card(self):
        self.client.post(reverse('lista_ambientes'), {'nome': 'Sala Maker', 'capacidade': 20})
        self.assertTrue(Ambiente.objects.filter(nome='Sala Maker').exists())
