import uuid
from datetime import timedelta

from django.urls import reverse

from ..models import Agendamento, HistoricoReserva
from .base import BaseTestCase


class HistoricoDeAlteracoesTest(BaseTestCase):
    def acoes(self):
        return list(HistoricoReserva.objects.order_by('pk').values_list('acao', flat=True))

    def test_criar_alterar_excluir_e_desfazer_ficam_registrados(self):
        self.entrar(self.professor)
        self.client.post(reverse('home'), self.dados_formulario(aula='Com histórico'))
        reserva = Agendamento.objects.get(aula='Com histórico')
        self.client.post(reverse('editar_agendamento', args=[reserva.pk]),
                         self.dados_formulario(horario=self.tarde_1.pk, aula='Com histórico'))
        alteracao = HistoricoReserva.objects.get(acao='alterada')
        self.assertIn('Horário: 07:50 às 08:40 → 13:00 às 13:50', alteracao.detalhes)
        self.assertEqual(alteracao.autor, self.professor)
        self.assertEqual(alteracao.autor_nome, 'Ana')

        self.client.post(reverse('deletar_agendamento', args=[reserva.pk]))
        excluida = HistoricoReserva.objects.get(acao='excluida')
        self.assertIsNone(excluida.agendamento)  # a reserva sumiu, o registro ficou
        self.assertIn('13:00 às 13:50', excluida.reserva)
        self.client.post(reverse('desfazer_exclusao'))
        self.assertEqual(self.acoes(), ['criada', 'alterada', 'excluida', 'restaurada'])

    def test_salvar_sem_mudar_nada_nao_registra(self):
        reserva = self.criar_agendamento(horario=self.manha_2, turma=self.turma_ef2, aula='Robótica')
        self.entrar(self.professor)
        self.client.post(reverse('editar_agendamento', args=[reserva.pk]), self.dados_formulario())
        self.assertEqual(self.acoes(), [])

    def test_troca_de_professor_e_reserva_em_nome_de_outro(self):
        self.entrar(self.admin)
        self.client.post(reverse('home'), self.dados_formulario(para=self.professor.pk, aula='Em nome'))
        criada = HistoricoReserva.objects.get(acao='criada')
        self.assertEqual(criada.detalhes, 'Em nome de Ana')
        self.assertEqual(criada.autor, self.admin)
        reserva = Agendamento.objects.get(aula='Em nome')
        self.client.post(reverse('editar_agendamento', args=[reserva.pk]),
                         self.dados_formulario(aula='Em nome', para=self.outro_professor.pk))
        transferida = HistoricoReserva.objects.get(acao='transferida')
        self.assertIn('Professor: Ana → Bruno', transferida.detalhes)

    def test_serie_registra_cada_reserva(self):
        serie = uuid.uuid4()
        a = self.criar_agendamento(serie=serie)
        self.criar_agendamento(serie=serie, data=self.daqui_5 + timedelta(days=7))
        self.entrar(self.professor)
        self.client.post(reverse('deletar_agendamento', args=[a.pk]), {'serie': '1'})
        self.assertEqual(self.acoes(), ['excluida', 'excluida'])

    def test_edicao_mostra_o_historico_da_reserva(self):
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        self.client.post(reverse('editar_agendamento', args=[reserva.pk]),
                         self.dados_formulario(horario=self.manha_3.pk, turma=reserva.turma.pk, aula=reserva.aula))
        resposta = self.client.get(reverse('editar_agendamento', args=[reserva.pk]))
        self.assertContains(resposta, 'Histórico desta reserva')
        self.assertContains(resposta, 'Horário: 07:00 às 07:50 → 08:40 às 09:30')

    def test_pagina_de_alteracoes_so_para_coordenacao_e_administrador(self):
        reserva = self.criar_agendamento(aula='Visível no histórico')
        self.entrar(self.coordenador)
        self.client.post(reverse('deletar_agendamento', args=[reserva.pk]))
        resposta = self.client.get(reverse('historico_alteracoes'))
        self.assertContains(resposta, 'Visível no histórico')
        self.assertContains(resposta, 'Excluída')
        resposta = self.client.get(reverse('historico_alteracoes'), {'acao': 'criada'})
        self.assertNotContains(resposta, 'Visível no histórico')
        resposta = self.client.get(reverse('historico_alteracoes'), {'busca': 'Coord'})
        self.assertContains(resposta, 'Visível no histórico')
        self.entrar(self.professor)
        self.assertEqual(self.client.get(reverse('historico_alteracoes')).status_code, 403)
        self.assertNotContains(self.client.get(reverse('home')), reverse('historico_alteracoes'))

    def test_painel_avancado_tambem_registra_e_nao_deixa_apagar_o_historico(self):
        reserva = self.criar_agendamento()
        self.entrar(self.admin)
        self.client.post(reverse('admin:agendamentos_agendamento_delete', args=[reserva.pk]), {'post': 'yes'})
        self.assertEqual(HistoricoReserva.objects.get().detalhes, 'Pelo painel avançado')
        linha = HistoricoReserva.objects.get()
        self.assertEqual(self.client.get(reverse('admin:agendamentos_historicoreserva_delete', args=[linha.pk])).status_code, 403)


class AlteracoesEmConfiguracoesTests(BaseTestCase):
    def menu(self):
        html = self.client.get(reverse('home')).content.decode()
        return html.split('id="menu-usuario-lista"')[1].split('</form>')[0]

    def test_administrador_ve_como_aba_de_configuracoes(self):
        self.client.force_login(self.admin)
        self.assertNotIn(reverse('historico_alteracoes'), self.menu())
        resposta = self.client.get(reverse('historico_alteracoes'))
        self.assertContains(resposta, 'aria-current="page" title="Alterações de reservas">Alterações</a>')
        self.assertContains(self.client.get(reverse('configuracoes')), f'href="{reverse("historico_alteracoes")}"')

    def test_coordenacao_continua_com_o_item_no_menu(self):
        self.client.force_login(self.coordenador)
        self.assertIn(reverse('historico_alteracoes'), self.menu())
        self.assertNotContains(self.client.get(reverse('historico_alteracoes')), 'aria-label="Configurações"')
