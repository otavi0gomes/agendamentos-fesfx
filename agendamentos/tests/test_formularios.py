from datetime import timedelta

from django.test import override_settings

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


class ResumoDaJanelaTest(BaseTestCase):
    def test_janelas_tem_o_resumo_e_nao_o_selo_do_turno(self):
        from django.urls import reverse
        agendamento = self.criar_agendamento()
        self.entrar(self.professor)
        for url in (reverse('home'), reverse('editar_agendamento', args=[agendamento.pk])):
            resposta = self.client.get(url)
            if url == reverse('home'):  # a página de edição não é janela: o botão já fica à vista
                self.assertContains(resposta, 'data-resumo-reserva', count=1)
            # O selo "Matutino" repetia o título do grupo de horários
            self.assertNotContains(resposta, 'data-turno-escolhido')


class ReservaEmNomeDeOutroTest(BaseTestCase):
    def setUp(self):
        from django.core import mail
        mail.outbox = []

    def test_so_o_administrador_escolhe_o_professor(self):
        self.assertNotIn('para', AgendamentoForm(usuario=self.professor).fields)
        self.assertNotIn('para', AgendamentoForm(usuario=self.coordenador).fields)
        form = AgendamentoForm(usuario=self.admin)
        self.assertEqual(form.fields['para'].initial, self.admin.pk)
        opcoes = set(form.fields['para'].queryset)
        # Só quem pode agendar: professores e administradores ativos
        self.assertTrue({self.professor, self.outro_professor, self.admin} <= opcoes)
        self.assertNotIn(self.sem_permissao, opcoes)
        self.assertNotIn(self.coordenador, opcoes)
        # Na edição a lista começa no dono atual da reserva
        reserva = self.criar_agendamento()
        self.assertEqual(AgendamentoForm(instance=reserva, usuario=self.admin).fields['para'].initial, self.professor.pk)
        self.assertNotIn('para', AgendamentoForm(instance=reserva, usuario=self.professor).fields)

    def test_administrador_reserva_em_nome_do_professor(self):
        from django.core import mail
        from django.urls import reverse
        from ..models import Agendamento
        self.entrar(self.admin)
        resposta = self.client.post(reverse('home'), self.dados_formulario(para=self.professor.pk), follow=True)
        reserva = Agendamento.objects.get(aula='Robótica')
        self.assertEqual(reserva.usuario, self.professor)
        self.assertEqual(reserva.professor, 'Ana')
        self.assertContains(resposta, 'em nome de Ana')
        self.assertEqual(mail.outbox[-1].to, ['prof_a@example.com'])
        self.assertIn('feita para você', mail.outbox[-1].subject)
        self.assertIn('Admin', mail.outbox[-1].body)
        # E aparece na agenda do professor
        self.entrar(self.professor)
        self.assertIn(reserva, self.client.get(reverse('home')).context['agendamentos'])

    def test_sem_escolher_fica_com_o_proprio_administrador(self):
        from django.urls import reverse
        from ..models import Agendamento
        self.entrar(self.admin)
        self.client.post(reverse('home'), self.dados_formulario())
        self.assertEqual(Agendamento.objects.get(aula='Robótica').usuario, self.admin)

    def test_professor_nao_consegue_reservar_em_nome_de_outro(self):
        from django.urls import reverse
        from ..models import Agendamento
        self.entrar(self.professor)
        self.client.post(reverse('home'), self.dados_formulario(para=self.outro_professor.pk))
        self.assertEqual(Agendamento.objects.get(aula='Robótica').usuario, self.professor)

    def test_nao_aceita_quem_nao_pode_agendar(self):
        form = AgendamentoForm(data=self.dados_formulario(para=self.sem_permissao.pk), usuario=self.admin)
        self.assertFalse(form.is_valid())
        self.assertIn('para', form.errors)


