"""Gera professores e agendamentos fictícios para testar as telas e os relatórios.

    python manage.py popular_demo            cria os dados (3 semanas para trás e 3 para frente)
    python manage.py popular_demo --limpar   apaga tudo o que este comando criou

Tudo fica ligado a usuários com e-mail começando por "demo_", sem senha utilizável (ninguém
entra com eles). --limpar apaga esses usuários e as reservas deles.
"""

import random
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from ...models import Agendamento, Ambiente, Horario, Segmento, Turma

PREFIXO = 'demo_'

PROFESSORES = [
    ('demo_ana', 'Ana', 'Ribeiro'),
    ('demo_bruno', 'Bruno', 'Carvalho'),
    ('demo_carla', 'Carla', 'Mendes'),
    ('demo_diego', 'Diego', 'Nogueira'),
    ('demo_elisa', 'Elisa', 'Fonseca'),
]

TURMAS = {
    'EF_I': ['3º A', '4º A', '4º B', '5º A'],
    'EF_II': ['6º A', '7º A', '7º B', '8º A', '9º A'],
    'EM': ['1º EM A', '1º EM B', '2º EM A', '3º EM A'],
}

AULAS = [
    'Robótica', 'Programação em Scratch', 'Pesquisa orientada', 'Apresentação de trabalhos',
    'Matemática com GeoGebra', 'Laboratório de Ciências', 'Projeto interdisciplinar',
    'Inglês - vídeo e debate', 'História - documentário', 'Redação digital', 'Planilhas eletrônicas',
    'Palestra convidada', 'Ensaio da apresentação', 'Simulado online',
]


class Command(BaseCommand):
    help = 'Cria professores e agendamentos fictícios para testes (use --limpar para remover)'

    def add_arguments(self, parser):
        parser.add_argument('--limpar', action='store_true', help='Apaga os dados criados por este comando')
        parser.add_argument('--quantidade', type=int, default=70, help='Agendamentos avulsos (padrão: 70)')
        parser.add_argument('--semente', type=int, help='Semente do sorteio, para repetir os mesmos dados')

    def handle(self, *args, **opcoes):
        if opcoes['limpar']:
            self.limpar()
            return
        if User.objects.filter(username__startswith=PREFIXO).exists():
            self.stdout.write(self.style.WARNING(
                'Já existem dados de demonstração. Rode com --limpar antes de gerar de novo.'
            ))
            return
        self.popular(opcoes['quantidade'], random.Random(opcoes['semente']))

    def limpar(self):
        usuarios = User.objects.filter(username__startswith=PREFIXO)
        # Excluir uma conta não apaga mais as reservas dela, então as de demonstração saem antes
        reservas, _ = Agendamento.objects.filter(usuario__in=usuarios).delete()
        total = usuarios.count()
        usuarios.delete()
        self.stdout.write(self.style.SUCCESS(
            f'Removidos {total} professores de demonstração e {reservas} agendamentos.'
        ))

    @transaction.atomic
    def popular(self, quantidade, sorteio):
        grupo = Group.objects.get(name=settings.GRUPO_PROFESSORES)
        ambientes = list(Ambiente.objects.filter(ativo=True))
        horarios = list(Horario.objects.filter(ativo=True))
        if not ambientes or not horarios:
            self.stderr.write('Cadastre ambientes e horários antes (python manage.py migrate).')
            return

        professores = []
        for username, nome, sobrenome in PROFESSORES:
            email = f'{username}@exemplo.invalid'
            # Como todo usuário comum, o login interno é o próprio e-mail
            usuario = User(username=email, first_name=nome, last_name=sobrenome, email=email)
            usuario.set_unusable_password()
            usuario.save()
            usuario.groups.add(grupo)
            professores.append(usuario)

        hoje = timezone.localdate()
        dias_uteis = [
            hoje + timedelta(days=d) for d in range(-21, 22)
            if (hoje + timedelta(days=d)).weekday() < 5
        ]
        ocupados = set(Agendamento.objects.filter(data__in=dias_uteis).values_list('data', 'ambiente_id', 'horario_id'))

        turmas = {}

        def turma_cadastrada(segmento, nome):
            # Usa a turma já cadastrada; se não existir, cadastra no segmento indicado
            if nome not in turmas:
                turmas[nome] = Turma.objects.filter(nome=nome).first() or Turma.objects.create(
                    nome=nome, segmento=Segmento.objects.get(codigo=segmento),
                )
            return turmas[nome]

        def reservar(professor, data, ambiente, horario, segmento, turma, aula, recorrencia='NENHUMA', serie=None):
            chave = (data, ambiente.pk, horario.pk)
            if chave in ocupados:
                return False
            ocupados.add(chave)
            Agendamento.objects.create(
                usuario=professor, professor=professor.get_full_name(), data=data, ambiente=ambiente,
                horario=horario, turma=turma_cadastrada(segmento, turma), aula=aula, recorrencia=recorrencia, serie=serie,
            )
            return True

        # Horários da manhã e da tarde são mais disputados que os da noite
        pesos = [5 if h.turno == 'MATUTINO' else 4 if h.turno == 'VESPERTINO' else 1 for h in horarios]

        criados = tentativas = 0
        while criados < quantidade and tentativas < quantidade * 20:
            tentativas += 1
            professor = sorteio.choice(professores)
            segmento = sorteio.choice(list(TURMAS))
            criados += reservar(
                professor,
                sorteio.choice(dias_uteis),
                sorteio.choice(ambientes),
                sorteio.choices(horarios, weights=pesos)[0],
                segmento,
                sorteio.choice(TURMAS[segmento]),
                sorteio.choice(AULAS),
            )

        # Duas séries semanais, para aparecerem como recorrentes
        series = 0
        for professor, aula in ((professores[0], 'Robótica'), (professores[2], 'Programação em Scratch')):
            serie = uuid.uuid4()
            ambiente = ambientes[0]
            horario = sorteio.choice([h for h in horarios if h.turno == 'VESPERTINO'] or horarios)
            segmento = 'EF_II'
            turma = sorteio.choice(TURMAS[segmento])
            primeira = hoje - timedelta(days=hoje.weekday()) - timedelta(days=14) + timedelta(days=series * 2)
            for semana in range(6):
                if reservar(professor, primeira + timedelta(weeks=semana), ambiente, horario,
                            segmento, turma, aula, 'SEMANAL', serie):
                    criados += 1
            series += 1

        passados = Agendamento.objects.filter(usuario__in=professores).passados().count()
        self.stdout.write(self.style.SUCCESS(
            f'Criados {len(professores)} professores e {criados} agendamentos '
            f'({passados} já passados, {criados - passados} futuros, {series} séries semanais).'
        ))
        self.stdout.write('Para remover: python manage.py popular_demo --limpar')
