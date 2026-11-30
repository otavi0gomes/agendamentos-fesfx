"""Agenda clássica "como numa planilha": Turma e Aula preenchidas na própria célula (reserva_rapida)"""
from datetime import timedelta

from django.urls import reverse

from ..models import Agendamento, HistoricoReserva
from .base import BaseTestCase


class ReservaRapidaTests(BaseTestCase):
    def enviar(self, usuario=None, **campos):
        if usuario is not None:
            self.entrar(usuario)
        dados = {'data': self.daqui_5.isoformat(), 'ambiente': self.lab.pk, 'horario': self.manha_2.pk,
                 'turma': self.turma_ef2.pk, 'aula': 'Robótica'}
        dados.update(campos)
        return self.client.post(reverse('reserva_rapida'), dados, HTTP_X_REQUESTED_WITH='XMLHttpRequest')

    def test_grava_em_nome_de_quem_digita(self):
        resposta = self.enviar(self.professor)
        self.assertEqual(resposta.status_code, 200)
        j = resposta.json()
        self.assertTrue(j['ok'])
        reserva = Agendamento.objects.get(pk=j['id'])
        self.assertEqual((reserva.usuario, reserva.ambiente, reserva.horario, reserva.aula),
                         (self.professor, self.lab, self.manha_2, 'Robótica'))
        self.assertEqual(j['turma'], str(self.turma_ef2))
        self.assertEqual(j['editar'], reverse('editar_agendamento', args=[reserva.pk]))
        self.assertTrue(HistoricoReserva.objects.filter(agendamento=reserva, acao=HistoricoReserva.CRIADA).exists())

    def test_administrador_grava_em_nome_proprio(self):
        j = self.enviar(self.admin, para=self.professor.pk).json()
        self.assertTrue(j['ok'])
        self.assertEqual(Agendamento.objects.get(pk=j['id']).usuario, self.admin)

    def test_horario_ocupado_volta_o_motivo(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.lab, horario=self.manha_2, usuario=self.outro_professor)
        resposta = self.enviar(self.professor)
        self.assertIn(resposta.status_code, (400, 409))
        self.assertFalse(resposta.json()['ok'])
        self.assertTrue(resposta.json()['erro'])
        self.assertEqual(Agendamento.objects.filter(data=self.daqui_5, horario=self.manha_2, ambiente=self.lab).count(), 1)

    def test_sem_aula_ou_no_passado_nao_grava(self):
        self.assertEqual(self.enviar(self.professor, aula='').status_code, 400)
        ontem = self.hoje - timedelta(days=1)
        self.assertEqual(self.enviar(self.professor, data=ontem.isoformat()).status_code, 400)
        self.assertFalse(Agendamento.objects.exists())

    def test_turma_em_outro_ambiente_no_mesmo_horario_pede_a_janela(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.sala, horario=self.manha_2,
                               usuario=self.outro_professor, turma=self.turma_ef2)
        resposta = self.enviar(self.professor)
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('Livre', resposta.json()['erro'])

    def test_quem_nao_reserva_e_get_sao_recusados(self):
        self.assertEqual(self.enviar(self.sem_permissao).status_code, 403)
        self.entrar(self.professor)
        self.assertEqual(self.client.get(reverse('reserva_rapida')).status_code, 405)
        self.client.logout()
        self.assertEqual(self.enviar().status_code, 302)  # sem login, vai para o login


class CelulasDaClassicaTests(BaseTestCase):
    def classica(self, usuario):
        self.entrar(usuario)
        return self.client.get(reverse('disponibilidade'), {
            'visao': 'classica', 'ambiente': self.lab.pk, 'data': self.daqui_5.isoformat()})

    def test_horario_livre_vira_celula_de_planilha(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.lab, horario=self.manha_1)
        resposta = self.classica(self.professor)
        self.assertContains(resposta, 'data-celula-planilha')
        self.assertContains(resposta, 'class="classica-campo" data-campo="turma"')
        self.assertContains(resposta, reverse('reserva_rapida'))
        self.assertContains(resposta, 'js/agenda_classica.js')
        # O horário ocupado não vira célula de planilha (uma a menos que o total de horários do dia)
        html = resposta.content.decode()
        self.assertEqual(html.count('data-celula-planilha'), html.count('classica-bloco') - 1)

    def test_quem_nao_reserva_nao_ve_celulas_editaveis(self):
        resposta = self.classica(self.sem_permissao)
        self.assertNotContains(resposta, 'data-celula-planilha')
        self.assertNotContains(resposta, 'classica-campo')
