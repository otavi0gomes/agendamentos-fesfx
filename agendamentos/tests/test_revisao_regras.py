"""Erros de lógica achados na revisão do código contra o docs/REGRAS.md"""
from datetime import timedelta

from django.core import mail
from django.urls import reverse

from ..models import Agendamento, HistoricoReserva
from .base import BaseTestCase


class DesfazerTests(BaseTestCase):
    """Regra 4.3: a reserva só volta se o horário ainda estiver livre. Guardado para a fila não é livre."""

    def setUp(self):
        self.reserva = self.criar_agendamento(usuario=self.admin, horario=self.manha_2, professor='Admin')
        self.entrar(self.admin)

    def test_sem_fila_o_desfazer_continua_funcionando(self):
        self.client.post(reverse('deletar_agendamento', args=[self.reserva.pk]))
        self.client.post(reverse('desfazer_exclusao'))
        self.assertTrue(Agendamento.objects.filter(pk=self.reserva.pk).exists())

class DesativarContaTests(BaseTestCase):
    """Regra 9.1: toda reserva excluída fica registrada, também as liberadas ao desativar a conta"""

    def test_reservas_liberadas_ficam_no_historico(self):
        futura = self.criar_agendamento()
        passada = self.criar_agendamento(data=self.hoje - timedelta(days=3))
        self.entrar(self.admin)
        self.client.post(reverse('desativar_usuario', args=[self.professor.pk]), {'liberar': '1'})
        self.assertFalse(Agendamento.objects.filter(pk=futura.pk).exists())
        self.assertTrue(Agendamento.objects.filter(pk=passada.pk).exists())
        registro = HistoricoReserva.objects.filter(numero_reserva=futura.pk, acao=HistoricoReserva.EXCLUIDA).first()
        self.assertIsNotNone(registro)
        self.assertEqual(registro.autor, self.admin)
        self.assertIn('Conta desativada', registro.detalhes)

class DiaSemAulaNoPassadoTests(BaseTestCase):
    """Regra 5.3: marcar um dia sem aula cancela só as reservas que ainda não terminaram"""

    def test_dia_que_ja_passou_nao_apaga_o_que_aconteceu(self):
        ontem = self.hoje - timedelta(days=1)
        passada = self.criar_agendamento(data=ontem)
        futura = self.criar_agendamento()
        self.entrar(self.admin)
        mail.outbox.clear()
        self.client.post(reverse('lista_dias_sem_aula'),
                         {'inicio': ontem.isoformat(), 'fim': self.daqui_5.isoformat(), 'descricao': 'Recesso'})
        self.assertTrue(Agendamento.objects.filter(pk=passada.pk).exists())
        self.assertFalse(Agendamento.objects.filter(pk=futura.pk).exists())
        self.assertFalse(HistoricoReserva.objects.filter(numero_reserva=passada.pk, acao=HistoricoReserva.EXCLUIDA).exists())
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn(f'{ontem:%d/%m/%Y}', mail.outbox[0].body)


class DecisoesDeNovembroTests(BaseTestCase):
    """Decisões 9, 10, 12 e 14 do docs/REGRAS.md (13/11/2026)"""

    def test_coordenacao_altera_pela_agenda_classica(self):
        reserva = self.criar_agendamento(usuario=self.outro_professor)
        self.entrar(self.coordenador)
        html = self.client.get(reverse('disponibilidade'), {'data': reserva.data.isoformat(), 'visao': 'classica',
                                                           'ambiente': reserva.ambiente_id}).content.decode()
        self.assertIn(f'href="/agendamento/{reserva.pk}/editar/', html)

    def test_painel_de_administracao_so_para_o_administrador(self):
        from django.conf import settings
        endereco = '/' + settings.ADMIN_URL
        self.entrar(self.coordenador)
        resposta = self.client.get(endereco)
        self.assertEqual(resposta.status_code, 302)
        self.assertIn('login', resposta['Location'])
        self.entrar(self.admin)
        self.assertEqual(self.client.get(endereco).status_code, 200)

    def test_lista_de_turmas_leva_o_ano_para_a_tela_filtrar(self):
        from ..models import Turma
        Turma.objects.create(nome='9Z', segmento=self.ef2, ano=self.daqui_5.year + 1)
        self.entrar(self.admin)
        grupos = self.client.get(reverse('home')).context['form'].turmas_por_segmento()
        self.assertEqual({g['ano'] for g in grupos}, {self.daqui_5.year, self.daqui_5.year + 1})
