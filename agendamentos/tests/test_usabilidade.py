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
        dia = self.hoje - timedelta(days=3)
        while dia.weekday() == 6:  # a reserva antiga não pode ter sido num domingo (fechado)
            dia -= timedelta(days=1)
        antiga = self.criar_agendamento(data=dia, ambiente=self.sala,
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
        self.assertContains(resposta, '↻ Repetir a última reserva')  # no menu "Mais"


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


class DesfazerExclusaoTest(BaseTestCase):
    def excluir(self, reserva, **extra):
        return self.client.post(reverse('deletar_agendamento', args=[reserva.pk]), extra, follow=True)

    def test_excluir_mostra_desfazer_e_desfazer_restaura(self):
        reserva = self.criar_agendamento(aula='Volta logo')
        self.entrar(self.professor)
        resposta = self.excluir(reserva)
        self.assertContains(resposta, 'Horário cancelado.')
        self.assertContains(resposta, reverse('desfazer_exclusao'))
        self.assertFalse(Agendamento.objects.filter(aula='Volta logo').exists())
        resposta = self.client.post(reverse('desfazer_exclusao'), follow=True)
        self.assertContains(resposta, 'Reserva restaurada.')
        volta = Agendamento.objects.get(aula='Volta logo')
        self.assertEqual((volta.data, volta.horario, volta.usuario), (reserva.data, reserva.horario, self.professor))

    def test_desfazer_serie_restaura_todas(self):
        serie = uuid.uuid4()
        a = self.criar_agendamento(serie=serie, aula='Série')
        self.criar_agendamento(serie=serie, data=self.daqui_5 + timedelta(days=7), aula='Série')
        self.entrar(self.professor)
        self.excluir(a, serie='1')
        self.assertFalse(Agendamento.objects.filter(aula='Série').exists())
        self.client.post(reverse('desfazer_exclusao'))
        self.assertEqual(Agendamento.objects.filter(aula='Série', serie=serie).count(), 2)

    def test_horario_ocupado_nesse_meio_tempo_nao_volta(self):
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        self.excluir(reserva)
        self.criar_agendamento(usuario=self.outro_professor, aula='Pegou o horário')
        resposta = self.client.post(reverse('desfazer_exclusao'), follow=True)
        self.assertContains(resposta, 'Não foi possível desfazer')
        self.assertEqual(Agendamento.objects.get().aula, 'Pegou o horário')

    def test_prazo_vencido_ou_desfazer_duas_vezes(self):
        from unittest import mock
        from django.utils import timezone
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        self.excluir(reserva)
        depois = timezone.now() + timedelta(minutes=11)
        with mock.patch('agendamentos.views.alterar.timezone.now', return_value=depois):
            resposta = self.client.post(reverse('desfazer_exclusao'), follow=True)
        self.assertContains(resposta, 'o prazo de alguns minutos acabou')
        self.assertFalse(Agendamento.objects.exists())
        resposta = self.client.post(reverse('desfazer_exclusao'), follow=True)  # nada guardado
        self.assertContains(resposta, 'Não dá mais para desfazer')

    def test_coordenacao_desfaz_e_o_dono_e_avisado(self):
        from django.core import mail
        reserva = self.criar_agendamento()
        self.entrar(self.coordenador)
        self.excluir(reserva)
        self.client.post(reverse('desfazer_exclusao'))
        self.assertEqual(mail.outbox[-1].subject, 'Reserva restaurada')
        self.assertEqual(mail.outbox[-1].to, ['prof_a@example.com'])

    def test_volta_para_a_pagina_de_onde_veio(self):
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.post(reverse('deletar_agendamento', args=[reserva.pk]),
                                    {'voltar': reverse('historico')})
        self.assertRedirects(resposta, reverse('historico'))
        resposta = self.client.post(reverse('deletar_agendamento', args=[self.criar_agendamento(horario=self.manha_2).pk]),
                                    {'voltar': 'https://exemplo-malicioso.com/'})
        self.assertRedirects(resposta, reverse('home'))


class CelularEAcessibilidadeTest(BaseTestCase):
    def test_grade_sabe_o_ambiente_que_a_pessoa_mais_usa(self):
        self.criar_agendamento(ambiente=self.sala)
        self.criar_agendamento(ambiente=self.sala, horario=self.manha_2)
        self.criar_agendamento(ambiente=self.lab, horario=self.manha_3)
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'))
        self.assertEqual(resposta.context['ambiente_preferido'], self.sala.pk)
        self.assertContains(resposta, f'data-ambiente-preferido="{self.sala.pk}"')
        self.entrar(self.outro_professor)  # sem histórico: o ambiente padrão
        self.assertEqual(self.client.get(reverse('disponibilidade')).context['ambiente_preferido'], self.lab.pk)

    def test_atalho_para_pular_o_menu_e_filtros_recolhiveis(self):
        self.criar_agendamento()  # a busca só aparece para quem tem alguma reserva
        self.entrar(self.professor)
        resposta = self.client.get(reverse('reservas'))
        self.assertContains(resposta, 'href="#conteudo">Pular para o conteúdo</a>')
        self.assertContains(resposta, 'id="conteudo"')
        # A busca fica sempre à vista; os outros filtros começam recolhidos e abrem quando estão em uso
        self.assertContains(resposta, 'id="busca"')
        self.assertContains(resposta, '<details class="filtros-recolhiveis mais-filtros">')
        resposta = self.client.get(reverse('reservas'), {'turno_filtro': 'MATUTINO', 'filtrar': '1'})
        self.assertContains(resposta, '<details class="filtros-recolhiveis mais-filtros" open>')


class AgendaUnificadaTest(BaseTestCase):
    """Agenda e Calendário numa página só: Dia · Semana · Mês (docs/REGRAS.md, "Página Agenda", item 0)"""

    def test_endereco_antigo_leva_ao_mes_da_agenda(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('calendario'), {'mes': '2026-11', 'todos': '1'})
        self.assertRedirects(resposta, reverse('disponibilidade') + '?periodo=mes&mes=2026-11&todos=1', fetch_redirect_response=False)
        semana = self.client.get(reverse('calendario'), {'visao': 'semana'})
        self.assertRedirects(semana, reverse('disponibilidade') + '?periodo=semana', fetch_redirect_response=False)

    def test_mes_e_semana_sem_janela_de_reserva_e_com_o_seletor(self):
        self.entrar(self.professor)
        for periodo in ('mes', 'semana'):
            resposta = self.client.get(reverse('disponibilidade'), {'periodo': periodo})
            self.assertTemplateUsed(resposta, 'agendamentos/disponibilidade.html')
            self.assertContains(resposta, 'id="calendario"')
            self.assertContains(resposta, f'data-periodo="{periodo}"')
            self.assertContains(resposta, f'data-dia="{reverse("disponibilidade")}"')
            self.assertNotContains(resposta, 'id="modal-novo"')
            self.assertContains(resposta, 'aria-label="Período da agenda"')

    def test_dia_continua_com_a_grade_e_o_seletor(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'))
        self.assertEqual(resposta.context['periodo'], 'dia')
        self.assertContains(resposta, 'id="modal-novo"')
        self.assertContains(resposta, f'href="{reverse("disponibilidade")}?periodo=mes&amp;mes=')
        self.assertNotContains(resposta, 'id="calendario"')

    def test_menu_sem_calendario(self):
        self.entrar(self.professor)
        html = self.client.get(reverse('disponibilidade')).content.decode()
        menu = html[html.index('id="menu-principal"'):html.index('</nav>', html.index('id="menu-principal"'))]
        self.assertNotIn('Calendário', menu)
        self.assertIn('>Agenda</a>', menu)

    def test_reservar_no_dia_volta_para_o_dia(self):
        url = reverse('disponibilidade') + f'?data={self.daqui_5:%Y-%m-%d}'
        self.entrar(self.professor)
        resposta = self.client.post(url, self.dados_formulario(aula='Pela agenda'))
        self.assertRedirects(resposta, url, fetch_redirect_response=False)
        self.assertTrue(Agendamento.objects.filter(aula='Pela agenda').exists())
