"""Modo "Ver como": o administrador vê o sistema como outra pessoa, sem poder salvar nada"""
from django.contrib.auth.models import User
from django.urls import reverse

from ..models import Agendamento
from ..ver_como import CHAVE
from .base import SENHA, BaseTestCase


class VerComoTests(BaseTestCase):
    def ligar(self, alvo):
        self.client.force_login(self.admin)
        return self.client.post(reverse('ver_como', args=[alvo.pk]))

    def test_admin_ve_como_professor(self):
        self.ligar(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertEqual(resposta.context['user'], self.professor)
        self.assertContains(resposta, 'Minhas reservas')
        self.assertContains(resposta, 'faixa-ver-como')
        self.assertContains(resposta, 'Professores')

    def test_telas_do_administrador_ficam_fechadas(self):
        self.ligar(self.professor)
        self.assertEqual(self.client.get(reverse('lista_usuarios')).status_code, 403)

    def test_nada_e_salvo_no_modo(self):
        self.ligar(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario())
        self.assertEqual(resposta.status_code, 302)
        self.assertFalse(Agendamento.objects.exists())

    def test_nao_exclui_em_nome_da_pessoa(self):
        reserva = self.criar_agendamento()
        self.ligar(self.professor)
        self.client.post(reverse('deletar_agendamento', args=[reserva.pk]))
        self.assertTrue(Agendamento.objects.filter(pk=reserva.pk).exists())

    def test_envio_pela_janela_recebe_erro(self):
        self.ligar(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario(), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resposta.status_code, 403)

    def test_voltar_a_ser_administrador(self):
        self.ligar(self.professor)
        resposta = self.client.post(reverse('parar_ver_como'))
        self.assertRedirects(resposta, reverse('editar_usuario', args=[self.professor.pk]))
        self.assertNotIn(CHAVE, self.client.session)
        self.assertEqual(self.client.get(reverse('home')).context['user'], self.admin)

    def test_sair_funciona_no_modo(self):
        self.ligar(self.professor)
        self.client.post(reverse('logout'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_nao_ve_como_outro_administrador(self):
        outro = User.objects.create_superuser('admin2', 'admin2@example.com', SENHA)
        self.ligar(outro)
        self.assertNotIn(CHAVE, self.client.session)

    def test_quem_nao_e_administrador_nao_liga(self):
        self.client.force_login(self.coordenador)
        resposta = self.client.post(reverse('ver_como', args=[self.professor.pk]))
        self.assertEqual(resposta.status_code, 403)
        self.assertNotIn(CHAVE, self.client.session)

    def test_chave_na_sessao_de_quem_nao_e_admin_nao_vale(self):
        self.client.force_login(self.professor)
        sessao = self.client.session
        sessao[CHAVE] = self.outro_professor.pk
        sessao.save()
        self.assertEqual(self.client.get(reverse('home')).context['user'], self.professor)

    def test_botao_aparece_na_lista_de_usuarios(self):
        self.client.force_login(self.admin)
        resposta = self.client.get(reverse('lista_usuarios'))
        self.assertContains(resposta, reverse('ver_como', args=[self.professor.pk]))
        self.assertNotContains(resposta, reverse('ver_como', args=[self.admin.pk]))
