"""Usei / Não usei, lista de espera com o horário guardado e equipamentos com unidades"""
from datetime import timedelta

from django.core import mail
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from ..models import Agendamento, Ambiente, InteresseHorario, OfertaHorario
from .base import BaseTestCase


class UsoTests(BaseTestCase):
    def setUp(self):
        self.passada = self.criar_agendamento(data=self.hoje - timedelta(days=2), aula='Robótica')

    def test_dono_marca_e_some_do_card(self):
        self.entrar(self.professor)
        inicio = self.client.get(reverse('home'))
        self.assertIn(self.passada, inicio.context['confirmar_uso'])
        self.assertContains(inicio, 'Confirme o uso')
        self.client.post(reverse('marcar_uso', args=[self.passada.pk]), {'uso': 'USOU'})
        self.passada.refresh_from_db()
        self.assertEqual(self.passada.uso, Agendamento.USOU)
        self.assertEqual(self.passada.uso_por, self.professor)
        self.assertNotIn(self.passada, self.client.get(reverse('home')).context['confirmar_uso'])

    def test_clicar_de_novo_apaga_a_resposta(self):
        self.entrar(self.professor)
        self.client.post(reverse('marcar_uso', args=[self.passada.pk]), {'uso': 'NAO_USOU'})
        self.client.post(reverse('marcar_uso', args=[self.passada.pk]), {'uso': ''})
        self.passada.refresh_from_db()
        self.assertEqual(self.passada.uso, '')
        self.assertIsNone(self.passada.uso_em)

    def test_aula_que_nao_comecou_nao_pode(self):
        futura = self.criar_agendamento()
        self.entrar(self.professor)
        self.assertEqual(self.client.post(reverse('marcar_uso', args=[futura.pk]), {'uso': 'USOU'}).status_code, 403)

    def test_outro_professor_nao_pode_e_coordenacao_pode(self):
        self.entrar(self.outro_professor)
        self.assertEqual(self.client.post(reverse('marcar_uso', args=[self.passada.pk]), {'uso': 'USOU'}).status_code, 403)
        self.entrar(self.coordenador)
        self.client.post(reverse('marcar_uso', args=[self.passada.pk]), {'uso': 'NAO_USOU'})
        self.passada.refresh_from_db()
        self.assertEqual(self.passada.uso, Agendamento.NAO_USOU)

    def test_resposta_invalida(self):
        self.entrar(self.professor)
        self.assertEqual(self.client.post(reverse('marcar_uso', args=[self.passada.pk]), {'uso': 'TALVEZ'}).status_code, 403)

    def test_historico_filtra_e_relatorio_mostra_a_taxa(self):
        outra = self.criar_agendamento(data=self.hoje - timedelta(days=3), horario=self.manha_2)
        Agendamento.objects.filter(pk=outra.pk).update(uso=Agendamento.USOU)
        self.entrar(self.professor)
        pendentes = self.client.get(reverse('historico'), {'uso': 'pendente'})
        self.assertEqual([a.pk for a in pendentes.context['agendamentos']], [self.passada.pk])
        self.assertContains(pendentes, 'Usei')
        relatorio = self.client.get(reverse('relatorios'))
        self.assertEqual(relatorio.context['uso'], {'usadas': 1, 'nao_usadas': 0, 'sem_resposta': 1, 'taxa': 100})


