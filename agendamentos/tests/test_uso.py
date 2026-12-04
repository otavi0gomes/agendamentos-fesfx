"""Check-in / Não utilizado e a confirmação de uso ao entrar"""
from datetime import timedelta

from django.test import override_settings
from django.urls import reverse

from ..models import Agendamento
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
        self.assertContains(pendentes, 'Fazer check-in')
        relatorio = self.client.get(reverse('relatorios'))
        self.assertEqual(relatorio.context['uso'], {'usadas': 1, 'nao_usadas': 0, 'sem_resposta': 1, 'taxa': 100, 'taxa_em_10': 10})
        self.assertContains(relatorio, 'Aulas que aconteceram')
        self.assertContains(relatorio, 'de cada 10 respondidas, 10 tiveram check-in')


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
        self.assertContains(pagina, 'Fazer check-in em todas')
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
