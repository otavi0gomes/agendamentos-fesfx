from datetime import timedelta

from ..forms import AgendamentoForm, FiltroPeriodoForm, PerfilForm
from .base import BaseTestCase


class AgendamentoFormTest(BaseTestCase):
    def test_formulario_valido(self):
        form = AgendamentoForm(data=self.dados_formulario(), usuario=self.professor)
        self.assertTrue(form.is_valid(), form.errors)

    def test_horario_obrigatorio(self):
        dados = self.dados_formulario()
        del dados['horario']
        form = AgendamentoForm(data=dados, usuario=self.professor)
        self.assertFalse(form.is_valid())
        self.assertIn('horario', form.errors)

    def test_turno_vem_do_horario(self):
        # Não há campo de turno: o horário escolhido já diz se é matutino, vespertino ou noturno
        form = AgendamentoForm(data=self.dados_formulario(horario=self.noite_1.pk), usuario=self.professor)
        self.assertNotIn('turno', form.fields)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save(commit=False).turno, 'NOTURNO')

    def test_lista_de_horarios_sem_grupos_de_turno(self):
        form = AgendamentoForm(usuario=self.professor)
        # O turno de cada horário continua disponível para a etiqueta ao lado do rótulo
        grupos = form.horarios_por_turno()
        self.assertEqual([g['turno'] for g in grupos], ['Matutino', 'Vespertino', 'Noturno'])
        self.assertEqual([len(g['horarios']) for g in grupos], [6, 6, 3])
        html = str(form['horario'])
        self.assertNotIn('<optgroup', html)
        self.assertEqual(html.count('<option'), 15)

    def test_data_no_passado(self):
        ontem = (self.hoje - timedelta(days=1)).isoformat()
        form = AgendamentoForm(data=self.dados_formulario(data=ontem), usuario=self.professor)
        self.assertFalse(form.is_valid())
        self.assertIn('data', form.errors)

    def test_data_invalida_nao_quebra(self):
        form = AgendamentoForm(data=self.dados_formulario(data='invalida'), usuario=self.professor)
        self.assertFalse(form.is_valid())
        self.assertIn('data', form.errors)

    def test_conflito_tem_mensagem_clara(self):
        self.criar_agendamento(horario=self.manha_2, usuario=self.outro_professor)
        form = AgendamentoForm(data=self.dados_formulario(), usuario=self.professor)
        self.assertFalse(form.is_valid())
        self.assertIn('já está reservado', form.non_field_errors()[0])

    def test_conflito_na_edicao_gera_uma_unica_mensagem(self):
        self.criar_agendamento(horario=self.manha_2, usuario=self.outro_professor)
        meu = self.criar_agendamento(horario=self.manha_1)
        form = AgendamentoForm(data=self.dados_formulario(), instance=meu, usuario=self.professor)
        self.assertFalse(form.is_valid())
        self.assertEqual(len(form.non_field_errors()), 1)
        self.assertIn('já está reservado', form.non_field_errors()[0])

    def test_editar_sem_mudar_nao_acusa_conflito_consigo_mesmo(self):
        agendamento = self.criar_agendamento(horario=self.manha_2)
        form = AgendamentoForm(data=self.dados_formulario(), instance=agendamento, usuario=self.professor)
        self.assertTrue(form.is_valid(), form.errors)

    def test_recorrencia_so_aparece_para_admin(self):
        self.assertNotIn('recorrencia', AgendamentoForm(usuario=self.professor).fields)
        self.assertIn('recorrencia', AgendamentoForm(usuario=self.admin).fields)

    def test_quantidade_fora_do_limite(self):
        dados = self.dados_formulario(recorrencia='DIARIA', quantidade='400')
        form = AgendamentoForm(data=dados, usuario=self.admin)
        self.assertFalse(form.is_valid())
        self.assertIn('quantidade', form.errors)

    def test_ambiente_inativo_nao_aparece(self):
        self.sala.ativo = False
        self.sala.save()
        self.assertNotIn(self.sala, AgendamentoForm(usuario=self.professor).fields['ambiente'].queryset)


class PerfilFormTest(BaseTestCase):
    def test_email_repetido(self):
        form = PerfilForm(
            data={'first_name': 'Ana', 'last_name': '', 'email': 'PROF_B@example.com'}, instance=self.professor,
        )
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_email_invalido(self):
        form = PerfilForm(data={'first_name': 'Ana', 'email': 'nao-e-email'}, instance=self.professor)
        self.assertFalse(form.is_valid())


class FiltroPeriodoFormTest(BaseTestCase):
    def test_inicio_depois_do_fim(self):
        form = FiltroPeriodoForm(data={'data_inicio': '2026-05-10', 'data_fim': '2026-05-01'})
        self.assertFalse(form.is_valid())


class IndicadorDeTurnoTest(BaseTestCase):
    def test_formularios_tem_o_indicador_de_turno(self):
        from django.urls import reverse
        agendamento = self.criar_agendamento()
        self.entrar(self.professor)
        for url in (reverse('home'), reverse('editar_agendamento', args=[agendamento.pk])):
            self.assertContains(self.client.get(url), 'data-turno-escolhido', count=1)