class ListaDeEsperaTests(BaseTestCase):
    def setUp(self):
        # Turno da manhã do laboratório com uma reserva, e dois professores na fila
        self.reserva = self.criar_agendamento(usuario=self.admin, horario=self.manha_2, professor='Admin')
        InteresseHorario.objects.create(usuario=self.professor, data=self.daqui_5, ambiente=self.lab, turno='MATUTINO')
        InteresseHorario.objects.create(usuario=self.outro_professor, data=self.daqui_5, ambiente=self.lab, turno='MATUTINO')
        mail.outbox.clear()

    def excluir(self):
        self.entrar(self.admin)
        self.client.post(reverse('deletar_agendamento', args=[self.reserva.pk]))
        mail.outbox[:] = [m for m in mail.outbox if 'Guardamos' in m.subject or 'Liberou' in m.subject]

    def test_horario_fica_guardado_para_o_primeiro_da_fila(self):
        self.excluir()
        oferta = OfertaHorario.objects.get()
        self.assertEqual((oferta.usuario, oferta.horario, oferta.situacao), (self.professor, self.manha_2, OfertaHorario.ABERTA))
        self.assertAlmostEqual((oferta.expira_em - timezone.now()).total_seconds(), 3600, delta=60)
        self.assertEqual([m.to for m in mail.outbox], [[self.professor.email]])
        # O pedido dele sai da fila; o do outro continua
        self.assertEqual(list(InteresseHorario.objects.values_list('usuario', flat=True)), [self.outro_professor.pk])

    def test_outro_nao_reserva_e_o_da_vez_reserva(self):
        self.excluir()
        self.entrar(self.outro_professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario())
        self.assertContains(resposta, 'guardado para a lista de espera')
        self.assertFalse(Agendamento.objects.filter(usuario=self.outro_professor).exists())
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('home')), 'Guardamos um horário para você')
        self.client.post(reverse('home'), self.dados_formulario())
        self.assertTrue(Agendamento.objects.filter(usuario=self.professor, horario=self.manha_2).exists())
        self.assertEqual(OfertaHorario.objects.get().situacao, OfertaHorario.ACEITA)

    def test_agenda_mostra_guardado_para_os_outros(self):
        self.excluir()
        self.entrar(self.outro_professor)
        agenda = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat(), 'visao': 'grade'})
        self.assertContains(agenda, 'Guardado para a fila')
        api = self.client.get(reverse('api_horarios_ocupados'), {'data': self.daqui_5.isoformat(), 'ambiente': self.lab.pk})
        self.assertIn(self.manha_2.pk, api.json()['ocupados'])
        self.entrar(self.professor)
        api = self.client.get(reverse('api_horarios_ocupados'), {'data': self.daqui_5.isoformat(), 'ambiente': self.lab.pk})
        self.assertNotIn(self.manha_2.pk, api.json()['ocupados'])

    def test_nao_preciso_passa_para_o_proximo(self):
        self.excluir()
        mail.outbox.clear()
        self.entrar(self.professor)
        self.client.post(reverse('recusar_oferta', args=[OfertaHorario.objects.get().pk]))
        self.assertEqual(OfertaHorario.objects.get(usuario=self.professor).situacao, OfertaHorario.RECUSADA)
        self.assertEqual(OfertaHorario.objects.get(usuario=self.outro_professor).situacao, OfertaHorario.ABERTA)
        self.assertEqual([m.to for m in mail.outbox], [[self.outro_professor.email]])

    def test_prazo_acabou_passa_para_o_proximo_ao_abrir_a_agenda(self):
        self.excluir()
        OfertaHorario.objects.update(expira_em=timezone.now() - timedelta(minutes=1))
        self.entrar(self.outro_professor)
        self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertEqual(OfertaHorario.objects.get(usuario=self.professor).situacao, OfertaHorario.EXPIRADA)
        self.assertEqual(OfertaHorario.objects.get(usuario=self.outro_professor).situacao, OfertaHorario.ABERTA)

    def test_sem_ninguem_na_fila_fica_livre(self):
        InteresseHorario.objects.all().delete()
        self.excluir()
        self.assertFalse(OfertaHorario.objects.exists())

    def test_so_um_pode_recusar_a_propria_oferta(self):
        self.excluir()
        self.entrar(self.outro_professor)
        self.assertEqual(self.client.post(reverse('recusar_oferta', args=[OfertaHorario.objects.get().pk])).status_code, 404)

    def test_equipamento_nao_tem_fila_avisa_todos(self):
        Ambiente.objects.filter(pk=self.lab.pk).update(unidades=30)
        self.excluir()
        self.assertFalse(OfertaHorario.objects.exists())
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), sorted([self.professor.email, self.outro_professor.email]))


