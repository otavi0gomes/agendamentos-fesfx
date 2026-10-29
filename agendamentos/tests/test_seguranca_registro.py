"""Melhorias de segurança: planilha sem fórmulas, registro de segurança, backup com senha,
limite no "Esqueci minha senha" e cabeçalho de recursos do navegador"""
import csv
import io
from datetime import timedelta
from unittest import mock

from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from ..models import EventoSeguranca
from ..services import seguranca
from ..utils import celula_csv_segura
from .base import SENHA, BaseTestCase


class PlanilhaSemFormulasTests(BaseTestCase):
    def test_celula_que_parece_formula_vira_texto(self):
        for perigoso in ('=HYPERLINK("http://x")', '+1+1', '-2+3', '@SOMA(A1)', '\tx', '\rx'):
            self.assertEqual(celula_csv_segura(perigoso), "'" + perigoso)
        for normal in ('Matemática', '70', '29/10/2026', '', 'Aula 1 = revisão'):
            self.assertEqual(celula_csv_segura(normal), normal)
        self.assertEqual(celula_csv_segura(None), '')

    def test_exportar_csv_protege_a_aula(self):
        self.criar_agendamento(aula='=HYPERLINK("http://exemplo.invalid","clique")')
        self.entrar(self.professor)
        conteudo = self.client.get(reverse('exportar_csv')).content.decode('utf-8-sig')
        linhas = list(csv.reader(io.StringIO(conteudo), delimiter=';'))
        aulas = [linha[8] for linha in linhas[1:]]
        self.assertIn('\'=HYPERLINK("http://exemplo.invalid","clique")', aulas)


class RegistroDeSegurancaTests(BaseTestCase):
    def setUp(self):
        cache.clear()

    def _login(self, email, senha):
        return self.client.post(reverse('login'), {'username': email, 'password': senha})

    @override_settings(MFA_ATIVO=False)
    def test_entrada_e_senha_errada_ficam_registradas(self):
        self._login(self.professor.email, 'errada')
        self._login(self.professor.email, SENHA)
        falha = EventoSeguranca.objects.get(tipo=EventoSeguranca.FALHA)
        self.assertEqual(falha.alvo, self.professor.email)
        self.assertIsNone(falha.usuario)
        self.assertEqual(falha.ip, '127.0.0.1')
        entrada = EventoSeguranca.objects.get(tipo=EventoSeguranca.ENTRADA)
        self.assertEqual(entrada.usuario, self.professor)

    @override_settings(MFA_ATIVO=False, LOGIN_MAX_TENTATIVAS=2)
    def test_bloqueio_fica_registrado_uma_vez_so(self):
        for _ in range(5):
            self._login(self.professor.email, 'errada')
        self.assertEqual(EventoSeguranca.objects.filter(tipo=EventoSeguranca.BLOQUEIO).count(), 1)

    def test_ver_como_e_mudanca_de_conta_ficam_registrados(self):
        self.entrar(self.admin)
        self.client.post(reverse('ver_como', args=[self.professor.pk]))
        self.client.post(reverse('parar_ver_como'))
        evento = EventoSeguranca.objects.get(tipo=EventoSeguranca.VER_COMO)
        self.assertEqual((evento.usuario, evento.alvo), (self.admin, self.professor.email))
        self.client.post(reverse('reativar_usuario', args=[self.professor.pk]))
        self.assertTrue(EventoSeguranca.objects.filter(tipo=EventoSeguranca.CONTA, detalhe='Conta reativada').exists())

    def test_aba_seguranca_so_para_o_administrador(self):
        seguranca.registrar(None, EventoSeguranca.FALHA, alvo='alguem@exemplo.invalid')
        for usuario in (self.professor, self.coordenador):
            self.entrar(usuario)
            self.assertEqual(self.client.get(reverse('registro_seguranca')).status_code, 403)
        self.entrar(self.admin)
        resposta = self.client.get(reverse('registro_seguranca'))
        self.assertContains(resposta, 'alguem@exemplo.invalid')
        self.assertContains(resposta, 'Atenção:')
        filtrada = self.client.get(reverse('registro_seguranca'), {'tipo': EventoSeguranca.BACKUP})
        self.assertNotContains(filtrada, 'alguem@exemplo.invalid')
        self.assertContains(self.client.get(reverse('manutencao')), reverse('registro_seguranca'))

    def test_tarefa_diaria_apaga_o_que_passou_de_180_dias(self):
        velho = EventoSeguranca.objects.create(tipo=EventoSeguranca.FALHA, alvo='velho')
        EventoSeguranca.objects.filter(pk=velho.pk).update(quando=timezone.now() - timedelta(days=181))
        EventoSeguranca.objects.create(tipo=EventoSeguranca.FALHA, alvo='novo')
        self.assertEqual(seguranca.apagar_antigos(), 1)
        self.assertEqual(list(EventoSeguranca.objects.values_list('alvo', flat=True)), ['novo'])

    def test_falha_ao_gravar_nao_derruba_a_tela(self):
        with mock.patch.object(EventoSeguranca.objects, 'create', side_effect=RuntimeError('banco')):
            with self.assertLogs('agendamentos.services.seguranca', 'ERROR'):
                seguranca.registrar(None, EventoSeguranca.FALHA)


