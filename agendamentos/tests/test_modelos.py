from datetime import datetime, time, timedelta

from django.db import IntegrityError
from django.utils import timezone

from ..models import Agendamento, Ambiente, Horario
from .base import BaseTestCase


class DadosIniciaisTest(BaseTestCase):
    def test_migracao_cria_ambientes_e_horarios(self):
        self.assertEqual(Ambiente.objects.count(), 3)
        self.assertEqual(Horario.objects.filter(turno='MATUTINO').count(), 6)
        self.assertEqual(Horario.objects.filter(turno='VESPERTINO').count(), 6)
        self.assertEqual(Horario.objects.filter(turno='NOTURNO').count(), 3)

    def test_grupo_professores_tem_permissoes(self):
        codigos = set(self.grupo_professores.permissions.values_list('codename', flat=True))
        self.assertIn('add_agendamento', codigos)


class AgendamentoModelTest(BaseTestCase):
    def test_str_e_turno(self):
        agendamento = self.criar_agendamento()
        self.assertIn('Laboratório de Informática', str(agendamento))
        self.assertEqual(agendamento.turno, 'MATUTINO')
        self.assertEqual(agendamento.get_turno_display(), 'Matutino')
        self.assertEqual(self.manha_1.codigo, '07:00-07:50')

    def test_mesmo_ambiente_horario_e_data_e_unico(self):
        self.criar_agendamento()
        with self.assertRaises(IntegrityError):
            self.criar_agendamento(usuario=self.outro_professor)

    def test_outro_ambiente_no_mesmo_horario_e_permitido(self):
        self.criar_agendamento()
        self.criar_agendamento(ambiente=self.sala)
        self.assertEqual(Agendamento.objects.count(), 2)

    def test_horario_fim_deve_ser_depois_do_inicio(self):
        with self.assertRaises(IntegrityError):
            Horario.objects.create(turno='NOTURNO', inicio=time(22, 0), fim=time(21, 0))


class PassadosFuturosTest(BaseTestCase):
    def test_divide_pelo_fim_da_aula(self):
        ontem = self.criar_agendamento(data=self.hoje - timedelta(days=1))
        futuro = self.criar_agendamento(data=self.amanha)
        # 08:00 de hoje: a aula de 07:00-07:50 já terminou, a de 08:40 ainda não
        agora = timezone.make_aware(datetime.combine(self.hoje, time(8, 0)))
        terminou = self.criar_agendamento(data=self.hoje, horario=self.manha_1)
        nao_terminou = self.criar_agendamento(data=self.hoje, horario=self.manha_3)

        passados = set(Agendamento.objects.passados(agora))
        futuros = set(Agendamento.objects.futuros(agora))
        self.assertEqual(passados, {ontem, terminou})
        self.assertEqual(futuros, {futuro, nao_terminou})


class CompativelComMySQLTest(BaseTestCase):
    def test_campo_de_texto_unico_cabe_no_indice_do_mysql(self):
        """No MySQL (utf8mb4, 4 bytes por letra) o índice aceita até 3072 bytes: campo único de texto vai até 768"""
        from django.apps import apps
        from django.db import models

        grandes = [
            f'{modelo.__name__}.{campo.name} ({campo.max_length})'
            for modelo in apps.get_app_config('agendamentos').get_models()
            for campo in modelo._meta.get_fields()
            if isinstance(campo, models.CharField) and campo.unique and (campo.max_length or 0) > 768
        ]
        self.assertEqual(grandes, [])
