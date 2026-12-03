import re
from datetime import time, timedelta

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.utils import timezone

from ..dias import proximo_dia_aberto
from ..models import Agendamento, Ambiente, Horario, Segmento, Turma

SENHA = 'senha-de-teste-123'


def css_completo():
    """Todos os estilos, juntos na ordem em que a página carrega (css/01-base.css, 02-..., ...)"""
    from pathlib import Path
    pasta = Path(settings.BASE_DIR) / 'agendamentos' / 'static' / 'agendamentos' / 'css'
    return '\n'.join(arquivo.read_text(encoding='utf-8') for arquivo in sorted(pasta.glob('*.css')))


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
        # Segmentos e turmas iniciais vêm da migração 0015
        cls.ef1 = Segmento.objects.get(codigo='EF_I')
        cls.ef2 = Segmento.objects.get(codigo='EF_II')
        cls.em = Segmento.objects.get(codigo='EM')

        cls.professor = cls.criar_usuario('prof_a', first_name='Ana', professor=True)
        cls.outro_professor = cls.criar_usuario('prof_b', first_name='Bruno', professor=True)
        cls.sem_permissao = cls.criar_usuario('aluno', first_name='Carla')
        cls.coordenador = cls.criar_usuario('coord', first_name='Coord', is_staff=True)
        cls.admin = User.objects.create_superuser('admin', 'admin@example.com', SENHA, first_name='Admin')

        cls.hoje = timezone.localdate()
        # Datas futuras sempre em dias em que a escola abre (domingo é fechado)
        cls.amanha = proximo_dia_aberto(cls.hoje + timedelta(days=1))
        cls.daqui_5 = proximo_dia_aberto(cls.hoje + timedelta(days=5))
        cls.turma_ef2 = Turma.objects.create(nome='2B', segmento=cls.ef2, ano=cls.daqui_5.year)

    def _pre_setup(self):
        # O cache (bloqueio de login, "Desfazer", tarefa diária) começa vazio em cada teste
        super()._pre_setup()
        from django.core.cache import cache
        cache.clear()

    @classmethod
    def criar_usuario(cls, apelido, professor=False, **campos):
        # Usuários comuns são identificados pelo e-mail (o login interno é o próprio e-mail)
        email = f'{apelido}@example.com'
        usuario = User.objects.create_user(email, email, SENHA, **campos)
        if professor:
            usuario.groups.add(cls.grupo_professores)
        return usuario

    @classmethod
    def turma(cls, nome, segmento=None):
        """Turma com esse nome (cadastrada no EF I se ainda não existir)"""
        return Turma.objects.get_or_create(nome=nome, ano=cls.daqui_5.year, defaults={'segmento': segmento or cls.ef1})[0]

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
        }
        dados.update(campos)
        # Nos testes a turma pode vir só pelo nome
        if isinstance(dados['turma'], str):
            dados['turma'] = cls.turma(dados['turma'])
        return Agendamento.objects.create(**dados)

    @staticmethod
    def html_sem_cadastro_de_turmas(resposta):
        """HTML da página sem a lista de turmas do formulário de reserva.

        A lista é o cadastro da escola (vale para todos), não dado de reserva; os
        testes de privacidade conferem que nada da reserva alheia aparece fora dela.
        """
        return re.sub(r'<script id="turmas-dados".*?</script>|<select name="turma".*?</select>', '',
                      resposta.content.decode(), flags=re.S)

    def entrar(self, usuario):
        self.client.force_login(usuario)

    def dados_formulario(self, **campos):
        dados = {
            'data': self.daqui_5.isoformat(),
            'ambiente': self.lab.pk,
            'horario': self.manha_2.pk,
            'turma': self.turma_ef2.pk,
            'aula': 'Robótica',
            'recorrencia': 'NENHUMA',
        }
        dados.update(campos)
        return dados
