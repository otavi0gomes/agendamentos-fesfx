"""Correções da rodada de QA de 26/11/2026"""
from django.urls import reverse

from .base import BaseTestCase


class LimparNaBuscaAutomaticaTest(BaseTestCase):
    """O "Limpar" fica numa parte trocada pela busca automática (base.js): aparece ao buscar e some ao apagar"""

    def test_telas_com_busca_automatica_trocam_o_limpar(self):
        self.criar_agendamento()
        self.entrar(self.admin)
        for nome in ('reservas', 'historico', 'historico_alteracoes', 'registro_seguranca', 'lista_turmas', 'lista_usuarios'):
            with self.subTest(tela=nome):
                html = self.client.get(reverse(nome)).content.decode()
                self.assertIn('data-filtro-automatico', html)
                self.assertIn('<span class="limpar-filtros" data-parte-filtro="limpar">', html)

    def test_limpar_so_com_filtro(self):
        self.criar_agendamento()
        self.entrar(self.professor)
        parte = '<span class="limpar-filtros" data-parte-filtro="limpar"></span>'
        self.assertContains(self.client.get(reverse('reservas')), parte, html=False)
        com_busca = self.client.get(reverse('reservas'), {'busca': 'Python'}).content.decode()
        self.assertNotIn(parte, com_busca)
        self.assertIn('>Limpar</a></span>', com_busca)


class LogoComNomeTest(BaseTestCase):
    def test_logo_tem_nome_para_o_leitor_de_tela(self):
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        self.assertIn('alt="FESFX"', html)
        self.assertNotIn('logo fsfx.png" alt=""', html)
