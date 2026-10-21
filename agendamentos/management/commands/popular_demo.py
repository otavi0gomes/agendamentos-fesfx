"""Gera professores e reservas fictícios para simular o uso real e testar telas e relatórios.

    python manage.py popular_demo                  80 reservas (3 semanas para trás e 3 para frente)
    python manage.py popular_demo --quantidade 120 outro total
    python manage.py popular_demo --ocupacao 70    completa o mês atual até 70% dos horários de aula
    python manage.py popular_demo --realista       o mês atual como numa escola de verdade (veja PERFIL)
    python manage.py popular_demo --limpar         apaga tudo o que este comando criou

Usa as turmas ativas do ano, os horários em uso (sem a noite, se estiver desligada) e só os
dias de aula: pula domingos, feriados, recessos e ambientes bloqueados. A manhã e a tarde
são mais disputadas que a noite, e duas séries semanais aparecem como reservas recorrentes.

Tudo fica ligado a usuários com e-mail começando por "demo_", sem senha utilizável (ninguém
entra com eles). --limpar apaga esses usuários e as reservas deles.
"""

import math
import random
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from ...config import horarios_em_uso
from ...dias import ambientes_bloqueados, dias_sem_aula, esta_fechado
from ...models import Agendamento, Ambiente, Horario, Turma

PREFIXO = 'demo_'

PROFESSORES = [
    ('demo_ana', 'Ana', 'Ribeiro'),
    ('demo_bruno', 'Bruno', 'Carvalho'),
    ('demo_carla', 'Carla', 'Mendes'),
    ('demo_diego', 'Diego', 'Nogueira'),
    ('demo_elisa', 'Elisa', 'Fonseca'),
    ('demo_fabio', 'Fábio', 'Albuquerque'),
    ('demo_gabriela', 'Gabriela', 'Souza'),
    ('demo_henrique', 'Henrique', 'Lima'),
    ('demo_isabela', 'Isabela', 'Martins'),
    ('demo_joao', 'João', 'Pereira'),
    ('demo_larissa', 'Larissa', 'Teixeira'),
    ('demo_marcos', 'Marcos', 'Oliveira'),
]

AULAS = [
    'Robótica', 'Programação em Scratch', 'Pesquisa orientada', 'Apresentação de trabalhos',
    'Matemática com GeoGebra', 'Laboratório de Ciências', 'Projeto interdisciplinar',
    'Inglês - vídeo e debate', 'História - documentário', 'Redação digital', 'Planilhas eletrônicas',
    'Palestra convidada', 'Ensaio da apresentação', 'Simulado online', 'Avaliação', 'Feira de ciências',
    'Educação financeira', 'Geografia - mapas digitais', 'Leitura e interpretação', 'Física - simulações',
]


# --realista: chance de cada horário estar reservado, como numa escola de verdade
PERFIL = {
    'ambiente': {'LAB_INFO': 0.80, 'SALA_INVER': 0.45, 'ANFIT': 0.25},  # o laboratório é o mais disputado
    'turno': {Horario.MATUTINO: 1.1, Horario.VESPERTINO: 0.9, Horario.NOTURNO: 0.3},
    'dia_semana': [1.0, 1.0, 1.0, 1.0, 0.8, 0.12, 0],  # segunda a domingo: sexta cai, sábado quase vazio
    'longe': 0.65,  # mais de uma semana à frente: as pessoas ainda não reservaram
}

# Aulas típicas de cada ambiente
AULAS_POR_AMBIENTE = {
    'LAB_INFO': ['Robótica', 'Programação em Scratch', 'Planilhas eletrônicas', 'Pesquisa orientada', 'Redação digital',
                 'Simulado online', 'Matemática com GeoGebra', 'Física - simulações', 'Geografia - mapas digitais'],
    'SALA_INVER': ['Projeto interdisciplinar', 'Apresentação de trabalhos', 'Inglês - vídeo e debate',
                   'Leitura e interpretação', 'Educação financeira', 'Avaliação'],
    'ANFIT': ['Palestra convidada', 'Ensaio da apresentação', 'História - documentário', 'Feira de ciências',
              'Apresentação de trabalhos'],
}


