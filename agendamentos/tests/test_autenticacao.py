import re

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse

from .base import SENHA, BaseTestCase


class RegistroTest(BaseTestCase):
    def registrar(self, **campos):
        dados = {
            'username': 'novo', 'first_name': 'Novo', 'email': 'novo@example.com',
            'password1': 'SenhaForte#2026', 'password2': 'SenhaForte#2026',
        }
        dados.update(campos)
        return self.client.post(reverse('registrar'), dados)

    def mensagens(self, resposta):
        return [str(m) for m in resposta.context['messages']]

    def test_registro_cria_usuario_sem_permissao_de_agendar(self):
        self.assertRedirects(self.registrar(), reverse('login'))
        novo = User.objects.get(username='novo')
        self.assertFalse(novo.groups.exists())
        self.assertFalse(novo.is_staff)

    def test_duas_senhas_vazias_geram_uma_mensagem(self):
        resposta = self.registrar(password1='', password2='')
        self.assertEqual(self.mensagens(resposta), ['O campo senha é obrigatório.'])
        form = resposta.context['form']
        self.assertEqual(form.errors['password1'], ['Este campo é obrigatório.'])
        self.assertEqual(form.errors['password2'], ['Este campo é obrigatório.'])

    def test_uma_senha_vazia(self):
        self.assertEqual(self.mensagens(self.registrar(password2='')), ['O campo senha é obrigatório.'])

    def test_campo_obrigatorio_usa_nome_do_campo(self):
        self.assertEqual(self.mensagens(self.registrar(first_name='')), ['O campo nome é obrigatório.'])

    def test_email_repetido(self):
        resposta = self.registrar(email='PROF_A@example.com')
        self.assertTrue(any('já está cadastrado' in m for m in self.mensagens(resposta)))


class LoginTest(BaseTestCase):
    def setUp(self):
        cache.clear()

    def test_login_e_logout(self):
        resposta = self.client.post(reverse('login'), {'username': 'prof_a', 'password': SENHA})
        self.assertRedirects(resposta, reverse('home'))
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))

    def test_login_respeita_next_interno(self):
        resposta = self.client.post(reverse('login') + '?next=/historico/', {'username': 'prof_a', 'password': SENHA})
        self.assertRedirects(resposta, reverse('historico'))

    def test_login_ignora_next_externo(self):
        resposta = self.client.post(
            reverse('login') + '?next=https://exemplo-malicioso.com/', {'username': 'prof_a', 'password': SENHA},
        )
        self.assertRedirects(resposta, reverse('home'))

    @override_settings(LOGIN_MAX_TENTATIVAS=3)
    def test_bloqueia_depois_de_varias_falhas(self):
        for _ in range(3):
            self.client.post(reverse('login'), {'username': 'prof_a', 'password': 'errada'})
        resposta = self.client.post(reverse('login'), {'username': 'prof_a', 'password': SENHA})
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(any('Muitas tentativas' in str(m) for m in resposta.context['messages']))
        self.assertNotIn('_auth_user_id', self.client.session)


class RecuperarSenhaTest(BaseTestCase):
    def test_fluxo_completo(self):
        resposta = self.client.post(reverse('senha_recuperar'), {'email': 'prof_a@example.com'})
        self.assertRedirects(resposta, reverse('senha_enviada'))
        self.assertEqual(len(mail.outbox), 1)

        link = re.search(r'http://testserver(/senha/nova/\S+)', mail.outbox[0].body).group(1)
        resposta = self.client.get(link, follow=True)
        nova = 'OutraSenha#2026'
        resposta = self.client.post(resposta.redirect_chain[-1][0], {'new_password1': nova, 'new_password2': nova})
        self.assertRedirects(resposta, reverse('senha_alterada'))
        self.assertTrue(self.client.login(username='prof_a', password=nova))


class PerfilTest(BaseTestCase):
    def setUp(self):
        self.entrar(self.professor)

    def test_atualiza_dados(self):
        resposta = self.client.post(reverse('perfil'), {
            'acao': 'dados', 'first_name': 'Ana Maria', 'last_name': 'Souza', 'email': 'ana@example.com',
        })
        self.assertRedirects(resposta, reverse('perfil'))
        self.professor.refresh_from_db()
        self.assertEqual(self.professor.get_full_name(), 'Ana Maria Souza')

    def test_troca_senha_mantem_sessao(self):
        nova = 'NovaSenha#2026'
        resposta = self.client.post(reverse('perfil'), {
            'acao': 'senha', 'old_password': SENHA, 'new_password1': nova, 'new_password2': nova,
        })
        self.assertRedirects(resposta, reverse('perfil'))
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)
        self.professor.refresh_from_db()
        self.assertTrue(self.professor.check_password(nova))
