"""Atalhos que poupam passos: lembrar a última escolha, repetir reserva, sugestões, desfazer"""

import uuid
from datetime import timedelta

from django.urls import reverse

from ..forms import AgendamentoForm
from ..models import Agendamento, Turma
from .base import BaseTestCase


class LembrarUltimaEscolhaTest(BaseTestCase):
    def test_nova_reserva_comeca_no_ambiente_e_na_turma_da_ultima(self):
        turma = self.turma('ZZ-ULTIMA')
        self.criar_agendamento(ambiente=self.sala, turma=turma)
        form = AgendamentoForm(usuario=self.professor)
        self.assertEqual(form['ambiente'].value(), self.sala.pk)
        self.assertEqual(form['turma'].value(), turma.pk)

    def test_sem_historico_usa_o_padrao(self):
        form = AgendamentoForm(usuario=self.outro_professor)
        self.assertEqual(form['ambiente'].value(), self.lab.pk)
        self.assertIsNone(form['turma'].value())

    def test_turma_desativada_nao_e_lembrada(self):
        turma = self.turma('ZZ-VELHA')
        self.criar_agendamento(turma=turma)
        Turma.objects.filter(pk=turma.pk).update(ativo=False)
        self.assertIsNone(AgendamentoForm(usuario=self.professor)['turma'].value())

    def test_atalho_da_grade_continua_mandando_no_ambiente(self):
        self.criar_agendamento(ambiente=self.sala)
        form = AgendamentoForm(initial={'ambiente': self.anfiteatro.pk}, usuario=self.professor)
        self.assertEqual(form['ambiente'].value(), self.anfiteatro.pk)


class RepetirReservaTest(BaseTestCase):
    def test_repetir_abre_a_mesma_reserva_na_proxima_semana(self):
        antiga = self.criar_agendamento(data=self.hoje - timedelta(days=3), ambiente=self.sala,
                                        horario=self.tarde_1, aula='Robótica de quinta')
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'), {'repetir': antiga.pk})
        form = resposta.context['form']
        self.assertTrue(resposta.context['abrir_modal'])
        self.assertEqual(form['data'].value(), antiga.data + timedelta(days=7))
        self.assertEqual(form['ambiente'].value(), self.sala.pk)
        self.assertEqual(form['horario'].value(), self.tarde_1.pk)
        self.assertEqual(form['aula'].value(), 'Robótica de quinta')
        self.assertContains(resposta, 'Reserva repetida para a próxima semana')

    def test_repetir_leva_os_outros_horarios_do_mesmo_dia(self):
        serie = uuid.uuid4()
        primeira = self.criar_agendamento(horario=self.manha_1, serie=serie)
        self.criar_agendamento(horario=self.manha_2, serie=serie)
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'), {'repetir': primeira.pk})
        self.assertEqual(resposta.context['form'].extras_enviados(), [self.manha_2.pk])

    def test_nao_repete_reserva_de_outra_pessoa(self):
        alheia = self.criar_agendamento(usuario=self.outro_professor)
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'), {'repetir': alheia.pk})
        self.assertFalse(resposta.context['abrir_modal'])

    def test_botoes_de_repetir_na_agenda(self):
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, f'?repetir={reserva.pk}', count=2)  # "Repetir última" e o do cartão
        self.assertContains(resposta, '↻ Repetir última')