class AmbientePadraoTest(BaseTestCase):
    def test_nova_reserva_comeca_no_laboratorio(self):
        self.assertEqual(AgendamentoForm(usuario=self.professor)['ambiente'].value(), self.lab.pk)

    def test_atalho_da_grade_mantem_o_ambiente_escolhido(self):
        form = AgendamentoForm(initial={'ambiente': self.sala}, usuario=self.professor)
        self.assertEqual(form['ambiente'].value(), self.sala.pk)

    def test_edicao_mantem_o_ambiente_da_reserva(self):
        reserva = self.criar_agendamento(ambiente=self.anfiteatro)
        self.assertEqual(AgendamentoForm(instance=reserva, usuario=self.professor)['ambiente'].value(), self.anfiteatro.pk)

    def test_laboratorio_inativo_cai_no_primeiro_da_lista(self):
        from django.test import override_settings
        with override_settings(AMBIENTE_PADRAO='NAO_EXISTE'):
            self.assertIsNone(AgendamentoForm(usuario=self.professor)['ambiente'].value())


@override_settings(DIAS_FECHADOS=[])  # roda qualquer dia, inclusive domingo
class HorarioEncerradoHojeTest(BaseTestCase):
    """Hoje ao meio-dia: a manhã já terminou, a tarde e a noite ainda não"""

    def setUp(self):
        from datetime import datetime, time
        from unittest import mock
        from django.utils import timezone
        meio_dia = timezone.make_aware(datetime.combine(self.hoje, time(12, 30)))
        relogio = mock.patch('agendamentos.forms.timezone.localtime', return_value=meio_dia)
        relogio.start()
        self.addCleanup(relogio.stop)

    def form(self, **campos):
        dados = self.dados_formulario(data=self.hoje.isoformat(), **campos)
        return AgendamentoForm(data=dados, usuario=self.professor)

    def test_horario_que_ja_terminou_hoje_e_recusado(self):
        form = self.form(horario=self.manha_2.pk)
        self.assertFalse(form.is_valid())
        self.assertIn('Já passou hoje: 07:50', form.errors['horario'][0])

    def test_horario_que_ainda_vai_acontecer_hoje_e_aceito(self):
        self.assertTrue(self.form(horario=self.tarde_1.pk).is_valid())

    def test_outro_dia_aceita_qualquer_horario(self):
        dados = self.dados_formulario(horario=self.manha_1.pk)
        self.assertTrue(AgendamentoForm(data=dados, usuario=self.professor).is_valid())

    def test_horario_adicional_encerrado_tambem_e_recusado(self):
        form = self.form(horario=self.tarde_1.pk, horarios_extras=[self.manha_3.pk])
        self.assertFalse(form.is_valid())
        self.assertIn('08:40', form.errors['horario'][0])

    def test_edicao_sem_mudar_o_horario_continua_valendo(self):
        reserva = self.criar_agendamento(data=self.hoje, horario=self.manha_1)
        dados = self.dados_formulario(data=self.hoje.isoformat(), horario=self.manha_1.pk, aula='Corrigida')
        self.assertTrue(AgendamentoForm(data=dados, instance=reserva, usuario=self.professor).is_valid())
        dados['horario'] = self.manha_2.pk
        self.assertFalse(AgendamentoForm(data=dados, instance=reserva, usuario=self.professor).is_valid())

    def test_formulario_leva_o_relogio_e_o_fim_de_cada_horario(self):
        form = AgendamentoForm(usuario=self.professor)
        self.assertEqual(form.relogio(), {'hoje': self.hoje.isoformat(), 'minutos': 12 * 60 + 30, 'bloquearAoIniciar': True,
                                         'minutosAntesDoFim': 20, 'diasFechados': []})
        primeiro = form.horarios_por_turno()[0]['horarios'][0]
        self.assertEqual(primeiro['fim'], 7 * 60 + 50)


