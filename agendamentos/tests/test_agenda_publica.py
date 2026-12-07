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
        """Como em produção (Configurações guardadas em memória), com o cache vazio (o caso mais pesado)
        e com ele cheio (os 30 s seguintes)"""
        from django.core.cache import cache
        from django.db import connection
        from django.test import override_settings
        from django.test.utils import CaptureQueriesContext
        from .. import config
        with override_settings(CONFIG_SEGUNDOS_EM_MEMORIA=30):
            config._memoria['expira'] = 0  # começa sem nada guardado
            cache.clear()
            with CaptureQueriesContext(connection) as frio:
                self.client.get(reverse('agenda_publica'))
            with CaptureQueriesContext(connection) as quente:
                self.client.get(reverse('agenda_publica'))
            config._memoria['expira'] = 0
        self.assertLessEqual(len(frio), 15, [c['sql'][:90] for c in frio.captured_queries])
        self.assertLessEqual(len(quente), 10)

    def test_administrador_liga_e_desliga_em_configuracoes(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('configuracoes'))
        self.assertContains(resposta, 'Mostrar os horários sem login')
        self.client.post(reverse('configuracoes'), {
            'reserva_max_dias': 60, 'horario_bloqueia_ao_iniciar': 'on', 'dias_fechados': ['6'],
            'ambiente_padrao': '',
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


class AgendaPublicaAtalhosDoCelularTest(BaseTestCase):
    """Dias em botões com contagem, próximo livre, turnos, partes que se atualizam e a contagem guardada"""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    def _get(self, **params):
        params.setdefault('data', self.daqui_5.isoformat())
        return self.client.get(reverse('agenda_publica'), params)

    def test_faixa_de_dias_com_quantos_livres(self):
        from ..config import horarios_em_uso
        from ..models import Ambiente
        self.criar_agendamento(ambiente=self.lab, horario=self.manha_1, data=self.daqui_5)
        resposta = self._get()
        faixa = resposta.context['faixa_dias']
        self.assertEqual(faixa[0]['data'], self.hoje)
        self.assertTrue(faixa[0]['hoje'])
        dia = next(d for d in faixa if d['data'] == self.daqui_5)
        self.assertTrue(dia['escolhido'])
        total = Ambiente.objects.filter(ativo=True).count() * len(list(horarios_em_uso()))
        self.assertEqual(dia['livres'], total - 1)
        self.assertContains(resposta, 'aria-current="date"')

    def test_dias_fechados_nao_aparecem_na_faixa(self):
        from ..models import DiaSemAula
        feriado = self.amanha
        DiaSemAula.objects.create(data=feriado, descricao='Feriado')
        faixa = self._get().context['faixa_dias']
        self.assertEqual(len(faixa), 14)
        self.assertFalse([d for d in faixa if d['fechado']])
        self.assertNotIn(feriado, [d['data'] for d in faixa])
        self.assertNotIn(6, [d['data'].weekday() for d in faixa if not d['hoje']])  # domingo
        # O dia escolhido aparece mesmo fechado, para a pessoa saber onde está
        faixa = self._get(data=feriado.isoformat()).context['faixa_dias']
        escolhido = next(d for d in faixa if d['escolhido'])
        self.assertEqual((escolhido['data'], escolhido['fechado']), (feriado, True))

    def test_contagem_respeita_o_ambiente_escolhido_e_o_bloqueio(self):
        from ..config import horarios_em_uso
        from ..models import DiaSemAula
        DiaSemAula.objects.create(data=self.daqui_5, descricao='Manutenção', ambiente=self.lab)
        resposta = self._get(ambiente=self.lab.pk)
        dia = next(d for d in resposta.context['faixa_dias'] if d['data'] == self.daqui_5)
        self.assertEqual(dia['livres'], 0)
        resposta = self._get(ambiente=self.sala.pk)
        dia = next(d for d in resposta.context['faixa_dias'] if d['data'] == self.daqui_5)
        self.assertEqual(dia['livres'], len(list(horarios_em_uso())))

    def test_data_longe_comeca_a_faixa_tres_dias_antes(self):
        from datetime import timedelta
        longe = self.hoje + timedelta(days=40)
        faixa = self._get(data=longe.isoformat()).context['faixa_dias']
        self.assertGreaterEqual(faixa[0]['data'], longe - timedelta(days=3))
        self.assertLessEqual(faixa[0]['data'], longe)
        self.assertIn(longe, [d['data'] for d in faixa])
        self.assertEqual(len(faixa), 14)

    def test_contagem_fica_guardada_30_segundos(self):
        from datetime import timedelta
        from ..models import Ambiente
        from ..views.publico import _faixa_de_dias
        self._get()
        ambientes = list(Ambiente.objects.filter(ativo=True))
        # Segunda visita: a contagem vem guardada, sem consultar o banco
        with self.assertNumQueries(0):
            _faixa_de_dias(self.daqui_5, self.hoje, self.hoje + timedelta(days=120), ambientes)

    def test_proximo_livre_e_o_mais_cedo(self):
        self.criar_agendamento(ambiente=self.anfiteatro, horario=self.manha_1, data=self.daqui_5)
        self.criar_agendamento(ambiente=self.lab, horario=self.manha_1, data=self.daqui_5)
        self.criar_agendamento(ambiente=self.sala, horario=self.manha_1, data=self.daqui_5)
        resposta = self._get()
        proximo = resposta.context['proximo_livre']
        self.assertEqual(proximo['horario'], self.manha_2)
        self.assertContains(resposta, 'Primeiro horário livre')
        self.assertTrue(proximo['entrar'].startswith(reverse('login')))

    def test_turnos_do_dia_e_partes_que_se_atualizam(self):
        resposta = self._get()
        codigos = [codigo for codigo, _ in resposta.context['turnos_do_dia']]
        self.assertEqual(codigos[0], self.manha_1.turno)
        self.assertEqual(len(codigos), len(set(codigos)))
        for parte in ('faixa', 'cartoes', 'tabela'):
            self.assertContains(resposta, f'data-atualizar-parte="{parte}"')
        self.assertContains(resposta, 'data-filtro-turno=""')
        self.assertContains(resposta, 'data-compartilhar')
        self.assertContains(resposta, 'js/publico.js')


class VitrineDoLoginTest(BaseTestCase):
    """Página de entrar: no computador, quantos horários livres hoje; no celular, os próximos livres"""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    def test_mostra_os_livres_de_hoje(self):
        from ..config import horarios_em_uso
        from ..models import Ambiente
        # Relógio dos testes: quarta-feira, 06:30 (nenhum horário começou)
        total = Ambiente.objects.filter(ativo=True).count() * horarios_em_uso().count()
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, ambiente=self.lab)
        html = self.client.get(reverse('login')).content.decode()
        self.assertIn('acesso-lateral', html)
        self.assertIn(f'<strong>{total - 1}</strong>', html)
        self.assertIn('horários livres hoje', html)
        self.assertIn('Livre hoje', html)
        self.assertEqual(html.count('<li><span>'), 3)  # os três próximos
        self.assertIn('07:00', html)

    def test_sem_a_pagina_publica_nao_mostra_os_horarios(self):
        with override_settings(AGENDA_PUBLICA=False):
            html = self.client.get(reverse('login')).content.decode()
        self.assertNotIn('horários livres hoje', html)
        self.assertNotIn('Livre hoje', html)
        self.assertIn('name="username"', html)  # o formulário continua
