"""Aparência num botão de acessibilidade no canto inferior direito, fora do menu do usuário"""
from django.urls import reverse

from .base import BaseTestCase


class BotaoAcessibilidadeTests(BaseTestCase):
    def test_botao_no_canto_e_aparencia_fora_do_menu(self):
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        self.assertIn('data-abrir-acessibilidade', html)
        self.assertIn('id="interruptor-tema-flutuante"', html)
        self.assertNotIn('interruptor-tema-menu', html)  # saiu do menu do usuário
        menu = html.split('data-menu-usuario', 1)[1].split('</header>', 1)[0]
        self.assertNotIn('class="acessibilidade"', menu)

    def test_meu_perfil_sem_o_cartao_leitura(self):
        # A Aparência fica só no botão de acessibilidade, que também aparece em Meu perfil
        self.entrar(self.professor)
        resposta = self.client.get(reverse('perfil'))
        self.assertNotContains(resposta, 'id="titulo-acessibilidade"')
        self.assertNotContains(resposta, 'interruptor-tema-perfil')
        self.assertContains(resposta, 'id="interruptor-tema-flutuante"')