class EquipamentoTests(BaseTestCase):
    def setUp(self):
        self.notebooks = Ambiente.objects.create(codigo='NOTEBOOKS', nome='Carrinho de notebooks', unidades=30)

    def reservar(self, usuario, unidades, **campos):
        self.entrar(usuario)
        return self.client.post(reverse('home'), self.dados_formulario(
            ambiente=self.notebooks.pk, unidades=unidades, confirmar_simultaneo='on', **campos))

    def test_duas_turmas_dividem_e_a_terceira_nao_cabe(self):
        self.reservar(self.professor, 15)
        self.reservar(self.outro_professor, 15, turma=self.turma('3C').pk)
        reservas = Agendamento.objects.filter(ambiente=self.notebooks).order_by('vaga')
        self.assertEqual([(r.unidades, r.vaga) for r in reservas], [(15, 1), (15, 2)])
        resposta = self.reservar(self.admin, 1)
        self.assertContains(resposta, 'não tem unidades livres')
        self.assertEqual(Agendamento.objects.filter(ambiente=self.notebooks).count(), 2)

    def test_pede_mais_do_que_sobrou(self):
        self.reservar(self.professor, 20)
        resposta = self.reservar(self.outro_professor, 15)
        self.assertContains(resposta, 'só 10 de 30 unidades livres')

    def test_mais_do_que_o_total_e_sem_unidades(self):
        self.assertContains(self.reservar(self.professor, 31), 'tem 30 unidades')
        self.assertContains(self.reservar(self.professor, ''), 'Diga quantas unidades')
        self.assertFalse(Agendamento.objects.exists())

    def test_agenda_e_api_mostram_o_que_sobra(self):
        self.reservar(self.professor, 12)
        self.entrar(self.outro_professor)
        agenda = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat(), 'visao': 'grade'})
        self.assertContains(agenda, 'Livre: 18 de 30')
        self.assertContains(agenda, 'Reservado · 12 un.')
        api = self.client.get(reverse('api_horarios_ocupados'), {'data': self.daqui_5.isoformat(), 'ambiente': self.notebooks.pk}).json()
        self.assertEqual(api['livres'], {str(self.manha_2.pk): 18})
        self.assertNotIn(self.manha_2.pk, api['ocupados'])

    def test_editar_aumentando_as_unidades(self):
        self.reservar(self.professor, 10)
        self.reservar(self.outro_professor, 15)
        minha = Agendamento.objects.get(usuario=self.professor)
        self.entrar(self.professor)
        dados = self.dados_formulario(ambiente=self.notebooks.pk, unidades=16, confirmar_simultaneo='on')
        self.assertContains(self.client.post(reverse('editar_agendamento', args=[minha.pk]), dados), 'só 15 de 30')
        dados['unidades'] = 15
        self.client.post(reverse('editar_agendamento', args=[minha.pk]), dados)
        minha.refresh_from_db()
        self.assertEqual(minha.unidades, 15)

    def test_ambiente_comum_ignora_unidades_e_o_banco_recusa_duas(self):
        self.entrar(self.professor)
        self.client.post(reverse('home'), self.dados_formulario(unidades=7))
        reserva = Agendamento.objects.get()
        self.assertEqual((reserva.unidades, reserva.vaga), (1, 1))
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.criar_agendamento(horario=self.manha_2, usuario=self.outro_professor)

    def test_configuracoes_ambientes_aceita_unidades(self):
        self.entrar(self.admin)
        self.client.post(reverse('editar_ambiente', args=[self.notebooks.pk]), {'nome': self.notebooks.nome, 'unidades': 25})
        self.notebooks.refresh_from_db()
        self.assertEqual(self.notebooks.unidades, 25)
        resposta = self.client.post(reverse('editar_ambiente', args=[self.notebooks.pk]), {'nome': self.notebooks.nome, 'unidades': 1})
        self.assertContains(resposta, 'pelo menos 2 unidades')

    def test_desfazer_volta_se_couber(self):
        self.reservar(self.professor, 20)
        minha = Agendamento.objects.get()
        self.entrar(self.professor)
        self.client.post(reverse('deletar_agendamento', args=[minha.pk]))
        self.reservar(self.outro_professor, 15)
        self.entrar(self.professor)
        self.client.post(reverse('desfazer_exclusao'))
        self.assertFalse(Agendamento.objects.filter(usuario=self.professor).exists())  # 20 + 15 passaria de 30


