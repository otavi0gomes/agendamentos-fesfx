from datetime import time, timedelta

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.utils import timezone

from ..models import Agendamento, Ambiente, Horario

SENHA = 'senha-de-teste-123'


class BaseTestCase(TestCase):
    """Dados comuns: ambientes e horários vêm da migração 0008, o grupo da 0011"""

    @classmethod
    def setUpTestData(cls):
        cls.lab = Ambiente.objects.get(codigo='LAB_INFO')
        cls.sala = Ambiente.objects.get(codigo='SALA_INVER')
        cls.anfiteatro = Ambiente.objects.get(codigo='ANFIT')
        cls.manha_1 = Horario.objects.get(inicio=time(7, 0))
        cls.manha_2 = Horario.objects.get(inicio=time(7, 50))
        cls.manha_3 = Horario.objects.get(inicio=time(8, 40))
        cls.tarde_1 = Horario.objects.get(inicio=time(13, 0))
        cls.noite_1 = Horario.objects.get(inicio=time(19, 0))
        cls.grupo_professores = Group.objects.get(name=settings.GRUPO_PROFESSORES)

        cls.professor = cls.criar_usuario('prof_a', first_name='Ana', professor=True)
        cls.outro_professor = cls.criar_usuario('prof_b', first_name='Bruno', professor=True)
        cls.sem_permissao = cls.criar_usuario('aluno', first_name='Carla')
        cls.coordenador = cls.criar_usuario('coord', first_name='Coord', is_staff=True)
        cls.admin = User.objects.create_superuser('admin', 'admin@example.com', SENHA, first_name='Admin')

        cls.hoje = timezone.localdate()
        cls.amanha = cls.hoje + timedelta(days=1)
        cls.daqui_5 = cls.hoje + timedelta(days=5)

    @classmethod
    def criar_usuario(cls, apelido, professor=False, **campos):
        # Usuários comuns são identificados pelo e-mail (o login interno é o próprio e-mail)
        email = f'{apelido}@example.com'
        usuario = User.objects.create_user(email, email, SENHA, **campos)
        if professor:
            usuario.groups.add(cls.grupo_professores)
        return usuario

    @classmethod
    def criar_agendamento(cls, **campos):
        dados = {
            'usuario': cls.professor,
            'data': cls.daqui_5,
            'ambiente': cls.lab,
            'horario': cls.manha_1,
            'professor': 'Ana',
            'turma': '1A',
            'aula': 'Python Básico',
            'segmento': 'EF_I',
        }
        dados.update(campos)
        return Agendamento.objects.create(**dados)

    def entrar(self, usuario):
        self.client.force_login(usuario)

    def dados_formulario(self, **campos):
        dados = {
            'data': self.daqui_5.isoformat(),
            'ambiente': self.lab.pk,
            'turno': 'MATUTINO',
            'horario': self.manha_2.pk,
            'turma': '2B',
            'aula': 'Robótica',
            'segmento': 'EF_II',
            'recorrencia': 'NENHUMA',
        }
        dados.update(campos)
        return dados