class BackupComSenhaTests(BaseTestCase):
    def setUp(self):
        cache.clear()
        self.entrar(self.admin)

    def test_sem_senha_ou_por_link_nao_baixa(self):
        self.assertRedirects(self.client.get(reverse('baixar_backup')), reverse('manutencao'))
        resposta = self.client.post(reverse('baixar_backup'), {'senha': 'errada'})
        self.assertRedirects(resposta, reverse('manutencao'))
        self.assertFalse(EventoSeguranca.objects.filter(tipo=EventoSeguranca.BACKUP).exists())
        self.assertTrue(EventoSeguranca.objects.filter(tipo=EventoSeguranca.FALHA, detalhe__contains='backup').exists())

    def test_com_a_senha_baixa_e_registra(self):
        resposta = self.client.post(reverse('baixar_backup'), {'senha': SENHA})
        self.assertIn('attachment', resposta['Content-Disposition'])
        self.assertTrue(EventoSeguranca.objects.filter(tipo=EventoSeguranca.BACKUP, usuario=self.admin).exists())

    def test_cinco_senhas_erradas_bloqueiam_por_15_minutos(self):
        for _ in range(5):
            self.client.post(reverse('baixar_backup'), {'senha': 'errada'})
        resposta = self.client.post(reverse('baixar_backup'), {'senha': SENHA})
        self.assertRedirects(resposta, reverse('manutencao'))
        self.assertFalse(EventoSeguranca.objects.filter(tipo=EventoSeguranca.BACKUP).exists())


class LimiteEsqueciSenhaTests(BaseTestCase):
    def setUp(self):
        cache.clear()

    def test_quarto_pedido_na_hora_nao_envia_mas_responde_igual(self):
        url = reverse('senha_recuperar')
        for _ in range(3):
            self.assertRedirects(self.client.post(url, {'email': self.professor.email}), reverse('senha_enviada'))
        self.assertEqual(len(mail.outbox), 3)
        self.assertRedirects(self.client.post(url, {'email': self.professor.email}), reverse('senha_enviada'))
        self.assertEqual(len(mail.outbox), 3)
        self.assertEqual(EventoSeguranca.objects.filter(tipo=EventoSeguranca.SENHA_PEDIDA).count(), 4)

    def test_limite_por_endereco_de_internet(self):
        url = reverse('senha_recuperar')
        for i in range(12):
            self.client.post(url, {'email': f'pessoa{i}@exemplo.invalid'})
        self.assertEqual(EventoSeguranca.objects.filter(detalhe__startswith='Limite').count(), 2)


class CabecalhoDeRecursosTests(BaseTestCase):
    def test_navegador_recusa_camera_microfone_e_localizacao(self):
        politica = self.client.get(reverse('login')).headers['Permissions-Policy']
        for recurso in ('camera=()', 'microphone=()', 'geolocation=()', 'payment=()'):
            self.assertIn(recurso, politica)
