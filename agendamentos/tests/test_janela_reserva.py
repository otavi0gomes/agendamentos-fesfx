"""Janela de nova reserva (docs/REGRAS.md, "Janela de nova reserva"): turmas mais usadas,
atalhos de data, ajuda dos horários, professor no topo e repetição recolhida"""
import json
import re

from django.urls import reverse

from ..forms import AgendamentoForm
from .base import BaseTestCase


class TurmasMaisUsadasTest(BaseTestCase):
    def test_ordem_pelas_mais_usadas_do_dono(self):
        t7a, t7b = self.turma('7A', self.ef2), self.turma('7B', self.ef2)
        for horario in (self.manha_1, self.manha_2, self.manha_3):
            self.criar_agendamento(turma=t7b, horario=horario)
        self.criar_agendamento(turma=t7a, horario=self.tarde_1)
        # As do outro professor não contam
        for horario in (self.manha_1, self.manha_2):
            self.criar_agendamento(usuario=self.outro_professor, turma=self.turma('9C', self.ef2), horario=horario,
                                   ambiente=self.sala)
        form = AgendamentoForm(usuario=self.professor)
        self.assertEqual(form.turmas_recentes(), [t7b.pk, t7a.pk])
        self.assertEqual(form.turmas_recentes(quantas=1), [t7b.pk])

    def test_quem_nunca_reservou_nao_tem_lista(self):
        self.assertEqual(AgendamentoForm(usuario=self.outro_professor).turmas_recentes(), [])

    def test_pagina_leva_a_lista(self):
        t7b = self.turma('7B', self.ef2)
        self.criar_agendamento(turma=t7b)
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        achado = re.search(r'<script id="turmas-recentes" type="application/json"[^>]*>(.*?)</script>', html, re.S)
        self.assertIsNotNone(achado)
        self.assertEqual(json.loads(achado.group(1)), [t7b.pk])


class FormularioDaJanelaTest(BaseTestCase):
    def test_professor_ve_atalhos_filtro_ajuda_e_resumo(self):
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        for marca in ('data-atalhos-data', 'data-atalho-data="hoje"', 'data-atalho-data="amanha"',
                      'data-atalho-data="semana"', 'data-dia-semana', 'data-combo-turma', 'ajuda-horarios',
                      'data-resumo-reserva'):
            self.assertIn(marca, html, marca)
        # Professor não cria séries: nem o bloco recolhido aparece
        self.assertNotIn('mais-opcoes', html)

    def test_administrador_tem_a_repeticao_recolhida(self):
        self.entrar(self.admin)
        self.assertRegex(self.client.get(reverse('home')).content.decode(), r'<details class="mais-opcoes[^"]*">')

    def test_repeticao_aberta_quando_ha_erro(self):
        self.entrar(self.admin)
        resposta = self.client.post(reverse('home'), self.dados_formulario(recorrencia='SEMANAL', quantidade='0'))
        self.assertRegex(resposta.content.decode(), r'<details class="mais-opcoes[^"]*" open>')

    def test_administrador_escolhe_o_professor_primeiro(self):
        self.entrar(self.admin)
        html = self.client.get(reverse('home')).content.decode()
        janela = html[html.index('data-form-agendamento'):]
        self.assertLess(janela.index('name="para"'), janela.index('name="data"'))


class DicaDoHorarioTest(BaseTestCase):
    def test_ajuda_dos_horarios_fica_num_icone(self):
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        self.assertIn('aria-describedby="dica-horarios"', html)
        self.assertRegex(html, r'role="tooltip" id="dica-horarios">Toque em mais de um horário')


class MotivoDoHorarioTest(BaseTestCase):
    """Por que o horário não está livre: quem reservou segue a regra de quem vê o quê"""

    def motivos(self, usuario):
        self.entrar(usuario)
        resposta = self.client.get(reverse('api_horarios_ocupados'),
                                   {'data': self.daqui_5.isoformat(), 'ambiente': self.lab.pk})
        return resposta.json()['motivos']

    def test_quem_ve_o_nome_de_quem_reservou(self):
        self.criar_agendamento(horario=self.manha_1, professor='Ana')
        chave = str(self.manha_1.pk)
        self.assertEqual(self.motivos(self.professor)[chave], 'sua reserva')
        self.assertEqual(self.motivos(self.outro_professor)[chave], 'reservado')
        self.assertEqual(self.motivos(self.admin)[chave], 'reservado por Ana')

    def test_horario_guardado_para_a_lista_de_espera(self):
        from datetime import timedelta

        from django.utils import timezone

        from ..models import OfertaHorario
        OfertaHorario.objects.create(usuario=self.outro_professor, data=self.daqui_5, ambiente=self.lab,
                                     horario=self.manha_3, expira_em=timezone.now() + timedelta(hours=2))
        self.assertEqual(self.motivos(self.professor)[str(self.manha_3.pk)], 'guardado para a lista de espera')
