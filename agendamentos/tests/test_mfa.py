import re
from datetime import timedelta

from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from ..models import CodigoVerificacao
from ..services import mfa
from .base import SENHA, BaseTestCase


def codigo_do_ultimo_email():
    return re.search(r'\b(\d{6})\b', mail.outbox[-1].body).group(1)


class MfaTest(BaseTestCase):
    def setUp(self):
        cache.clear()

    def senha(self, login='prof_a@example.com', senha=SENHA, proximo=''):
        url = reverse('login') + (f'?next={proximo}' if proximo else '')
        return self.client.post(url, {'username': login, 'password': senha})

    def codigo(self, codigo, **extra):
        return self.client.post(reverse('verificar_codigo'), {'codigo': codigo, **extra})

    def logado(self):
        return '_auth_user_id' in self.client.session

    # ----- Primeira etapa -----

    def test_senha_certa_pede_codigo_e_nao_entra(self):
        resposta = self.senha()
        self.assertRedirects(resposta, reverse('verificar_codigo'))
        self.assertFalse(self.logado())
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['prof_a@example.com'])
        self.assertEqual(self.client.get(reverse('home')).status_code, 302)

        tela = self.client.get(reverse('verificar_codigo'))
        self.assertContains(tela, 'pr****@example.com')
        self.assertContains(tela, 'Confiar neste navegador por 30 dias')

    def test_senha_errada_nao_envia_codigo(self):
        self.senha(senha='errada')
        self.assertEqual(len(mail.outbox), 0)

    def test_codigo_nao_e_guardado_em_texto(self):
        self.senha()
        codigo = codigo_do_ultimo_email()
        registro = CodigoVerificacao.objects.get(usuario=self.professor)
        self.assertNotEqual(registro.codigo_hash, codigo)
        self.assertNotIn(codigo, registro.codigo_hash)

    # ----- Segunda etapa -----

    def test_codigo_certo_entra_e_respeita_next(self):
        self.senha(proximo='/historico/')
        resposta = self.codigo(codigo_do_ultimo_email())
        self.assertRedirects(resposta, reverse('historico'))
        self.assertTrue(self.logado())
        self.assertNotIn('mfa_pendente', self.client.session)

    def test_codigo_com_espacos_e_aceito(self):
        self.senha()
        codigo = codigo_do_ultimo_email()
        self.codigo(f' {codigo[:3]} {codigo[3:]} ')
        self.assertTrue(self.logado())

    def test_codigo_so_vale_uma_vez(self):
        self.senha()
        codigo = codigo_do_ultimo_email()
        self.codigo(codigo)
        self.client.post(reverse('logout'))
        self.senha(senha='errada')
        self.assertRedirects(self.codigo(codigo), reverse('login'))
        self.assertFalse(self.logado())

    def test_codigo_errado_mostra_tentativas_e_bloqueia(self):
        self.senha()
        certo = codigo_do_ultimo_email()
        errado = '000000' if certo != '000000' else '111111'
        resposta = self.codigo(errado)
        self.assertContains(resposta, 'Você ainda tem 4 tentativas')
        for _ in range(4):
            self.codigo(errado)
        resposta = self.codigo(certo)
        self.assertFalse(self.logado())
        self.assertContains(resposta, 'Muitas tentativas')

    def test_codigo_expirado(self):
        self.senha()
        CodigoVerificacao.objects.update(expira_em=timezone.now() - timedelta(seconds=1))
        resposta = self.codigo(codigo_do_ultimo_email())
        self.assertFalse(self.logado())
        self.assertContains(resposta, 'expirou')

    def test_tela_do_codigo_sem_senha_volta_ao_login(self):
        self.assertRedirects(self.client.get(reverse('verificar_codigo')), reverse('login'))
        self.assertRedirects(self.codigo('123456'), reverse('login'))

    def test_etapa_do_codigo_expira_em_30_minutos(self):
        self.senha()
        sessao = self.client.session
        sessao['mfa_pendente']['inicio'] = (timezone.now() - timedelta(minutes=31)).isoformat()
        sessao.save()
        self.assertRedirects(self.codigo(codigo_do_ultimo_email()), reverse('login'))
        self.assertFalse(self.logado())

    def test_voltar_para_o_login_cancela(self):
        self.senha()
        self.client.post(reverse('cancelar_verificacao'))
        self.assertRedirects(self.codigo(codigo_do_ultimo_email()), reverse('login'))

    # ----- Reenvio -----

    def test_reenvio_respeita_espera(self):
        self.senha()
        resposta = self.client.post(reverse('reenviar_codigo'), follow=True)
        self.assertContains(resposta, 'Aguarde')
        self.assertEqual(len(mail.outbox), 1)

    @override_settings(MFA_REENVIO_SEGUNDOS=0)
    def test_reenvio_invalida_codigo_anterior(self):
        self.senha()
        antigo = codigo_do_ultimo_email()
        self.client.post(reverse('reenviar_codigo'))
        self.assertEqual(len(mail.outbox), 2)
        novo = codigo_do_ultimo_email()
        if antigo != novo:
            self.codigo(antigo)
            self.assertFalse(self.logado())
        self.codigo(novo)
        self.assertTrue(self.logado())

    @override_settings(MFA_REENVIO_SEGUNDOS=0, MFA_MAX_CODIGOS_POR_HORA=3)
    def test_limite_de_codigos_por_hora(self):
        self.senha()
        self.client.post(reverse('reenviar_codigo'))
        self.client.post(reverse('reenviar_codigo'))
        resposta = self.client.post(reverse('reenviar_codigo'), follow=True)
        self.assertEqual(len(mail.outbox), 3)
        self.assertContains(resposta, 'Muitos códigos')

    # ----- Navegador confiável -----

    def test_confiar_no_navegador_pula_o_codigo(self):
        self.senha()
        resposta = self.codigo(codigo_do_ultimo_email(), confiar='1')
        self.assertIn(mfa.COOKIE_CONFIAVEL, resposta.cookies)
        self.assertTrue(resposta.cookies[mfa.COOKIE_CONFIAVEL]['httponly'])
        self.client.post(reverse('logout'))

        resposta = self.senha()
        self.assertRedirects(resposta, reverse('home'))
        self.assertTrue(self.logado())
        self.assertEqual(len(mail.outbox), 1)

    def test_sem_marcar_confiar_pede_codigo_de_novo(self):
        self.senha()
        self.codigo(codigo_do_ultimo_email())
        self.client.post(reverse('logout'))
        self.assertRedirects(self.senha(), reverse('verificar_codigo'))

    def test_trocar_senha_cancela_confianca(self):
        self.senha()
        self.codigo(codigo_do_ultimo_email(), confiar='1')
        self.client.post(reverse('logout'))
        self.professor.set_password('OutraSenha#2026')
        self.professor.save()
        self.assertRedirects(self.senha(senha='OutraSenha#2026'), reverse('verificar_codigo'))

    def test_confianca_e_por_usuario(self):
        self.senha()
        self.codigo(codigo_do_ultimo_email(), confiar='1')
        self.client.post(reverse('logout'))
        self.assertRedirects(self.senha('prof_b@example.com'), reverse('verificar_codigo'))

    # ----- Admin e configuração -----

    def test_login_do_admin_passa_pelo_codigo(self):
        resposta = self.client.get('/admin/login/?next=/admin/')
        self.assertRedirects(resposta, reverse('login') + '?next=%2Fadmin%2F', fetch_redirect_response=False)
        self.senha('admin', proximo='/admin/')
        self.assertFalse(self.logado())
        self.assertRedirects(self.codigo(codigo_do_ultimo_email()), '/admin/')

    @override_settings(MFA_ATIVO=False)
    def test_mfa_desligado_entra_direto(self):
        self.assertRedirects(self.senha(), reverse('home'))
        self.assertTrue(self.logado())
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.smtp.EmailBackend',
                       EMAIL_HOST='127.0.0.1', EMAIL_PORT=1, EMAIL_TIMEOUT=1)
    def test_falha_no_envio_mostra_aviso_em_vez_de_erro(self):
        with self.assertLogs('agendamentos.services.mfa', level='ERROR'):
            resposta = self.senha()
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(self.logado())
        self.assertContains(resposta, 'Não conseguimos enviar o código')
        self.assertFalse(CodigoVerificacao.objects.exists())

    def test_conta_sem_email_nao_entra(self):
        self.admin.email = ''
        self.admin.save()
        resposta = self.senha('admin')
        self.assertFalse(self.logado())
        self.assertContains(resposta, 'não tem e-mail cadastrado')

    def test_mascarar_email(self):
        self.assertEqual(mfa.mascarar_email('ana.souza@escola.com'), 'an*******@escola.com')
        self.assertEqual(mfa.mascarar_email('ab@x.com'), 'a*@x.com')
