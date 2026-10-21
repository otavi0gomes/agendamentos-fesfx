"""Ocupação dos ambientes na página Relatórios"""
from django.urls import reverse

from ..models import DiaSemAula, Horario
from ..views.relatorios import ocupacao
from .base import BaseTestCase


class OcupacaoTests(BaseTestCase):
    def setUp(self):
        self.dia = self.daqui_5
        self.manha = Horario.objects.filter(ativo=True, turno=Horario.MATUTINO).count()

    def celula(self, resultado, ambiente, turno=Horario.MATUTINO):
        linha = next(l for l in resultado['linhas'] if l['ambiente'] == ambiente)
        indice = [codigo for codigo, _ in resultado['turnos']].index(turno)
        return linha['celulas'][indice]

    def test_porcentagem_de_um_dia(self):
        self.criar_agendamento(data=self.dia, horario=self.manha_1)
        self.criar_agendamento(data=self.dia, horario=self.manha_2)
        resultado = ocupacao(self.dia, self.dia)
        manha = self.celula(resultado, self.lab)
        self.assertEqual(manha['reservas'], 2)
        self.assertEqual(manha['capacidade'], self.manha)
        self.assertEqual(manha['porcentagem'], round(200 / self.manha))
        self.assertEqual(self.celula(resultado, self.sala)['porcentagem'], 0)

    def test_dia_fechado_nao_conta(self):
        DiaSemAula.objects.create(data=self.dia, descricao='Feriado')
        resultado = ocupacao(self.dia, self.dia)
        self.assertEqual(resultado['dias'], 0)
        self.assertEqual(self.celula(resultado, self.lab)['capacidade'], 0)

    def test_dia_de_manutencao_tira_so_aquele_ambiente(self):
        DiaSemAula.objects.create(data=self.dia, ambiente=self.lab, descricao='Manutenção')
        resultado = ocupacao(self.dia, self.dia)
        self.assertEqual(self.celula(resultado, self.lab)['capacidade'], 0)
        self.assertEqual(self.celula(resultado, self.sala)['capacidade'], self.manha)

    def test_so_aparece_para_quem_ve_todos(self):
        self.criar_agendamento()
        self.client.force_login(self.professor)
        self.assertNotContains(self.client.get(reverse('relatorios')), 'Ocupação dos ambientes')
        self.client.force_login(self.admin)
        resposta = self.client.get(reverse('relatorios'), {'data_inicio': self.dia.isoformat(), 'data_fim': self.dia.isoformat()})
        self.assertContains(resposta, 'Ocupação dos ambientes')
