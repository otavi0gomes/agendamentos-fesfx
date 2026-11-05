"""Ajustes achados na simulação da professora em produção: "Sáb" com acento,
rótulos que acionam os interruptores da Aparência"""
from datetime import date

from django.template import Context, Template
from django.urls import reverse

from ..templatetags.datas import dia_curto
from .base import BaseTestCase


class AjustesDaSimulacaoTests(BaseTestCase):
    def test_dia_curto_com_acento(self):
        self.assertEqual(dia_curto(date(2026, 10, 31)), 'Sáb')
        self.assertEqual(dia_curto(date(2026, 11, 2)), 'Seg')
        self.assertEqual(dia_curto(None), '')
        html = Template('{% load datas %}{{ d|dia_curto }}').render(Context({'d': date(2026, 11, 1)}))
        self.assertEqual(html, 'Dom')

    def test_rotulo_aciona_o_interruptor(self):
        self.client.force_login(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        for nome in ('tema', 'contraste', 'compacto'):
            self.assertIn(f'<label id="rotulo-{nome}-menu" for="interruptor-{nome}-menu">', html)
            self.assertIn(f'id="interruptor-{nome}-menu"', html)

    def test_filtros_do_relatorio_com_largura_minima(self):
        self.client.force_login(self.professor)
        self.assertContains(self.client.get(reverse('relatorios')), 'class="filtros filtros-5 filtros-relatorio"')
