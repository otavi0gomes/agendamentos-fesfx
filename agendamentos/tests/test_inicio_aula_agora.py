"""Início: aviso das aulas acontecendo agora (todas para a coordenação; as próprias para o professor)"""
from datetime import datetime, time
from unittest import mock

from django.urls import reverse
from django.utils import timezone

from .base import BaseTestCase

AVISO = 'class="cartao aula-agora'  # com ou sem aula-agora-todas


class AulaAgoraNoInicioTests(BaseTestCase):
    def inicio(self, hora, usuario=None):
        self.entrar(usuario or self.professor)
        momento = timezone.make_aware(datetime.combine(self.hoje, hora))
        with mock.patch('django.utils.timezone.now', return_value=momento):
            return self.client.get(reverse('home'))

    def test_professor_ve_a_propria_aula_sem_botao_de_uso(self):
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, aula='Robótica')
        resposta = self.inicio(time(7, 20))
        self.assertContains(resposta, AVISO)
        self.assertContains(resposta, 'Sua aula agora')
        self.assertContains(resposta, 'termina em 30 min')
        aviso = resposta.content.decode().split(AVISO, 1)[1].split('</section>', 1)[0]
        self.assertNotIn('/uso/', aviso)  # só aviso: sem botão de uso
        self.assertNotIn('Estou aqui', aviso)

    def test_coordenacao_ve_todas_as_aulas_de_agora(self):
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, ambiente=self.lab, aula='Robótica')
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, ambiente=self.sala, aula='Física',
                               usuario=self.outro_professor, professor='Bruno')
        resposta = self.inicio(time(7, 20), self.coordenador)
        self.assertContains(resposta, '2 aulas <span class="texto-largo">acontecendo </span>agora')  # no celular: "2 aulas agora"
        self.assertContains(resposta, 'Robótica')
        self.assertContains(resposta, 'Física · Bruno')
        # No celular, este aviso mostra só o título e o botão "Agenda" (a lista some pelo CSS)
        self.assertRegex(resposta.content.decode(), r'class="botao botao-pequeno aula-agora-agenda" href="/disponibilidade/" title="Ver na Agenda"><svg[^>]*>.*?</svg>Agenda</a>')
        self.assertContains(resposta, 'class="cartao aula-agora aula-agora-todas"')

    def test_aviso_do_professor_continua_com_a_aula_no_celular(self):
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, aula='Robótica')
        self.assertNotContains(self.inicio(time(7, 20)), 'aula-agora-todas')

    def test_professor_nao_ve_a_aula_do_colega(self):
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, usuario=self.outro_professor)
        self.assertNotContains(self.inicio(time(7, 20)), AVISO)

    def test_sem_aula_agora_o_inicio_fica_normal(self):
        self.criar_agendamento(data=self.hoje, horario=self.manha_1)
        self.assertNotContains(self.inicio(time(6, 50), self.coordenador), AVISO)  # antes de começar
        self.assertNotContains(self.inicio(time(7, 50), self.coordenador), AVISO)  # acabou às 07:50
