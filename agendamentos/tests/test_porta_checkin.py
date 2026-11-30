"""QR da porta: o check de uso ("Estou aqui") na hora da aula e os nomes dos ambientes presos na Agenda"""
from datetime import datetime, time
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from ..models import Agendamento, Configuracao
from .base import BaseTestCase


class CheckNaPortaTests(BaseTestCase):
    def as_(self, hora):
        """Relógio parado em hoje, na hora dada"""
        momento = timezone.make_aware(datetime.combine(self.hoje, hora))
        return mock.patch('django.utils.timezone.now', return_value=momento)

    def porta(self, hora, usuario=None):
        self.entrar(usuario or self.professor)
        with self.as_(hora):
            return self.client.get(reverse('porta_ambiente', args=[self.lab.codigo]))

    def reserva_das_7(self, **campos):
        return self.criar_agendamento(data=self.hoje, horario=self.manha_1, ambiente=self.lab, **campos)

    def test_durante_a_aula_mostra_o_check(self):
        reserva = self.reserva_das_7()
        resposta = self.porta(time(7, 10))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'Sua aula agora')
        self.assertContains(resposta, 'Estou aqui (Usei)')
        self.assertContains(resposta, reverse('marcar_uso', args=[reserva.pk]))
        # Abrir a página não marca nada sozinho
        reserva.refresh_from_db()
        self.assertEqual(reserva.uso, '')

    def test_o_toque_marca_usei_e_a_porta_mostra_confirmado(self):
        reserva = self.reserva_das_7()
        self.entrar(self.professor)
        porta = reverse('porta_ambiente', args=[self.lab.codigo])
        with self.as_(time(7, 10)):
            resposta = self.client.post(reverse('marcar_uso', args=[reserva.pk]), {'uso': 'USOU', 'voltar': porta})
            self.assertRedirects(resposta, porta, fetch_redirect_response=False)
            pagina = self.client.get(porta)
        reserva.refresh_from_db()
        self.assertEqual(reserva.uso, Agendamento.USOU)
        self.assertContains(pagina, 'Uso confirmado')
        self.assertNotContains(pagina, 'Estou aqui (Usei)')

    def test_nao_usei_pode_virar_usei_pela_porta(self):
        self.reserva_das_7(uso=Agendamento.NAO_USOU)
        resposta = self.porta(time(7, 30))
        self.assertContains(resposta, 'Estou aqui (Usei)')
        self.assertContains(resposta, 'troca para')

    def test_ate_15_minutos_antes_mostra_a_aula_sem_o_check(self):
        self.reserva_das_7()
        resposta = self.porta(time(6, 50))
        self.assertContains(resposta, 'Sua aula daqui a pouco')
        self.assertContains(resposta, 'O check abre quando a aula começar')
        self.assertNotContains(resposta, 'Estou aqui (Usei)')

    def test_fora_do_horario_vai_para_a_agenda(self):
        self.reserva_das_7()
        agenda = f"{reverse('disponibilidade')}?ambiente={self.lab.pk}"
        self.assertRedirects(self.porta(time(6, 30)), agenda, fetch_redirect_response=False)  # meia hora antes
        self.assertRedirects(self.porta(time(7, 50)), agenda, fetch_redirect_response=False)  # a aula acabou

    def test_reserva_de_outra_pessoa_ou_de_outro_ambiente_nao_abre_o_check(self):
        self.reserva_das_7()
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, ambiente=self.sala, usuario=self.outro_professor)
        agenda = f"{reverse('disponibilidade')}?ambiente={self.lab.pk}"
        self.assertRedirects(self.porta(time(7, 10), self.outro_professor), agenda, fetch_redirect_response=False)
        self.assertRedirects(self.porta(time(7, 10), self.coordenador), agenda, fetch_redirect_response=False)

    def test_entrar_da_pagina_publica_volta_para_a_porta(self):
        from urllib.parse import quote
        Configuracao.objects.update_or_create(pk=1, defaults={'agenda_publica': True})
        resposta = self.client.get(reverse('agenda_publica') + f'?ambiente={self.lab.pk}')
        porta = reverse('porta_ambiente', args=[self.lab.codigo])
        self.assertContains(resposta, f"{reverse('login')}?next={quote(porta, safe='')}")


class NomesPresosNaAgendaTests(BaseTestCase):
    def test_cabecalho_da_grade_fica_preso_abaixo_do_topo(self):
        pasta = Path(settings.BASE_DIR) / 'agendamentos' / 'static' / 'agendamentos'
        css = (pasta / 'css' / 'app.css').read_text(encoding='utf-8')
        self.assertIn('.tabela-rolagem:has(> .disponibilidade) { overflow-x: clip; }', css)
        self.assertIn('.disponibilidade thead th { position: sticky; top: var(--altura-topo, 3.6rem);', css)
        js = (pasta / 'js' / 'base.js').read_text(encoding='utf-8')
        self.assertIn("setProperty('--altura-topo'", js)
