import re

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse

from ..models import PerfilUsuario
from .base import BaseTestCase

SENHA_NOVA = 'SenhaForte#2026'


def ultimo_codigo():
    return re.search(r'\b(\d{6})\b', mail.outbox[-1].body).group(1)


class CadastroComConfirmacaoTest(BaseTestCase):
    def setUp(self):
        cache.clear()

    def cadastrar(self, email='nova@example.com', nome='Nova Pessoa', senha=SENHA_NOVA):
        return self.client.post(reverse('registrar'), {
            'nome': nome.split()[0], 'sobrenome': ' '.join(nome.split()[1:]) or 'Teste', 'email': email, 'password1': senha, 'password2': senha,
        })

    def logado(self):
        return '_auth_user_id' in self.client.session

    def test_conta_so_ativa_com_o_codigo_e_ja_entra(self):
        self.cadastrar()
        nova = User.objects.get(email='nova@example.com')
        self.assertFalse(nova.is_active)
        self.assertFalse(PerfilUsuario.de(nova).email_confirmado)
        self.assertIn('confirmar seu cadastro', mail.outbox[-1].subject)
        self.assertContains(self.client.get(reverse('confirmar_cadastro')), 'no**@example.com')

        resposta = self.client.post(reverse('confirmar_cadastro'), {'codigo': ultimo_codigo()})
        self.assertRedirects(resposta, reverse('home'))
        nova.refresh_from_db()
        self.assertTrue(nova.is_active)
        self.assertTrue(PerfilUsuario.de(nova).email_confirmado)
        self.assertTrue(self.logado())

    def test_sem_confirmar_nao_entra(self):
        self.cadastrar()
        self.client.post(reverse('confirmar_cadastro'), {'codigo': '000000'})
        self.assertFalse(self.logado())
        self.assertFalse(User.objects.get(email='nova@example.com').is_active)

    def test_login_de_conta_nao_confirmada_reenvia_codigo(self):
        self.cadastrar()
        self.client.session.flush()
        enviados = len(mail.outbox)
        resposta = self.client.post(reverse('login'), {'username': 'nova@example.com', 'password': SENHA_NOVA})
        self.assertRedirects(resposta, reverse('confirmar_cadastro'))
        self.assertEqual(len(mail.outbox), enviados + 1)
        self.client.post(reverse('confirmar_cadastro'), {'codigo': ultimo_codigo()})
        self.assertTrue(self.logado())

    def test_login_de_conta_nao_confirmada_com_senha_errada_nao_reenvia(self):
        self.cadastrar()
        enviados = len(mail.outbox)
        resposta = self.client.post(reverse('login'), {'username': 'nova@example.com', 'password': 'errada'})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(len(mail.outbox), enviados)

    def test_cadastrar_de_novo_sem_ter_confirmado(self):
        self.cadastrar(nome='Nome Errado')
        self.cadastrar(nome='Nome Certo', senha='OutraSenha#2026')
        self.assertEqual(User.objects.filter(email='nova@example.com').count(), 1)
        self.client.post(reverse('confirmar_cadastro'), {'codigo': ultimo_codigo()})
        nova = User.objects.get(email='nova@example.com')
        self.assertEqual(nova.get_full_name(), 'Nome Certo')
        self.assertTrue(nova.check_password('OutraSenha#2026'))

    def test_email_que_ja_tem_conta_nao_e_alterado(self):
        self.cadastrar(email='prof_a@example.com', senha='SenhaDoAtacante#1')
        self.client.post(reverse('confirmar_cadastro'), {'codigo': '123456'})
        self.professor.refresh_from_db()
        self.assertTrue(self.professor.check_password('senha-de-teste-123'))
        self.assertFalse(self.logado())

    @override_settings(CADASTRO_DOMINIOS=['escola.com'])
    def test_restricao_de_dominio(self):
        resposta = self.cadastrar(email='alguem@gmail.com')
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('email', resposta.context['form'].errors)
        self.assertFalse(User.objects.filter(email='alguem@gmail.com').exists())
        self.assertRedirects(self.cadastrar(email='alguem@escola.com'), reverse('confirmar_cadastro'))

    def test_reenviar_codigo_do_cadastro(self):
        self.cadastrar()
        resposta = self.client.post(reverse('reenviar_confirmacao'), follow=True)
        self.assertContains(resposta, 'Aguarde')

    def test_tela_sem_cadastro_pendente_volta_ao_cadastro(self):
        self.assertRedirects(self.client.get(reverse('confirmar_cadastro')), reverse('registrar'))

    def test_administrador_ativa_conta_nao_confirmada(self):
        self.cadastrar()
        nova = User.objects.get(email='nova@example.com')
        self.entrar(self.admin)
        resposta = self.client.get(reverse('lista_usuarios'), {'filtro': 'pendentes'})
        self.assertIn(nova, [linha['usuario'] for linha in resposta.context['linhas']])
        self.client.post(reverse('reativar_usuario', args=[nova.pk]))
        nova.refresh_from_db()
        self.assertTrue(nova.is_active)
        self.assertTrue(PerfilUsuario.de(nova).email_confirmado)
