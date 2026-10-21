"""Caminhos menos comuns do cadastro e da troca de e-mail (prazo vencido, falhas de envio, limites)"""

from datetime import timedelta
from unittest import mock

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from ..services import mfa
from ..views.cadastro import SESSAO_CADASTRO, SESSAO_TROCA
from .base import BaseTestCase
from .test_cadastro import SENHA_NOVA


def mensagens(resposta):
    return ' | '.join(str(m) for m in get_messages(resposta.wsgi_request))


class CadastroBordasTest(BaseTestCase):
    def setUp(self):
        cache.clear()

    def cadastrar(self, email='nova@example.com'):
        return self.client.post(reverse('registrar'), {
            'nome': 'Nova', 'sobrenome': 'Pessoa', 'email': email, 'password1': SENHA_NOVA, 'password2': SENHA_NOVA,
        }, follow=True)

    def vencer(self, chave):
        sessao = self.client.session
        sessao[chave]['inicio'] = (timezone.now() - timedelta(hours=2)).isoformat()
        sessao.save()

    def test_quem_ja_entrou_nao_ve_o_cadastro(self):
        self.entrar(self.professor)
        self.assertRedirects(self.client.get(reverse('registrar')), reverse('home'))

    def test_falha_no_envio_do_codigo_avisa(self):
        with mock.patch.object(mfa, 'enviar_codigo', side_effect=mfa.FalhaNoEnvio()):
            resposta = self.cadastrar()
        self.assertRedirects(resposta, reverse('confirmar_cadastro'))
        self.assertIn('Não conseguimos enviar o código', mensagens(resposta))

    def test_aviso_ao_dono_do_email_no_maximo_3_por_hora(self):
        for _ in range(5):
            self.client.session.flush()
            self.cadastrar(email='prof_a@example.com')
        avisos = [m for m in mail.outbox if 'Tentativa de cadastro' in m.subject]
        self.assertEqual(len(avisos), 3)

    def test_cadastro_pendente_vence_em_uma_hora(self):
        self.cadastrar()
        self.vencer(SESSAO_CADASTRO)
        resposta = self.client.get(reverse('confirmar_cadastro'))
        self.assertRedirects(resposta, reverse('registrar'))
        self.assertNotIn(SESSAO_CADASTRO, self.client.session)

    def test_reenviar_sem_cadastro_pendente(self):
        self.assertRedirects(self.client.post(reverse('reenviar_confirmacao')), reverse('registrar'))

    def test_reenviar_quando_o_email_ja_tinha_conta(self):
        self.cadastrar(email='prof_a@example.com')
        resposta = self.client.post(reverse('reenviar_confirmacao'), follow=True)
        self.assertIn('Enviamos um novo e-mail', mensagens(resposta))

    @override_settings(MFA_REENVIO_SEGUNDOS=0)
    def test_reenviar_codigo_e_seus_limites(self):
        self.cadastrar()
        resposta = self.client.post(reverse('reenviar_confirmacao'), follow=True)
        self.assertIn('Enviamos um novo código', mensagens(resposta))
        with mock.patch.object(mfa, 'enviar_codigo', side_effect=mfa.LimiteDeCodigos()):
            resposta = self.client.post(reverse('reenviar_confirmacao'), follow=True)
        self.assertIn('Muitos códigos', mensagens(resposta))
        with mock.patch.object(mfa, 'enviar_codigo', side_effect=mfa.FalhaNoEnvio()):
            resposta = self.client.post(reverse('reenviar_confirmacao'), follow=True)
        self.assertIn('Não conseguimos enviar o código', mensagens(resposta))

    def test_reenviar_cedo_demais_pede_para_esperar(self):
        self.cadastrar()
        resposta = self.client.post(reverse('reenviar_confirmacao'), follow=True)
        self.assertIn('Aguarde', mensagens(resposta))


class TrocaDeEmailBordasTest(BaseTestCase):
    def setUp(self):
        cache.clear()
        self.entrar(self.professor)

    def pedir_troca(self, email='ana.nova@example.com'):
        return self.client.post(reverse('perfil'), {'acao': 'dados', 'nome': 'Ana', 'email': email}, follow=True)

    def test_falha_ao_enviar_o_codigo_para_o_email_novo(self):
        with mock.patch.object(mfa, 'enviar_codigo', side_effect=mfa.FalhaNoEnvio()):
            resposta = self.pedir_troca()
        self.assertRedirects(resposta, reverse('perfil'))
        self.assertIn('Não conseguimos enviar', mensagens(resposta))
        self.assertNotIn(SESSAO_TROCA, self.client.session)

    def test_troca_pendente_vence(self):
        self.pedir_troca()
        sessao = self.client.session
        sessao[SESSAO_TROCA]['inicio'] = (timezone.now() - timedelta(hours=2)).isoformat()
        sessao.save()
        self.assertRedirects(self.client.get(reverse('confirmar_troca_email')), reverse('perfil'))

    @override_settings(MFA_REENVIO_SEGUNDOS=0)
    def test_reenviar_codigo_da_troca(self):
        self.pedir_troca()
        url = reverse('confirmar_troca_email')
        resposta = self.client.post(url, {'acao': 'reenviar'}, follow=True)
        self.assertIn('Enviamos um novo código', mensagens(resposta))
        self.assertEqual(mail.outbox[-1].to, ['ana.nova@example.com'])
        with mock.patch.object(mfa, 'enviar_codigo', side_effect=mfa.FalhaNoEnvio()):
            resposta = self.client.post(url, {'acao': 'reenviar'}, follow=True)
        self.assertIn('Não conseguimos enviar o código', mensagens(resposta))

    def test_reenviar_cedo_demais(self):
        self.pedir_troca()
        resposta = self.client.post(reverse('confirmar_troca_email'), {'acao': 'reenviar'}, follow=True)
        self.assertIn('Aguarde', mensagens(resposta))

    def test_email_ocupado_por_outra_conta_durante_a_troca(self):
        import re
        self.pedir_troca('disputado@example.com')
        codigo = re.search(r'\b(\d{6})\b', mail.outbox[-1].body).group(1)
        User.objects.create_user('disputado@example.com', 'disputado@example.com', 'x')
        resposta = self.client.post(reverse('confirmar_troca_email'), {'codigo': codigo}, follow=True)
        self.assertIn('passou a ser usado por outra conta', mensagens(resposta))
        self.professor.refresh_from_db()
        self.assertEqual(self.professor.email, 'prof_a@example.com')
