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
            'nome': 'Novo', 'sobrenome': 'Professor', 'email': 'Novo@Example.com',
            'password1': 'SenhaForte#2026', 'password2': 'SenhaForte#2026',
        }
        dados.update(campos)
        return self.client.post(reverse('registrar'), dados)

    def mensagens(self, resposta):
        return [str(m) for m in resposta.context['messages']]

    def test_cadastro_pede_nome_sobrenome_email_e_senha(self):
        campos = list(self.client.get(reverse('registrar')).context['form'].fields)
        self.assertEqual(campos, ['nome', 'sobrenome', 'email', 'password1', 'password2'])
        resposta = self.client.get(reverse('registrar'))
        self.assertNotContains(resposta, 'Nome de usuário')
        self.assertContains(resposta, 'autocomplete="given-name"')
        self.assertContains(resposta, 'autocomplete="family-name"')

    def test_nome_e_sobrenome_vao_separados_para_a_conta(self):
        from django.contrib.auth.models import User
        self.client.post(reverse('registrar'), {
            'nome': '  Maria  Clara ', 'sobrenome': 'de  Souza', 'email': 'maria@example.com',
            'password1': 'SenhaForte#2026', 'password2': 'SenhaForte#2026',
        })
        conta = User.objects.get(email='maria@example.com')
        self.assertEqual((conta.first_name, conta.last_name), ('Maria Clara', 'de Souza'))

    def test_sobrenome_e_obrigatorio(self):
        resposta = self.client.post(reverse('registrar'), {
            'nome': 'Maria', 'sobrenome': '', 'email': 'maria@example.com',
            'password1': 'SenhaForte#2026', 'password2': 'SenhaForte#2026',
        }, follow=True)
        self.assertIn('sobrenome', resposta.context['form'].errors)
        self.assertContains(resposta, 'O campo sobrenome é obrigatório.')

    def test_registro_usa_email_como_login(self):
        self.assertRedirects(self.registrar(), reverse('confirmar_cadastro'))
        novo = User.objects.get(email='novo@example.com')
        self.assertEqual(novo.username, 'novo@example.com')
        self.assertEqual((novo.first_name, novo.last_name), ('Novo', 'Professor'))
        self.assertFalse(novo.groups.exists())
        self.assertFalse(novo.is_staff)
        self.assertFalse(novo.is_active)  # só depois de confirmar o e-mail

    def test_duas_senhas_vazias_geram_uma_mensagem(self):
        resposta = self.registrar(password1='', password2='')
        self.assertEqual(self.mensagens(resposta), ['O campo senha é obrigatório.'])
        form = resposta.context['form']
        self.assertEqual(form.errors['password1'], ['Este campo é obrigatório.'])
        self.assertEqual(form.errors['password2'], ['Este campo é obrigatório.'])

    def test_uma_senha_vazia(self):
        self.assertEqual(self.mensagens(self.registrar(password2='')), ['O campo senha é obrigatório.'])

    def test_campo_obrigatorio_usa_nome_do_campo(self):
        self.assertEqual(self.mensagens(self.registrar(nome='')), ['O campo nome é obrigatório.'])

    def test_email_repetido_nao_e_revelado(self):
        # A resposta é igual à de um cadastro novo; o dono do e-mail recebe um aviso
        resposta = self.registrar(email='PROF_A@example.com')
        self.assertRedirects(resposta, reverse('confirmar_cadastro'))
        self.assertEqual(User.objects.filter(email__iexact='prof_a@example.com').count(), 1)
        self.assertIn('Tentativa de cadastro', mail.outbox[-1].subject)
        self.assertEqual(mail.outbox[-1].to, ['prof_a@example.com'])

    def test_senha_parecida_com_o_nome_e_recusada(self):
        resposta = self.registrar(nome='Robertinho Silva', password1='robertinho', password2='robertinho')
        self.assertIn('password2', resposta.context['form'].errors)


def codigo_do_ultimo_email():
    return re.search(r'\b(\d{6})\b', mail.outbox[-1].body).group(1)


