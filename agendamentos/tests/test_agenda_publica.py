from datetime import timedelta
from urllib.parse import parse_qs, urlparse

from django.test import override_settings
from django.urls import reverse

from ..models import Configuracao
from .base import BaseTestCase


class AgendaPublicaTest(BaseTestCase):
    def url(self, **params):
        params.setdefault('data', self.daqui_5.isoformat())
        return reverse('agenda_publica'), params

    def test_abre_sem_login_e_mostra_livre_e_ocupado(self):
        self.criar_agendamento(horario=self.manha_1)
        url, params = self.url()
        resposta = self.client.get(url, params)
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'Horários dos ambientes')
        self.assertContains(resposta, 'Ocupado')
        self.assertContains(resposta, '>Livre</a>')
        self.assertContains(resposta, '<meta name="robots" content="noindex, nofollow">')

    def test_nao_mostra_nada_da_reserva(self):
        self.criar_agendamento(usuario=self.outro_professor, professor='Bruno Secreto',
                               turma='TURMA-SECRETA', aula='Aula secreta')
        url, params = self.url()
        resposta = self.client.get(url, params)
        for texto in ('Bruno Secreto', 'TURMA-SECRETA', 'Aula secreta', 'bruno', 'prof_b'):
            self.assertNotContains(resposta, texto)
        # Nem no contexto: a grade pública não carrega a reserva
        for linha in resposta.context['linhas']:
            for celula in linha['celulas']:
                self.assertIsNone(celula['agendamento'])

    def test_livre_leva_ao_login_e_volta_para_a_agenda_no_horario(self):
        url, params = self.url(ambiente=self.sala.pk)
        resposta = self.client.get(url, params)
        celula = resposta.context['linhas'][0]['celulas'][0]
        destino = parse_qs(urlparse(celula['entrar']).query)['next'][0]
        self.assertTrue(celula['entrar'].startswith(reverse('login')))
        self.assertEqual(urlparse(destino).path, reverse('disponibilidade'))
        consulta = parse_qs(urlparse(destino).query)
        self.assertEqual(consulta['data'], [self.daqui_5.isoformat()])
        self.assertEqual(consulta['ambiente'], [str(self.sala.pk)])
        self.assertEqual(consulta['horario'], [str(self.manha_1.pk)])
        # Quem já entrou vai para a Agenda completa
        self.entrar(self.professor)
        resposta = self.client.get(url, params)
        self.assertRedirects(resposta, f"{reverse('disponibilidade')}?data={self.daqui_5.isoformat()}&ambiente={self.sala.pk}")

    def test_nao_mostra_passado_nem_longe_demais(self):
        resposta = self.client.get(reverse('agenda_publica'), {'data': (self.hoje - timedelta(days=10)).isoformat()})
        self.assertEqual(resposta.context['data'], self.hoje)
        self.assertFalse(resposta.context['pode_voltar'])
        resposta = self.client.get(reverse('agenda_publica'), {'data': (self.hoje + timedelta(days=400)).isoformat()})
        self.assertEqual(resposta.context['data'], self.hoje + timedelta(days=120))
        self.assertFalse(resposta.context['pode_avancar'])

    def test_domingo_aparece_fechado(self):
        domingo = self.hoje + timedelta(days=(6 - self.hoje.weekday()) % 7 or 7)
        resposta = self.client.get(reverse('agenda_publica'), {'data': domingo.isoformat()})
        self.assertContains(resposta, 'A escola está fechada aos domingos.')
        self.assertNotContains(resposta, '>Livre</a>')

    def test_pode_ser_desligada(self):
        with override_settings(AGENDA_PUBLICA=False):
            self.assertEqual(self.client.get(reverse('agenda_publica')).status_code, 404)
            self.assertNotContains(self.client.get(reverse('login')), reverse('agenda_publica'))
        Configuracao(agenda_publica=False).save()
        self.assertEqual(self.client.get(reverse('agenda_publica')).status_code, 404)
        Configuracao.objects.update(agenda_publica=True)

    def test_link_na_tela_de_login(self):
        resposta = self.client.get(reverse('login'))
        self.assertContains(resposta, 'Ver horários')
        self.assertContains(resposta, f'class="botao botao-secundario botao-largo botao-com-icone" href="{reverse("agenda_publica")}"')
        self.assertContains(resposta, '<svg class="icone"')

    def test_poucas_consultas(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as consultas:
            self.client.get(reverse('agenda_publica'))
        self.assertLessEqual(len(consultas), 10)

    def test_administrador_liga_e_desliga_em_configuracoes(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('configuracoes'))
        self.assertContains(resposta, 'Mostrar os horários sem login')
        self.client.post(reverse('configuracoes'), {
            'reserva_max_dias': 60, 'horario_bloqueia_ao_iniciar': 'on', 'dias_fechados': ['6'],
            'ambiente_padrao': '', 'cadastro_dominios': '',
        })
        self.assertFalse(Configuracao.objects.get().agenda_publica)  # desmarcado = desligada
        self.client.logout()
        self.assertEqual(self.client.get(reverse('agenda_publica')).status_code, 404)


class AgendaPublicaNoCelularTest(BaseTestCase):
    """Visão do celular: um cartão por ambiente com os horários livres em botões"""

    def _cartao(self, resposta, ambiente):
        return next(c for c in resposta.context['cartoes'] if c['ambiente'] == ambiente)

    def test_um_cartao_por_ambiente_com_livres_e_contagem_de_ocupados(self):
        self.criar_agendamento(ambiente=self.lab, horario=self.manha_1, data=self.daqui_5)
        resposta = self.client.get(reverse('agenda_publica'), {'data': self.daqui_5.isoformat()})
        self.assertEqual(len(resposta.context['cartoes']), len(resposta.context['ambientes']))
        lab = self._cartao(resposta, self.lab)
        manha = next(t for t in lab['turnos'] if t['codigo'] == self.manha_1.turno)
        self.assertEqual(manha['ocupados'], 1)
        self.assertNotIn(self.manha_1, [livre['horario'] for livre in manha['livres']])
        self.assertIn(self.manha_2, [livre['horario'] for livre in manha['livres']])
        sala = self._cartao(resposta, self.sala)
        self.assertGreater(sala['livres'], lab['livres'])
        self.assertContains(resposta, 'class="publico-cartoes"')
        self.assertContains(resposta, '1 ocupado')

    def test_botao_do_cartao_leva_ao_login_no_horario(self):
        resposta = self.client.get(reverse('agenda_publica'), {'data': self.daqui_5.isoformat()})
        livre = self._cartao(resposta, self.sala)['turnos'][0]['livres'][0]
        destino = parse_qs(urlparse(livre['entrar']).query)['next'][0]
        consulta = parse_qs(urlparse(destino).query)
        self.assertEqual(consulta['ambiente'], [str(self.sala.pk)])
        self.assertEqual(consulta['horario'], [str(livre['horario'].pk)])
        self.assertContains(resposta, f'href="{livre["entrar"]}"'.replace('&', '&amp;'))

    def test_cartao_nao_mostra_nada_da_reserva(self):
        self.criar_agendamento(usuario=self.outro_professor, professor='Bruno Secreto', turma='TURMA-SECRETA',
                               aula='Aula secreta', data=self.daqui_5)
        resposta = self.client.get(reverse('agenda_publica'), {'data': self.daqui_5.isoformat()})
        html = resposta.content.decode()
        inicio = html.index('class="publico-cartoes"')
        trecho = html[inicio:html.index('class="cartao publico-tabela"')]
        for texto in ('Bruno Secreto', 'TURMA-SECRETA', 'Aula secreta'):
            self.assertNotIn(texto, trecho)

    def test_horarios_que_ja_passaram_nao_aparecem_hoje(self):
        # O relógio dos testes está numa quarta às 06:30: nada passou ainda; às 13:30, a manhã inteira já passou
        from unittest import mock
        from datetime import datetime
        from django.utils import timezone
        meio_dia = timezone.make_aware(datetime.combine(self.hoje, self.tarde_1.inicio)) + timedelta(minutes=30)
        with mock.patch('django.utils.timezone.now', return_value=meio_dia):
            resposta = self.client.get(reverse('agenda_publica'))
        if resposta.context['fechado']:
            self.skipTest('hoje a escola está fechada')
        for cartao in resposta.context['cartoes']:
            self.assertNotIn(self.manha_1.turno, [t['codigo'] for t in cartao['turnos']])

    def test_setas_do_dia_respondem_ao_deslizar_do_dedo(self):
        resposta = self.client.get(reverse('agenda_publica'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, 'data-deslizar="anterior"')
        self.assertContains(resposta, 'data-deslizar="proximo"')
        self.assertContains(resposta, 'escolha um horário livre')
