from datetime import timedelta

from django.test import override_settings
from django.urls import reverse

from ..config import regras
from ..dias import esta_fechado, proximo_dia_aberto
from ..forms import AgendamentoForm, RegistroForm
from ..models import Configuracao
from .base import BaseTestCase


def dados(**campos):
    base = {'reserva_max_dias': 60, 'horario_bloqueia_ao_iniciar': 'on', 'dias_fechados': ['6'],
            'ambiente_padrao': '', 'cadastro_dominios': ''}
    base.update(campos)
    return base


class TelaConfiguracoesTest(BaseTestCase):
    def setUp(self):
        self.entrar(self.admin)

    def test_so_o_administrador_entra(self):
        self.assertEqual(self.client.get(reverse('configuracoes')).status_code, 200)
        for usuario in (self.coordenador, self.professor):
            self.entrar(usuario)
            self.assertEqual(self.client.get(reverse('configuracoes')).status_code, 403)

    @override_settings(RESERVA_MAX_DIAS=45, DIAS_FECHADOS=[5, 6])
    def test_sem_salvar_mostra_os_valores_do_env(self):
        resposta = self.client.get(reverse('configuracoes'))
        self.assertContains(resposta, 'vêm do arquivo .env')
        form = resposta.context['form']
        self.assertEqual(form['reserva_max_dias'].value(), 45)
        self.assertEqual(form.initial['dias_fechados'], [5, 6])
        self.assertFalse(Configuracao.objects.exists())

    def test_salvar_muda_as_regras_na_hora(self):
        resposta = self.client.post(reverse('configuracoes'), dados(
            reserva_max_dias=10, horario_bloqueia_ao_iniciar='', dias_fechados=['5', '6'],
            ambiente_padrao=self.sala.pk, cadastro_dominios='@CSFX.com.br, escola.org',
        ), follow=True)
        self.assertContains(resposta, 'Configurações salvas')
        r = regras()
        self.assertEqual(r.reserva_max_dias, 10)
        self.assertFalse(r.horario_bloqueia_ao_iniciar)
        self.assertEqual(r.dias_fechados, (5, 6))
        self.assertEqual(r.ambiente_padrao, 'SALA_INVER')
        self.assertEqual(r.cadastro_dominios, ('csfx.com.br', 'escola.org'))
        self.assertEqual(Configuracao.objects.get().atualizado_por, self.admin)
        self.assertContains(self.client.get(reverse('configuracoes')), 'Última alteração')

    def test_regras_salvas_valem_nas_telas(self):
        self.client.post(reverse('configuracoes'), dados(reserva_max_dias=10, dias_fechados=['5', '6'],
                                                         ambiente_padrao=self.sala.pk))
        sabado = proximo_dia_aberto(self.hoje + timedelta(days=1))
        while sabado.weekday() != 5:
            sabado += timedelta(days=1)
        self.assertTrue(esta_fechado(sabado))
        # Professor: limite de 10 dias e o ambiente padrão novo
        form = AgendamentoForm(usuario=self.outro_professor)
        self.assertEqual(form.fields['data'].widget.attrs['max'], (self.hoje + timedelta(days=10)).isoformat())
        self.assertEqual(form['ambiente'].value(), self.sala.pk)
        longe = self.dados_formulario(data=(self.hoje + timedelta(days=20)).isoformat())
        self.assertIn('10 dias à frente', AgendamentoForm(data=longe, usuario=self.professor).errors['data'][0])
        # Cadastro restrito aos domínios
        self.client.post(reverse('configuracoes'), dados(cadastro_dominios='csfx.com.br'))
        form = RegistroForm(data={'nome': 'X', 'sobrenome': 'Y', 'email': 'x@gmail.com', 'password1': 'Senha#Forte1', 'password2': 'Senha#Forte1'})
        self.assertIn('email', form.errors)

    def test_zero_dias_e_sem_limite(self):
        self.client.post(reverse('configuracoes'), dados(reserva_max_dias=0))
        longe = self.dados_formulario(data=proximo_dia_aberto(self.hoje + timedelta(days=200)).isoformat())
        form = AgendamentoForm(data=longe, usuario=self.professor)
        self.assertNotIn('data', form.errors)

    def test_valores_invalidos_sao_recusados(self):
        resposta = self.client.post(reverse('configuracoes'), dados(dias_fechados=[str(d) for d in range(7)]))
        self.assertIn('dias_fechados', resposta.context['form'].errors)
        resposta = self.client.post(reverse('configuracoes'), dados(cadastro_dominios='gmail'))
        self.assertIn('cadastro_dominios', resposta.context['form'].errors)
        self.assertFalse(Configuracao.objects.exists())

    def test_link_no_menu_so_do_administrador(self):
        self.assertContains(self.client.get(reverse('home')), reverse('configuracoes'))
        self.entrar(self.coordenador)
        self.assertNotContains(self.client.get(reverse('home')), reverse('configuracoes'))


class MemoriaDasConfiguracoesTest(BaseTestCase):
    @override_settings(CONFIG_SEGUNDOS_EM_MEMORIA=30)
    def test_fica_em_memoria_e_salvar_limpa(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from ..config import esquecer
        esquecer()
        regras()
        with CaptureQueriesContext(connection) as consultas:
            for _ in range(5):
                regras()
        self.assertEqual(len(consultas), 0)  # já estava em memória
        Configuracao(reserva_max_dias=7).save()
        self.assertEqual(regras().reserva_max_dias, 7)  # salvar limpou a memória
        esquecer()
