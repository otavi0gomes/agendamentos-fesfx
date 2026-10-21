"""Convite de calendário (.ics), lembrete da véspera, "Avise-me se liberar" e a tarefa diária"""
from datetime import timedelta
from io import StringIO

from django.core import mail
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse

from ..dias import proximo_dia_aberto
from ..models import Configuracao, Horario, InteresseHorario
from ..services.convite import gerar_ics
from .base import BaseTestCase


class ConviteTests(BaseTestCase):
    def test_ics_tem_horario_em_utc_e_texto_escapado(self):
        reserva = self.criar_agendamento(horario=self.manha_1, aula='Robótica, parte 1')
        ics = gerar_ics([reserva])
        self.assertIn('BEGIN:VCALENDAR', ics)
        self.assertIn(f'DTSTART:{reserva.data:%Y%m%d}T100000Z', ics)  # 07:00 em Brasília = 10:00 UTC
        self.assertIn('SUMMARY:Robótica\\, parte 1 (Laboratório de Informática)', ics)
        self.assertTrue(all(len(linha) <= 75 for linha in ics.split('\r\n')))

    def test_dono_baixa_o_convite(self):
        reserva = self.criar_agendamento()
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('convite_calendario', args=[reserva.pk]))
        self.assertEqual(resposta['Content-Type'], 'text/calendar; charset=utf-8')
        self.assertIn('attachment', resposta['Content-Disposition'])

    def test_outro_professor_nao_baixa(self):
        reserva = self.criar_agendamento()
        self.client.force_login(self.outro_professor)
        self.assertEqual(self.client.get(reverse('convite_calendario', args=[reserva.pk])).status_code, 404)

    def test_todas_as_minhas_proximas(self):
        self.criar_agendamento(horario=self.manha_1)
        self.criar_agendamento(horario=self.manha_2)
        self.criar_agendamento(horario=self.manha_3, usuario=self.outro_professor)
        self.client.force_login(self.professor)
        ics = self.client.get(reverse('convite_minhas_reservas')).content.decode()
        self.assertEqual(ics.count('BEGIN:VEVENT'), 2)

    def test_reserva_feita_pelo_admin_leva_o_convite(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('home'), self.dados_formulario(para=self.professor.pk))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].attachments[0][0], 'reserva.ics')


class LembreteTests(BaseTestCase):
    def setUp(self):
        self.dia = proximo_dia_aberto(self.hoje + timedelta(days=1))

    def test_tarefa_diaria_manda_um_lembrete_por_professor(self):
        self.criar_agendamento(data=self.dia, horario=self.manha_1)
        self.criar_agendamento(data=self.dia, horario=self.manha_2)
        self.criar_agendamento(data=self.dia, horario=self.manha_3, usuario=self.outro_professor)
        call_command('tarefas_diarias', '--sem-backup', stdout=StringIO())
        self.assertEqual(len(mail.outbox), 2)
        do_professor = next(m for m in mail.outbox if m.to == [self.professor.email])
        self.assertIn('07:00', do_professor.body)
        self.assertIn('07:50', do_professor.body)
        self.assertTrue(do_professor.attachments[0][0].endswith('.ics'))

    def test_lembrete_desligado_nas_configuracoes(self):
        Configuracao.objects.create(pk=1, lembrete_vespera=False)
        self.criar_agendamento(data=self.dia)
        saida = StringIO()
        call_command('tarefas_diarias', '--sem-backup', stdout=saida)
        self.assertEqual(len(mail.outbox), 0)
        self.assertIn('desligados', saida.getvalue())

    @override_settings(SITE_URL='https://escola.example.com')
    def test_lembrete_tem_o_link_do_site(self):
        self.criar_agendamento(data=self.dia)
        call_command('tarefas_diarias', '--sem-backup', stdout=StringIO())
        self.assertIn('https://escola.example.com/', mail.outbox[0].body)

    def test_tarefa_apaga_avisos_de_dias_passados(self):
        InteresseHorario.objects.create(usuario=self.professor, data=self.hoje - timedelta(days=1),
                                        ambiente=self.lab, turno=Horario.MATUTINO)
        call_command('tarefas_diarias', '--sem-backup', '--sem-lembretes', stdout=StringIO())
        self.assertFalse(InteresseHorario.objects.exists())


class AviseMeTests(BaseTestCase):
    def pedir(self, usuario, **campos):
        self.client.force_login(usuario)
        dados = {'data': self.daqui_5.isoformat(), 'ambiente': self.lab.pk, 'turno': Horario.MATUTINO, 'voltar': '/'}
        dados.update(campos)
        return self.client.post(reverse('avisar_quando_liberar'), dados)

    def test_pedir_e_cancelar(self):
        self.pedir(self.outro_professor)
        self.assertEqual(InteresseHorario.objects.count(), 1)
        self.pedir(self.outro_professor)
        self.assertEqual(InteresseHorario.objects.count(), 0)

    def test_quem_nao_reserva_nao_pede(self):
        self.pedir(self.sem_permissao)
        self.assertFalse(InteresseHorario.objects.exists())

    def test_endereco_de_volta_de_fora_e_ignorado(self):
        resposta = self.pedir(self.outro_professor, voltar='https://golpe.example.com/')
        self.assertEqual(resposta['Location'], '/')

    def test_excluir_reserva_avisa_quem_pediu_uma_vez(self):
        reserva = self.criar_agendamento(horario=self.manha_1)
        outra = self.criar_agendamento(horario=self.manha_2)
        self.pedir(self.outro_professor)
        reserva.delete()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.outro_professor.email])
        self.assertIn('07:00', mail.outbox[0].body)
        self.assertFalse(InteresseHorario.objects.exists())
        outra.delete()
        self.assertEqual(len(mail.outbox), 1)  # já foi avisado

    def test_outro_turno_nao_avisa(self):
        reserva = self.criar_agendamento(horario=self.tarde_1)
        self.pedir(self.outro_professor)
        reserva.delete()
        self.assertEqual(len(mail.outbox), 0)
        self.assertTrue(InteresseHorario.objects.exists())

    def test_horario_de_hoje_que_ja_passou_nao_avisa(self):
        from unittest import mock
        from django.utils import timezone
        reserva = self.criar_agendamento(data=self.hoje, horario=self.manha_1)
        self.pedir(self.outro_professor, data=self.hoje.isoformat())
        depois_das_7 = timezone.make_aware(timezone.datetime.combine(self.hoje, self.manha_1.inicio)) + timedelta(minutes=5)
        with mock.patch('django.utils.timezone.now', return_value=depois_das_7):
            reserva.delete()
        self.assertEqual(len(mail.outbox), 0)