class Command(BaseCommand):
    help = 'Cria professores e reservas fictícios para simular o uso (use --limpar para remover)'

    def add_arguments(self, parser):
        parser.add_argument('--limpar', action='store_true', help='Apaga os dados criados por este comando')
        parser.add_argument('--quantidade', type=int, default=80, help='Total de reservas (padrão: 80)')
        parser.add_argument('--semente', type=int, help='Semente do sorteio, para repetir os mesmos dados')
        parser.add_argument('--realista', action='store_true',
                            help='Enche o mês atual com o perfil de uma escola de verdade (laboratório mais usado)')
        parser.add_argument('--ocupacao', type=int, metavar='PORCENTAGEM',
                            help='Completa o mês atual até essa ocupação em cada ambiente e turno (conta de Relatórios)')

    def handle(self, *args, **opcoes):
        if opcoes['limpar']:
            self.limpar()
            return
        if opcoes['realista']:
            self.mes_realista(random.Random(opcoes['semente']))
            return
        if opcoes['ocupacao'] is not None:
            self.completar_mes(opcoes['ocupacao'], random.Random(opcoes['semente']))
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

    def professores(self, grupo):
        """Os professores de demonstração (cria os que faltarem)"""
        professores = []
        for username, nome, sobrenome in PROFESSORES:
            email = f'{username}@exemplo.invalid'
            # Como todo usuário comum, o login interno é o próprio e-mail
            usuario, criado = User.objects.get_or_create(
                username=email, defaults={'first_name': nome, 'last_name': sobrenome, 'email': email})
            if criado:
                usuario.set_unusable_password()
                usuario.save()
                usuario.groups.add(grupo)
            professores.append(usuario)
        return professores

    @transaction.atomic
    def mes_realista(self, sorteio):
        """Cada horário livre do mês é reservado com a chance do PERFIL (ambiente x turno x dia)"""
        from ...views.relatorios import ocupacao

        hoje = timezone.localdate()
        inicio = hoje.replace(day=1)
        fim = (inicio + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        professores = self.professores(Group.objects.get(name=settings.GRUPO_PROFESSORES))
        # Alguns professores usam bem mais que outros
        pesos_professor = [len(professores) - n for n in range(len(professores))]
        turmas = list(Turma.objects.filter(ativo=True, ano=hoje.year))
        horarios = list(horarios_em_uso())
        sem_aula = dias_sem_aula(inicio, fim)
        dias = [inicio + timedelta(days=n) for n in range((fim - inicio).days + 1)]
        dias = [d for d in dias if not esta_fechado(d, sem_aula)]
        bloqueados = ambientes_bloqueados(inicio, fim)
        ocupados = set(Agendamento.objects.filter(data__gte=inicio, data__lte=fim)
                       .values_list('data', 'ambiente_id', 'horario_id'))

        novas = []
        for ambiente in Ambiente.objects.filter(ativo=True):
            base = PERFIL['ambiente'].get(ambiente.codigo, 0.3)
            aulas = AULAS_POR_AMBIENTE.get(ambiente.codigo, AULAS)
            for data in dias:
                if (data, ambiente.pk) in bloqueados:
                    continue
                fator_dia = PERFIL['dia_semana'][data.weekday()] * (PERFIL['longe'] if data > hoje + timedelta(days=7) else 1)
                for horario in horarios:
                    if (data, ambiente.pk, horario.pk) in ocupados:
                        continue
                    chance = min(0.97, base * PERFIL['turno'].get(horario.turno, 1) * fator_dia)
                    if sorteio.random() < chance:
                        professor = sorteio.choices(professores, weights=pesos_professor)[0]
                        novas.append(Agendamento(
                            usuario=professor, professor=professor.get_full_name(), data=data, ambiente=ambiente,
                            horario=horario, turma=sorteio.choice(turmas), aula=sorteio.choice(aulas),
                        ))
        Agendamento.objects.bulk_create(novas, batch_size=200)
        self._resumo(len(novas), inicio, fim, ocupacao)

    def _resumo(self, criados, inicio, fim, ocupacao):
        resultado = ocupacao(inicio, fim)
        self.stdout.write(self.style.SUCCESS(f'Criados {criados} agendamentos em {inicio:%m/%Y}.'))
        for linha in resultado['linhas']:
            turnos = ', '.join(f'{nome} {c["porcentagem"]}%' for (_, nome), c in zip(resultado['turnos'], linha['celulas']))
            self.stdout.write(f'  {linha["ambiente"].nome}: {linha["porcentagem"]}% ({turnos})')
        self.stdout.write('Para remover: python manage.py popular_demo --limpar')

    @transaction.atomic
    def completar_mes(self, porcentagem, sorteio):
        """Enche o mês atual até a porcentagem pedida em cada ambiente e turno, com a conta de Relatórios"""
        from ...views.relatorios import ocupacao

        if not 0 < porcentagem <= 100:
            self.stderr.write('Informe uma porcentagem entre 1 e 100.')
            return
        hoje = timezone.localdate()
        inicio = hoje.replace(day=1)
        fim = (inicio + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        professores = self.professores(Group.objects.get(name=settings.GRUPO_PROFESSORES))
        turmas = list(Turma.objects.filter(ativo=True, ano=hoje.year))
        horarios = list(horarios_em_uso())
        sem_aula = dias_sem_aula(inicio, fim)
        dias = [inicio + timedelta(days=n) for n in range((fim - inicio).days + 1)]
        dias = [d for d in dias if not esta_fechado(d, sem_aula)]  # a mesma conta de Relatórios (sábado conta)
        bloqueados = ambientes_bloqueados(inicio, fim)
        ocupados = set(Agendamento.objects.filter(data__gte=inicio, data__lte=fim)
                       .values_list('data', 'ambiente_id', 'horario_id'))

        novas = []
        for ambiente in Ambiente.objects.filter(ativo=True):
            for turno in sorted({h.turno for h in horarios}):
                vagas = [(d, h) for d in dias for h in horarios
                         if h.turno == turno and (d, ambiente.pk) not in bloqueados]
                usados = sum(1 for d, h in vagas if (d, ambiente.pk, h.pk) in ocupados)
                faltam = math.ceil(len(vagas) * porcentagem / 100) - usados
                livres = [(d, h) for d, h in vagas if (d, ambiente.pk, h.pk) not in ocupados]
                for data, horario in sorteio.sample(livres, max(0, min(faltam, len(livres)))):
                    professor = sorteio.choice(professores)
                    novas.append(Agendamento(
                        usuario=professor, professor=professor.get_full_name(), data=data, ambiente=ambiente,
                        horario=horario, turma=sorteio.choice(turmas), aula=sorteio.choice(AULAS),
                    ))
        Agendamento.objects.bulk_create(novas, batch_size=200)
        self._resumo(len(novas), inicio, fim, ocupacao)

    @transaction.atomic
    def popular(self, quantidade, sorteio):
        hoje = timezone.localdate()
        grupo = Group.objects.get(name=settings.GRUPO_PROFESSORES)
        ambientes = list(Ambiente.objects.filter(ativo=True))
        horarios = list(horarios_em_uso())
        turmas = list(Turma.objects.filter(ativo=True, ano=hoje.year).select_related('segmento'))
        if not ambientes or not horarios or not turmas:
            self.stderr.write('Cadastre ambientes, horários e as turmas do ano antes (python manage.py migrate).')
            return

        professores = self.professores(grupo)

        # Só dias de aula de segunda a sexta (sem domingos, feriados e recessos)
        inicio, fim = hoje - timedelta(days=21), hoje + timedelta(days=21)
        sem_aula = dias_sem_aula(inicio, fim)
        dias = [inicio + timedelta(days=n) for n in range((fim - inicio).days + 1)]
        dias = [d for d in dias if d.weekday() < 5 and not esta_fechado(d, sem_aula)]
        bloqueados = ambientes_bloqueados(inicio, fim)
        ocupados = set(Agendamento.objects.filter(data__in=dias).values_list('data', 'ambiente_id', 'horario_id'))

        def reservar(professor, data, ambiente, horario, turma, aula, recorrencia='NENHUMA', serie=None):
            chave = (data, ambiente.pk, horario.pk)
            if chave in ocupados or (data, ambiente.pk) in bloqueados:
                return False
            ocupados.add(chave)
            Agendamento.objects.create(
                usuario=professor, professor=professor.get_full_name(), data=data, ambiente=ambiente,
                horario=horario, turma=turma, aula=aula, recorrencia=recorrencia, serie=serie,
            )
            return True

        # Duas séries semanais (Robótica e Scratch), para aparecerem como recorrentes
        criados = series = 0
        vespertinos = [h for h in horarios if h.turno == Horario.VESPERTINO] or horarios
        for professor, aula in ((professores[0], 'Robótica'), (professores[2], 'Programação em Scratch')):
            serie, horario, turma = uuid.uuid4(), sorteio.choice(vespertinos), sorteio.choice(turmas)
            dia_semana = series * 2  # segunda e quarta
            datas = [d for d in dias if d.weekday() == dia_semana][:6]
            for data in datas:
                if criados < quantidade and reservar(professor, data, ambientes[0], horario, turma, aula, 'SEMANAL', serie):
                    criados += 1
            series += 1

        # O resto avulso; o laboratório, a manhã e a tarde são os mais procurados
        pesos_horario = [5 if h.turno == Horario.MATUTINO else 4 if h.turno == Horario.VESPERTINO else 1 for h in horarios]
        pesos_ambiente = [3 if a.codigo == 'LAB_INFO' else 2 for a in ambientes]
        tentativas = 0
        while criados < quantidade and tentativas < quantidade * 30:
            tentativas += 1
            criados += reservar(
                sorteio.choice(professores),
                sorteio.choice(dias),
                sorteio.choices(ambientes, weights=pesos_ambiente)[0],
                sorteio.choices(horarios, weights=pesos_horario)[0],
                sorteio.choice(turmas),
                sorteio.choice(AULAS),
            )

        demo = Agendamento.objects.filter(usuario__in=professores)
        passados = demo.passados().count()
        self.stdout.write(self.style.SUCCESS(
            f'Criados {len(professores)} professores e {criados} agendamentos '
            f'({passados} já passados, {criados - passados} futuros, {series} séries semanais).'
        ))
        self.stdout.write('Para remover: python manage.py popular_demo --limpar')
