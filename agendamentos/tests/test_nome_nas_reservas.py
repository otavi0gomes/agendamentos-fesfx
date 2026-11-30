"""O nome da conta muda: as reservas da pessoa passam a mostrar o nome novo"""
from django.urls import reverse

from ..models import Agendamento, HistoricoReserva
from .base import BaseTestCase


class NomeNasReservasTests(BaseTestCase):
    def test_trocar_o_nome_atualiza_todas_as_reservas_da_pessoa(self):
        futura = self.criar_agendamento(professor='Ana')
        passada = self.criar_agendamento(data=self.hoje.replace(day=1), professor='Ana', horario=self.manha_2)
        do_colega = self.criar_agendamento(usuario=self.outro_professor, professor='Bruno', horario=self.manha_3)
        self.professor.first_name, self.professor.last_name = 'Ana', 'Ribeiro'
        self.professor.save()
        for reserva in (futura, passada):
            reserva.refresh_from_db()
            self.assertEqual(reserva.professor, 'Ana Ribeiro')
        do_colega.refresh_from_db()
        self.assertEqual(do_colega.professor, 'Bruno')

    def test_salvar_so_o_ultimo_acesso_nao_mexe_nas_reservas(self):
        reserva = self.criar_agendamento(professor='Nome antigo')
        self.professor.save(update_fields=['last_login'])
        reserva.refresh_from_db()
        self.assertEqual(reserva.professor, 'Nome antigo')

    def test_pela_tela_de_usuarios_a_agenda_mostra_o_nome_novo(self):
        reserva = self.criar_agendamento(professor='Ana')
        self.professor.first_name = 'Otaviano'
        self.professor.save(update_fields=['first_name'])
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('disponibilidade'), {
            'visao': 'classica', 'ambiente': self.lab.pk, 'data': reserva.data.isoformat()})
        self.assertContains(resposta, 'Otaviano')

    def test_historico_guarda_como_estava(self):
        from ..services import historico
        reserva = self.criar_agendamento(professor='Ana')
        historico.registrar([reserva], HistoricoReserva.CRIADA, self.professor)
        antes = HistoricoReserva.objects.get(agendamento=reserva).reserva
        self.professor.first_name = 'Outro Nome'
        self.professor.save()
        self.assertEqual(HistoricoReserva.objects.get(agendamento=reserva).reserva, antes)
        self.assertEqual(Agendamento.objects.get(pk=reserva.pk).professor, 'Outro Nome')

    def test_migracao_acerta_os_nomes_que_ja_existem(self):
        from importlib import import_module

        from django.apps import apps
        migracao = import_module('agendamentos.migrations.0038_nome_do_professor_nas_reservas')
        reserva = self.criar_agendamento(professor='Nome antigo')
        migracao.acertar_nomes(apps, None)
        reserva.refresh_from_db()
        self.assertEqual(reserva.professor, 'Ana')
