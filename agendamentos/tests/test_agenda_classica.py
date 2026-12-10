"""Agenda: visão clássica, como a planilha antiga (um ambiente, turnos em colunas, Prof./Turma/Aula)"""
from django.urls import reverse

from .base import BaseTestCase


class AgendaClassicaTests(BaseTestCase):
    def abrir(self, usuario, **parametros):
        self.client.force_login(usuario)
        return self.client.get(reverse('disponibilidade'), parametros, follow=True)

    def test_comeca_no_ambiente_padrao_e_fica_guardada(self):
        resposta = self.abrir(self.professor, visao='classica', data=self.daqui_5.isoformat())
        self.assertEqual(resposta.redirect_chain[-1][0].count(f'ambiente={self.lab.pk}'), 1)
        self.assertContains(resposta, 'class="agenda-classica"')
        self.assertContains(resposta, '<h2 class="classica-turno">Matutino</h2>')
        # Sem pedir de novo, continua na clássica
        self.assertContains(self.client.get(reverse('disponibilidade'), follow=True), 'class="agenda-classica"')
        self.assertNotContains(self.client.get(reverse('disponibilidade'), {'visao': 'grade'}), 'class="agenda-classica"')

    def test_livre_abre_a_reserva(self):
        resposta = self.abrir(self.professor, visao='classica', ambiente=self.lab.pk, data=self.daqui_5.isoformat())
        self.assertContains(resposta, f'data-reservar data-data="{self.daqui_5:%Y-%m-%d}" data-ambiente="{self.lab.pk}"')

    def test_coordenacao_ve_prof_turma_e_aula(self):
        self.criar_agendamento(data=self.daqui_5, horario=self.manha_1, aula='Robótica', usuario=self.outro_professor, professor='Bruno')
        resposta = self.abrir(self.coordenador, visao='classica', ambiente=self.lab.pk, data=self.daqui_5.isoformat())
        self.assertContains(resposta, '<dd>Bruno</dd>')
        self.assertRegex(resposta.content.decode(), r'<dd class="classica-campo" data-campo="aula"[^>]*>Robótica</dd>')

    def test_professor_ve_so_reservado_nas_dos_outros(self):
        self.criar_agendamento(data=self.daqui_5, horario=self.manha_1, aula='Robótica', usuario=self.outro_professor, professor='Bruno')
        resposta = self.abrir(self.professor, visao='classica', ambiente=self.lab.pk, data=self.daqui_5.isoformat())
        self.assertContains(resposta, '<dd>Reservado</dd>')
        self.assertNotContains(resposta, 'Robótica')

    def test_sem_comentario_aparecendo_na_pagina(self):
        resposta = self.abrir(self.professor, visao='classica', ambiente=self.lab.pk)
        self.assertNotContains(resposta, '{#')

    def test_reserva_propria_marcada_nas_duas_visoes(self):
        self.criar_agendamento(data=self.daqui_5, horario=self.manha_1)
        resposta = self.abrir(self.professor, visao='classica', ambiente=self.lab.pk, data=self.daqui_5.isoformat())
        self.assertContains(resposta, 'classica-ocupado classica-minha')
        resposta = self.client.get(reverse('disponibilidade'), {'visao': 'grade', 'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, 'celula-minha')

    def test_reserva_propria_diz_voce(self):
        self.criar_agendamento(data=self.daqui_5, horario=self.manha_1)
        resposta = self.abrir(self.professor, visao='classica', ambiente=self.lab.pk, data=self.daqui_5.isoformat())
        self.assertContains(resposta, 'Ocupado · você')
        self.assertNotContains(resposta, '· sua')
        resposta = self.client.get(reverse('disponibilidade'), {'visao': 'grade', 'data': self.daqui_5.isoformat()})
        self.assertNotContains(resposta, 'Sua reserva')

    def test_grade_mostra_a_aula_junto_da_turma(self):
        self.criar_agendamento(data=self.daqui_5, horario=self.manha_1, aula='Robótica', usuario=self.outro_professor, professor='Bruno')
        self.client.force_login(self.coordenador)
        resposta = self.client.get(reverse('disponibilidade'), {'visao': 'grade', 'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, '<span class="celula-aula">· Robótica</span>')
        self.client.force_login(self.professor)  # o professor vê só "Reservado" nas dos colegas
        resposta = self.client.get(reverse('disponibilidade'), {'visao': 'grade', 'data': self.daqui_5.isoformat()})
        self.assertNotContains(resposta, 'Robótica')