class AntecedenciaTest(BaseTestCase):
    def test_professor_reserva_ate_o_limite(self):
        from django.conf import settings
        from ..dias import proximo_dia_aberto
        limite = self.hoje + timedelta(days=settings.RESERVA_MAX_DIAS)
        depois = proximo_dia_aberto(limite + timedelta(days=1))
        form = AgendamentoForm(data=self.dados_formulario(data=depois.isoformat()), usuario=self.professor)
        self.assertFalse(form.is_valid())
        self.assertIn(f'até {limite:%d/%m/%Y}', form.errors['data'][0])
        self.assertEqual(form.fields['data'].widget.attrs['max'], limite.isoformat())
        dentro = limite - timedelta(days=1 if limite.weekday() != 0 else 2)
        dentro = dentro if dentro.weekday() != 6 else dentro - timedelta(days=1)
        self.assertTrue(AgendamentoForm(data=self.dados_formulario(data=dentro.isoformat()), usuario=self.professor).is_valid())

    def test_administrador_nao_tem_limite(self):
        from ..dias import proximo_dia_aberto
        from ..models import Turma
        longe = proximo_dia_aberto(self.hoje + timedelta(days=300))
        turma = Turma.objects.create(nome='2B', ano=longe.year, segmento=self.ef2) if longe.year != self.hoje.year else self.turma_ef2
        form = AgendamentoForm(data=self.dados_formulario(data=longe.isoformat(), turma=turma.pk), usuario=self.admin)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertNotIn('max', form.fields['data'].widget.attrs)


@override_settings(DIAS_FECHADOS=[])
class BloqueioAoIniciarTest(BaseTestCase):
    """Hoje às 13:10: a aula das 13:00 já começou"""

    def setUp(self):
        from datetime import datetime, time
        from unittest import mock
        from django.utils import timezone
        agora = timezone.make_aware(datetime.combine(self.hoje, time(13, 10)))
        relogio = mock.patch('agendamentos.forms.timezone.localtime', return_value=agora)
        relogio.start()
        self.addCleanup(relogio.stop)

    def form(self):
        dados = self.dados_formulario(data=self.hoje.isoformat(), horario=self.tarde_1.pk)
        return AgendamentoForm(data=dados, usuario=self.professor)

    def test_horario_que_ja_comecou_e_recusado(self):
        form = self.form()
        self.assertFalse(form.is_valid())
        self.assertIn('não começou', form.errors['horario'][0])

    @override_settings(HORARIO_BLOQUEIA_AO_INICIAR=False)
    def test_com_a_opcao_desligada_aceita_ate_terminar(self):
        self.assertTrue(self.form().is_valid())

    def test_lista_leva_o_inicio_de_cada_horario(self):
        primeiro = AgendamentoForm(usuario=self.professor).horarios_por_turno()[0]['horarios'][0]
        self.assertEqual((primeiro['inicio'], primeiro['fim']), (7 * 60, 7 * 60 + 50))


class TrocarProfessorNaEdicaoTest(BaseTestCase):
    def test_administrador_passa_a_reserva_para_outro_professor(self):
        from django.core import mail
        from django.urls import reverse
        reserva = self.criar_agendamento()
        self.entrar(self.admin)
        dados = self.dados_formulario(horario=reserva.horario.pk, turma=reserva.turma.pk, para=self.outro_professor.pk)
        self.client.post(reverse('editar_agendamento', args=[reserva.pk]), dados)
        reserva.refresh_from_db()
        self.assertEqual(reserva.usuario, self.outro_professor)
        self.assertEqual(reserva.professor, 'Bruno')
        assuntos = {m.to[0]: m.subject for m in mail.outbox}
        self.assertIn('passou para outro professor', assuntos['prof_a@example.com'])
        self.assertIn('feita para você', assuntos['prof_b@example.com'])

    def test_professor_nao_troca_o_dono(self):
        from django.urls import reverse
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        dados = self.dados_formulario(horario=reserva.horario.pk, turma=reserva.turma.pk, para=self.outro_professor.pk)
        self.client.post(reverse('editar_agendamento', args=[reserva.pk]), dados)
        reserva.refresh_from_db()
        self.assertEqual(reserva.usuario, self.professor)
