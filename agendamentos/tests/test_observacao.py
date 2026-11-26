"""Observação da reserva: o que o professor vai precisar (docs/REGRAS.md, "Observação da reserva")"""
import csv
import io
from datetime import timedelta

from django.core import mail
from django.urls import reverse

from ..models import Agendamento, HistoricoReserva
from .base import BaseTestCase

PRECISO = 'Preciso do projetor e do Scratch instalado'


class ObservacaoTests(BaseTestCase):
    def test_professor_reserva_com_observacao(self):
        self.entrar(self.professor)
        self.client.post(reverse('home'), self.dados_formulario(observacao='  Preciso   do projetor\n e do Scratch instalado '))
        reserva = Agendamento.objects.get()
        self.assertEqual(reserva.observacao, PRECISO)  # espaços e quebras de linha a mais saem

    def test_observacao_e_opcional_e_tem_limite(self):
        self.entrar(self.professor)
        self.client.post(reverse('home'), self.dados_formulario())
        self.assertEqual(Agendamento.objects.get().observacao, '')
        resposta = self.client.post(reverse('home'), self.dados_formulario(horario=self.manha_3.pk, observacao='x' * 301))
        self.assertEqual(Agendamento.objects.count(), 1)
        self.assertIn('observacao', resposta.context['form'].errors)

    def test_dono_ve_no_cartao_e_na_agenda(self):
        self.criar_agendamento(observacao=PRECISO)
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('home')), PRECISO)
        self.assertContains(self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()}), PRECISO)

    def test_outro_professor_nao_ve(self):
        self.criar_agendamento(observacao=PRECISO)
        self.entrar(self.outro_professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, 'Reservado')
        self.assertNotContains(resposta, PRECISO)
        self.assertNotContains(self.client.get(reverse('home')), PRECISO)

    def test_filtro_com_observacao_so_para_coordenacao(self):
        self.criar_agendamento(observacao=PRECISO, aula='Com pedido')
        self.criar_agendamento(horario=self.manha_2, aula='Sem pedido')
        self.entrar(self.coordenador)
        todos = self.client.get(reverse('reservas'), {'todos': '1'})
        self.assertContains(todos, 'Com observação')
        filtrada = self.client.get(reverse('reservas'), {'todos': '1', 'obs': '1'})
        self.assertContains(filtrada, 'Com pedido')
        self.assertNotContains(filtrada, 'Sem pedido')
        # O professor não tem o filtro, e o parâmetro não muda nada para ele
        self.entrar(self.professor)
        html = self.client.get(reverse('reservas'), {'obs': '1'}).content.decode()
        self.assertNotIn('Com observação', html)
        self.assertIn('Sem pedido', html)

    def test_busca_acha_pela_observacao(self):
        self.criar_agendamento(observacao=PRECISO, aula='Com pedido')
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('home'), {'busca': 'scratch'}), 'Com pedido')

    def test_repetir_leva_a_observacao(self):
        dia = self.hoje - timedelta(days=3)
        while dia.weekday() == 6:
            dia -= timedelta(days=1)
        antiga = self.criar_agendamento(data=dia, observacao=PRECISO)
        self.entrar(self.professor)
        form = self.client.get(reverse('home'), {'repetir': antiga.pk}).context['form']
        self.assertEqual(form['observacao'].value(), PRECISO)

    def test_desfazer_devolve_a_observacao(self):
        reserva = self.criar_agendamento(observacao=PRECISO)
        self.entrar(self.professor)
        self.client.post(reverse('deletar_agendamento', args=[reserva.pk]))
        self.client.post(reverse('desfazer_exclusao'))
        self.assertEqual(Agendamento.objects.get(pk=reserva.pk).observacao, PRECISO)

    def test_mudar_a_observacao_fica_no_historico(self):
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        self.client.post(reverse('editar_agendamento', args=[reserva.pk]),
                         self.dados_formulario(horario=reserva.horario_id, turma=reserva.turma_id, aula=reserva.aula,
                                               observacao=PRECISO))
        registro = HistoricoReserva.objects.filter(numero_reserva=reserva.pk, acao=HistoricoReserva.ALTERADA).get()
        self.assertIn(f'Observação: (nenhuma) → {PRECISO}', registro.detalhes)

    def test_lembrete_calendario_e_planilha(self):
        from ..management.commands.tarefas_diarias import enviar_lembretes
        from ..services.convite import gerar_ics
        reserva = self.criar_agendamento(observacao=PRECISO)
        mail.outbox.clear()
        enviar_lembretes(reserva.data)
        self.assertIn(f'Observação: {PRECISO}', mail.outbox[0].body)
        self.assertIn('Observação: Preciso do projetor', gerar_ics([reserva]).replace('\r\n ', ''))
        self.entrar(self.professor)
        linhas = list(csv.reader(io.StringIO(self.client.get(reverse('exportar_csv')).content.decode('utf-8-sig')), delimiter=';'))
        self.assertEqual(linhas[0][-1], 'Observação')
        self.assertEqual(linhas[1][-1], PRECISO)

    def test_arrastar_na_agenda_mantem_a_observacao(self):
        # O arraste reenvia a reserva pela janela de edição; o JavaScript manda a observação junto
        reserva = self.criar_agendamento(observacao=PRECISO)
        self.entrar(self.professor)
        html = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()}).content.decode()
        self.assertIn(f'data-observacao="{PRECISO}"', html)
        self.client.post(reverse('editar_agendamento', args=[reserva.pk]) + '?parcial=1',
                         {'data': reserva.data.isoformat(), 'ambiente': self.lab.pk, 'horario': self.manha_3.pk,
                          'turma': reserva.turma_id, 'aula': reserva.aula, 'observacao': PRECISO})
        reserva.refresh_from_db()
        self.assertEqual((reserva.horario, reserva.observacao), (self.manha_3, PRECISO))
