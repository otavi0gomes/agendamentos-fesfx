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


class SugestoesNoErroTest(BaseTestCase):
    def test_ambiente_ocupado_sugere_outros_ambientes_e_horarios(self):
        self.criar_agendamento(horario=self.manha_2, usuario=self.outro_professor)
        self.criar_agendamento(horario=self.manha_2, ambiente=self.sala, usuario=self.outro_professor)
        form = AgendamentoForm(data=self.dados_formulario(horario=self.manha_2.pk), usuario=self.professor)
        self.assertFalse(form.is_valid())
        self.assertEqual([nome for _, nome in form.sugestoes['ambientes']], ['Anfiteatro'])
        horarios = [rotulo for _, rotulo in form.sugestoes['horarios']]
        self.assertNotIn('07:50', horarios)
        self.assertEqual(horarios[0], '07:00')

    def test_tela_mostra_os_botoes_de_sugestao(self):
        self.criar_agendamento(horario=self.manha_2, usuario=self.outro_professor)
        self.entrar(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario(horario=self.manha_2.pk))
        self.assertContains(resposta, 'Livre nesse horário:')
        self.assertContains(resposta, f'data-usar-campo="ambiente" data-valor="{self.sala.pk}"')
        self.assertContains(resposta, 'data-usar-campo="horario"')

    def test_horario_que_ja_passou_sugere_os_proximos(self):
        from datetime import datetime, time
        from unittest import mock
        from django.test import override_settings
        from django.utils import timezone
        meio_dia = timezone.make_aware(datetime.combine(self.hoje, time(12, 30)))
        with override_settings(DIAS_FECHADOS=[]), mock.patch('agendamentos.forms.timezone.localtime', return_value=meio_dia):
            form = AgendamentoForm(data=self.dados_formulario(data=self.hoje.isoformat(), horario=self.manha_1.pk),
                                   usuario=self.professor)
            self.assertFalse(form.is_valid())
        self.assertEqual([r for _, r in form.sugestoes['horarios']], ['13:00', '13:50', '14:40'])
        self.assertEqual(form.sugestoes['ambientes'], [])
