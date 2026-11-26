"""Editar uma reserva numa janela da página Reservas (?parcial=1), sem ir para outra página"""
from datetime import timedelta

from django.urls import reverse

from .base import BaseTestCase


class EditarNaJanelaTests(BaseTestCase):
    def setUp(self):
        self.reserva = self.criar_agendamento(horario=self.manha_1, turma=self.turma_ef2)
        self.client.force_login(self.professor)
        self.url = reverse('editar_agendamento', args=[self.reserva.pk])

    def dados(self, **campos):
        return self.dados_formulario(horario=self.reserva.horario_id, **campos)

    def test_abre_so_o_conteudo_da_janela(self):
        resposta = self.client.get(self.url, {'parcial': '1'})
        self.assertEqual(resposta['X-Janela-Editar'], '1')
        self.assertContains(resposta, 'data-form-editar')
        self.assertContains(resposta, 'id="editar-horarios-dados"')
        self.assertNotContains(resposta, '<html')

    def test_salvar_responde_ok_e_altera(self):
        resposta = self.client.post(self.url + '?parcial=1', self.dados(aula='Aula nova'))
        self.assertEqual(resposta.json(), {'ok': True})
        self.reserva.refresh_from_db()
        self.assertEqual(self.reserva.aula, 'Aula nova')

    def test_erro_volta_a_janela_com_os_campos(self):
        resposta = self.client.post(self.url + '?parcial=1', self.dados(aula=''))
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(resposta['X-Janela-Editar'], '1')
        self.assertContains(resposta, 'Confira os campos destacados', status_code=400)

    def test_reserva_que_ja_passou(self):
        self.reserva.data = self.hoje - timedelta(days=3)
        self.reserva.save()
        self.assertEqual(self.client.get(self.url, {'parcial': '1'}).status_code, 409)

    def test_outro_professor_nao_abre(self):
        self.client.force_login(self.outro_professor)
        self.assertEqual(self.client.get(self.url, {'parcial': '1'}).status_code, 403)

    def test_pagina_de_edicao_continua_funcionando(self):
        resposta = self.client.get(self.url)
        self.assertContains(resposta, 'id="horarios-dados"')
        resposta = self.client.post(self.url, self.dados(aula='Pela página'))
        self.assertEqual(resposta.status_code, 302)

    def test_card_abre_a_janela(self):
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, 'data-editar-na-pagina')
        self.assertContains(resposta, 'id="modal-editar"')
        self.assertContains(resposta, 'js/editar_janela.js')


class LixeiraTests(BaseTestCase):
    def test_excluir_do_card_e_uma_lixeira_com_nome(self):
        self.criar_agendamento()
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, 'aria-label="Cancelar horário"')
        card = resposta.content.decode().split('<article class="agendamento')[1].split('</article>')[0]
        self.assertNotIn('>Cancelar horário</button>', card)  # no card é só o ícone (a confirmação continua com texto)