class LoginTest(BaseTestCase):
    def setUp(self):
        cache.clear()

    def entrar_pelo_form(self, login, senha=SENHA, url=None):
        """Faz as duas etapas: senha e, se ela estiver certa, o código enviado por e-mail"""
        resposta = self.client.post(url or reverse('login'), {'username': login, 'password': senha})
        if resposta.status_code == 302 and resposta.url == reverse('verificar_codigo'):
            resposta = self.client.post(reverse('verificar_codigo'), {'codigo': codigo_do_ultimo_email()})
        return resposta

    def test_login_pelo_email_e_logout(self):
        self.assertRedirects(self.entrar_pelo_form('prof_a@example.com'), reverse('home'))
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))

    def test_email_sem_diferenciar_maiusculas(self):
        self.assertRedirects(self.entrar_pelo_form('  PROF_A@Example.COM '), reverse('home'))

    def test_usuario_comum_nao_entra_com_nome_de_usuario(self):
        self.professor.username = 'prof_a'
        self.professor.save()
        resposta = self.entrar_pelo_form('prof_a')
        self.assertEqual(resposta.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertTrue(any('E-mail ou senha inválidos' in str(m) for m in resposta.context['messages']))

    def test_admin_entra_com_usuario_ou_email(self):
        self.assertRedirects(self.entrar_pelo_form('admin'), reverse('home'))
        self.client.post(reverse('logout'))
        self.assertRedirects(self.entrar_pelo_form('admin@example.com'), reverse('home'))

    def test_login_respeita_next_interno(self):
        resposta = self.entrar_pelo_form('prof_a@example.com', url=reverse('login') + '?next=/historico/')
        self.assertRedirects(resposta, reverse('historico'))

    def test_login_ignora_next_externo(self):
        resposta = self.entrar_pelo_form(
            'prof_a@example.com', url=reverse('login') + '?next=https://exemplo-malicioso.com/',
        )
        self.assertRedirects(resposta, reverse('home'))

    def test_tela_pede_email(self):
        self.assertContains(self.client.get(reverse('login')), '>E-mail</label>')

    @override_settings(LOGIN_MAX_TENTATIVAS=3)
    def test_bloqueia_depois_de_varias_falhas(self):
        for _ in range(3):
            self.entrar_pelo_form('prof_a@example.com', 'errada')
        resposta = self.entrar_pelo_form('prof_a@example.com')
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(any('Muitas tentativas' in str(m) for m in resposta.context['messages']))
        self.assertNotIn('_auth_user_id', self.client.session)


class RecuperarSenhaTest(BaseTestCase):
    def test_fluxo_completo(self):
        resposta = self.client.post(reverse('senha_recuperar'), {'email': 'prof_a@example.com'})
        self.assertRedirects(resposta, reverse('senha_enviada'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('prof_a@example.com', mail.outbox[0].body)

        link = re.search(r'http://testserver(/senha/nova/\S+)', mail.outbox[0].body).group(1)
        resposta = self.client.get(link, follow=True)
        nova = 'OutraSenha#2026'
        resposta = self.client.post(resposta.redirect_chain[-1][0], {'new_password1': nova, 'new_password2': nova})
        self.assertRedirects(resposta, reverse('senha_alterada'))
        self.assertTrue(self.client.login(username='prof_a@example.com', password=nova))


class PerfilTest(BaseTestCase):
    def setUp(self):
        self.entrar(self.professor)

    def test_perfil_tem_so_nome_e_email(self):
        resposta = self.client.get(reverse('perfil'))
        self.assertEqual(list(resposta.context['form'].fields), ['nome', 'email'])
        self.assertNotContains(resposta, '<dt>Usuário</dt>')

    def test_atualiza_nome_e_email_so_depois_do_codigo(self):
        resposta = self.client.post(reverse('perfil'), {
            'acao': 'dados', 'nome': 'Ana Maria Souza', 'email': 'Ana.Nova@Example.com',
        })
        self.assertRedirects(resposta, reverse('confirmar_troca_email'))
        self.professor.refresh_from_db()
        self.assertEqual(self.professor.get_full_name(), 'Ana Maria Souza')  # o nome já vale
        self.assertEqual(self.professor.email, 'prof_a@example.com')  # o e-mail ainda não
        self.assertEqual(mail.outbox[-1].to, ['ana.nova@example.com'])

        codigo = re.search(r'\b(\d{6})\b', mail.outbox[-1].body).group(1)
        self.assertRedirects(self.client.post(reverse('confirmar_troca_email'), {'codigo': codigo}), reverse('perfil'))
        self.professor.refresh_from_db()
        self.assertEqual(self.professor.email, 'ana.nova@example.com')
        self.assertEqual(self.professor.username, 'ana.nova@example.com')
        self.assertEqual(mail.outbox[-1].to, ['prof_a@example.com'])  # aviso para o endereço antigo
        self.client.post(reverse('logout'))
        self.assertTrue(self.client.login(username='ana.nova@example.com', password=SENHA))

    def test_codigo_errado_nao_troca_email(self):
        self.client.post(reverse('perfil'), {'acao': 'dados', 'nome': 'Ana', 'email': 'nova@example.com'})
        self.client.post(reverse('confirmar_troca_email'), {'codigo': '000000'})
        self.client.post(reverse('confirmar_troca_email'), {'acao': 'cancelar'})
        self.professor.refresh_from_db()
        self.assertEqual(self.professor.email, 'prof_a@example.com')

    def test_email_de_outra_conta_e_recusado(self):
        resposta = self.client.post(reverse('perfil'), {'acao': 'dados', 'nome': 'Ana', 'email': 'prof_b@example.com'})
        self.assertIn('email', resposta.context['form'].errors)

    def test_admin_ve_e_mantem_o_usuario(self):
        self.entrar(self.admin)
        self.assertContains(self.client.get(reverse('perfil')), '<dt>Usuário</dt>')
        self.client.post(reverse('perfil'), {'acao': 'dados', 'nome': 'Admin Geral', 'email': 'novo-admin@example.com'})
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.username, 'admin')

    def test_troca_senha_mantem_sessao(self):
        nova = 'NovaSenha#2026'
        resposta = self.client.post(reverse('perfil'), {
            'acao': 'senha', 'old_password': SENHA, 'new_password1': nova, 'new_password2': nova,
        })
        self.assertRedirects(resposta, reverse('perfil'))
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)
        self.professor.refresh_from_db()
        self.assertTrue(self.professor.check_password(nova))


class SenhaNoPerfilTests(BaseTestCase):
    def test_perfil_mostra_botao_e_a_janela_fechada(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('perfil'))
        self.assertContains(resposta, 'data-abrir-modal="modal-senha"')
        self.assertContains(resposta, 'class="modal" id="modal-senha"')

    def test_senha_errada_volta_com_a_janela_aberta(self):
        self.client.force_login(self.professor)
        resposta = self.client.post(reverse('perfil'), {'acao': 'senha', 'old_password': 'errada',
                                                        'new_password1': 'Nova-senha-123', 'new_password2': 'Nova-senha-123'})
        self.assertContains(resposta, 'class="modal aberto" id="modal-senha"')