@override_settings(CONFIRMAR_USO_NO_LOGIN=True)
class ConfirmarUsoNoLoginTests(BaseTestCase):
    def setUp(self):
        self.passada = self.criar_agendamento(data=self.hoje - timedelta(days=1))
        self.outra = self.criar_agendamento(data=self.hoje - timedelta(days=2), horario=self.manha_2)

    def test_ao_entrar_aparece_o_card_e_so_some_depois_de_responder(self):
        self.client.force_login(self.professor)
        pagina = self.client.get(reverse('historico'))
        self.assertEqual(pagina.status_code, 200)
        self.assertContains(pagina, 'data-obrigatorio')
        self.assertContains(pagina, 'Marcar todas como Usei')
        self.assertEqual(len(pagina.context['uso_obrigatorio']), 2)
        # Responder uma não basta; respondendo a outra (pelo card, sem recarregar), o card some
        resposta = self.client.post(reverse('marcar_uso', args=[self.passada.pk]), {'uso': 'USOU'},
                                    HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resposta.json()['uso'], 'USOU')
        self.assertContains(self.client.get(reverse('home')), 'data-obrigatorio')
        self.client.post(reverse('marcar_uso', args=[self.outra.pk]), {'uso': 'NAO_USOU'})
        self.assertNotContains(self.client.get(reverse('home')), 'data-obrigatorio')
        self.assertNotIn('confirmar_uso', self.client.session)

    def test_enquanto_o_card_esta_aberto_nada_mais_e_salvo(self):
        self.client.force_login(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario())
        self.assertRedirects(resposta, reverse('home'), fetch_redirect_response=False)
        self.assertFalse(Agendamento.objects.filter(aula='Robótica').exists())

    def test_marcar_todas(self):
        self.client.force_login(self.professor)
        resposta = self.client.post(reverse('confirmar_uso'), {'todas': '1', 'next': '/disponibilidade/'})
        self.assertRedirects(resposta, '/disponibilidade/', fetch_redirect_response=False)
        self.assertEqual(Agendamento.objects.filter(usuario=self.professor, uso=Agendamento.USOU).count(), 2)
        self.assertNotContains(self.client.get(reverse('home')), 'data-obrigatorio')

    def test_sem_pendencia_nao_aparece(self):
        Agendamento.objects.update(uso=Agendamento.USOU)
        self.client.force_login(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), 'data-obrigatorio')

    def test_aula_antiga_ou_de_hoje_que_nao_terminou_nao_conta(self):
        Agendamento.objects.all().delete()
        self.criar_agendamento(data=self.hoje - timedelta(days=20))
        self.criar_agendamento(data=self.hoje, horario=self.tarde_1)  # o relógio dos testes marca 06:30
        self.client.force_login(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), 'data-obrigatorio')

    def test_aula_que_termina_durante_a_sessao_nao_bloqueia(self):
        Agendamento.objects.all().delete()
        self.client.force_login(self.professor)  # entrou sem pendências
        self.criar_agendamento(data=self.hoje - timedelta(days=1))
        self.assertNotContains(self.client.get(reverse('home')), 'data-obrigatorio')

    def test_desligado_no_env(self):
        with self.settings(CONFIRMAR_USO_NO_LOGIN=False):
            self.client.force_login(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), 'data-obrigatorio')

    def test_ver_como_nao_mostra_o_card(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('ver_como', args=[self.professor.pk]))
        self.assertNotContains(self.client.get(reverse('home')), 'data-obrigatorio')
