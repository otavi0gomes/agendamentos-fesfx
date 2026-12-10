"""Gera professores e reservas fictícios para simular o uso real e testar telas e relatórios.

    python manage.py popular_demo                  80 reservas (3 semanas para trás e 3 para frente)
    python manage.py popular_demo --quantidade 120 outro total
    python manage.py popular_demo --ocupacao 70    completa o mês atual até 70% dos horários de aula
    python manage.py popular_demo --realista       o mês atual como numa escola de verdade (veja PERFIL)
    python manage.py popular_demo --apresentacao   para apresentar: ~4 meses de reservas realistas, as respostas de
                                                   uso das aulas passadas e chamados das salas com atendimento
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
from ...models import Agendamento, Ambiente, Chamado, HistoricoChamado, Horario, SalaDeAula, Segmento, Turma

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


# --apresentacao: chamados marcados com esta "rede" (para o --limpar achar) e a equipe de Tecnologia Educacional
REDE_DEMO = 'demonstracao'
EQUIPE_TE = [('demo_te_rafael', 'Rafael', 'Costa'), ('demo_te_paula', 'Paula', 'Antunes')]
# Equipamentos mais e menos frequentes nos chamados
PESOS_EQUIPAMENTO = {'projetor': 9, 'hdmi': 8, 'notebook': 7, 'internet': 6, 'lousa': 4, 'amplificador': 3,
                     'software': 3, 'webcam': 1, 'usb': 1, 'interface_audio': 1, 'outro': 1}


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


# Salas de aula da escola por segmento (10/12/2026): cada prédio tem a sua numeração, por isso o mesmo nome
# aparece em mais de um segmento ("Sala 5" do EF I e "Sala 5" do EF II); o segmento fica ligado à sala
SALAS_DA_ESCOLA = {
    'EF I': list(range(1, 18)),
    'EF II': list(range(2, 15)),
    'EM': list(range(16, 22)) + [23, 24] + list(range(28, 32)),
}


def criar_salas_da_escola():
    """Cria (ou acerta o segmento de) cada sala de SALAS_DA_ESCOLA; pode rodar de novo sem duplicar"""
    salas = []
    for nome_segmento, numeros in SALAS_DA_ESCOLA.items():
        segmento = Segmento.objects.filter(nome=nome_segmento).first()
        for numero in numeros:
            sala, _ = SalaDeAula.objects.get_or_create(nome=f'Sala {numero}', segmento=segmento)
            if not sala.ativa:
                sala.ativa = True
                sala.save(update_fields=['ativa'])
            salas.append(sala)
    return salas


class Command(BaseCommand):
    help = 'Cria professores e reservas fictícios para simular o uso (use --limpar para remover)'

    def add_arguments(self, parser):
        parser.add_argument('--limpar', action='store_true', help='Apaga os dados criados por este comando')
        parser.add_argument('--quantidade', type=int, default=80, help='Total de reservas (padrão: 80)')
        parser.add_argument('--semente', type=int, help='Semente do sorteio, para repetir os mesmos dados')
        parser.add_argument('--realista', action='store_true',
                            help='Enche o mês atual com o perfil de uma escola de verdade (laboratório mais usado)')
        parser.add_argument('--apresentacao', action='store_true',
                            help='Para apresentar: ~4 meses de reservas, respostas de uso e chamados das salas')
        parser.add_argument('--ocupacao', type=int, metavar='PORCENTAGEM',
                            help='Completa o mês atual até essa ocupação em cada ambiente e turno (conta de Relatórios)')

    def handle(self, *args, **opcoes):
        if opcoes['limpar']:
            self.limpar()
            return
        if opcoes['realista']:
            self.mes_realista(random.Random(opcoes['semente']))
            return
        if opcoes['apresentacao']:
            self.apresentacao(random.Random(opcoes['semente'] if opcoes['semente'] is not None else 2026))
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
        # Chamados de demonstração (marcados na rede) saem junto
        chamados, _ = Chamado.objects.filter(rede=REDE_DEMO).delete()
        usuarios = User.objects.filter(username__startswith=PREFIXO)
        # Excluir uma conta não apaga mais as reservas dela, então as de demonstração saem antes
        reservas, _ = Agendamento.objects.filter(usuario__in=usuarios).delete()
        total = usuarios.count()
        usuarios.delete()
        self.stdout.write(self.style.SUCCESS(
            f'Removidos {total} professores de demonstração e {reservas} agendamentos (e {chamados} registros de chamados).'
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

    # ----- --apresentacao -----

    @transaction.atomic
    def apresentacao(self, sorteio):
        """Para apresentar o sistema: reservas de ~4 meses (perfil de escola de verdade), as respostas de uso das aulas
        que já passaram e chamados das salas com atendimento, prazos e alguns em aberto"""
        if User.objects.filter(username__startswith=PREFIXO).exists():
            self.stdout.write(self.style.WARNING('Já existem dados de demonstração: rodando --limpar antes.'))
            self.limpar()
        hoje = timezone.localdate()
        inicio = (hoje.replace(day=1) - timedelta(days=95)).replace(day=1)
        fim = hoje + timedelta(days=21)
        professores = self.professores(Group.objects.get(name=settings.GRUPO_PROFESSORES))
        reservas = self._reservas_realistas(inicio, fim, professores, sorteio)
        respostas = self._respostas_de_uso(professores, sorteio)
        chamados = self._chamados(inicio, professores, sorteio)
        self.stdout.write(self.style.SUCCESS(
            f'Apresentação pronta: {reservas} reservas de {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}, '
            f'{respostas} respostas de uso e {chamados} chamados das salas.'))
        self.stdout.write('Para remover: python manage.py popular_demo --limpar')

    def _reservas_realistas(self, inicio, fim, professores, sorteio):
        hoje = timezone.localdate()
        pesos = [len(professores) - n for n in range(len(professores))]
        turmas_do_ano = {}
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
            aulas = AULAS_POR_AMBIENTE.get(ambiente.codigo, AULAS) + ['Atividade', 'Edify Play', 'Avaliar']
            for data in dias:
                if (data, ambiente.pk) in bloqueados:
                    continue
                turmas = turmas_do_ano.setdefault(data.year, list(Turma.objects.filter(ativo=True, ano=data.year))
                                                  or list(Turma.objects.filter(ativo=True)))
                if not turmas:
                    continue
                fator = PERFIL['dia_semana'][data.weekday()] * (PERFIL['longe'] if data > hoje + timedelta(days=7) else 1)
                for horario in horarios:
                    if (data, ambiente.pk, horario.pk) in ocupados:
                        continue
                    if sorteio.random() < min(0.97, base * PERFIL['turno'].get(horario.turno, 1) * fator):
                        professor = sorteio.choices(professores, weights=pesos)[0]
                        novas.append(Agendamento(
                            usuario=professor, professor=professor.get_full_name(), data=data, ambiente=ambiente,
                            horario=horario, turma=sorteio.choice(turmas), aula=sorteio.choice(aulas)))
        Agendamento.objects.bulk_create(novas, batch_size=300)
        return len(novas)

    def _respostas_de_uso(self, professores, sorteio):
        """Aulas que já terminaram: a maioria com check-in, algumas "Não utilizado"; as dos últimos dias, mais sem resposta"""
        hoje = timezone.localdate()
        mudadas = []
        for reserva in Agendamento.objects.filter(usuario__in=professores).passados().filter(uso=''):
            sem_resposta = 0.45 if (hoje - reserva.data).days <= 3 else 0.10
            sorte = sorteio.random()
            if sorte < sem_resposta:
                continue
            reserva.uso = Agendamento.NAO_USOU if sorte < sem_resposta + 0.09 else Agendamento.USOU
            mudadas.append(reserva)
        Agendamento.objects.bulk_update(mudadas, ['uso'], batch_size=300)
        return len(mudadas)

    def _equipe(self):
        grupo = Group.objects.get(name=settings.GRUPO_TECNOLOGIA)
        equipe = []
        for username, nome, sobrenome in EQUIPE_TE:
            email = f'{username}@exemplo.invalid'
            usuario, criado = User.objects.get_or_create(
                username=email, defaults={'first_name': nome, 'last_name': sobrenome, 'email': email})
            if criado:
                usuario.set_unusable_password()
                usuario.save()
                usuario.groups.add(grupo)
            equipe.append(usuario)
        return equipe

    def _salas(self):
        salas = list(SalaDeAula.objects.filter(ativa=True))
        if not salas:
            salas = criar_salas_da_escola()
        return salas

    def _salas_das_turmas(self, salas):
        """Cada turma do ano sem sala ganha uma sala do mesmo segmento (em rodízio), para o Registrar atendimento
        mostrar a sala ao lado da turma"""
        from ...models import ano_atual, ordem_natural
        por_segmento = {}
        for sala in sorted(salas, key=lambda s: ordem_natural(s.nome)):
            por_segmento.setdefault(sala.segmento_id, []).append(sala)
        turmas = sorted(Turma.objects.filter(ano=ano_atual(), sala__isnull=True), key=lambda t: ordem_natural(t.nome))
        contagem = {}
        for turma in turmas:
            opcoes = por_segmento.get(turma.segmento_id) or salas
            n = contagem.get(turma.segmento_id, 0)
            turma.sala = opcoes[n % len(opcoes)]
            contagem[turma.segmento_id] = n + 1
        Turma.objects.bulk_update(turmas, ['sala'])

    def _chamados(self, inicio, professores, sorteio):
        """Chamados das salas ao longo do período: quase todos resolvidos (com quem atendeu e quanto tempo levou),
        alguns em aberto hoje, um deles impedindo a aula"""
        from datetime import datetime, time

        from ...services import sla
        from ...sugestoes_chamados import PROBLEMAS, SOLUCOES, SOLUCOES_GERAIS
        equipe = self._equipe()
        salas = self._salas()
        self._salas_das_turmas(salas)
        agora = timezone.now()
        hoje = timezone.localdate()
        tipos = list(PESOS_EQUIPAMENTO)
        pesos = list(PESOS_EQUIPAMENTO.values())
        dias = [inicio + timedelta(days=n) for n in range((hoje - inicio).days + 1)]
        dias = [d for d in dias if d.weekday() < 5]
        criados = 0

        def criar(aberto_em, tipo, impede, situacao, responsavel=None, minutos_assumir=0, minutos_resolver=0):
            professor = sorteio.choice(professores)
            chamado = Chamado(
                sala=sorteio.choice(salas), tipo=tipo, impede_aula=impede, professor=professor.get_full_name(),
                aberto_por=professor, rede=REDE_DEMO, situacao=situacao,
                descricao=sorteio.choice(PROBLEMAS.get(tipo) or ['Não funciona']))
            sla.definir_prazos(chamado, agora=aberto_em)
            if responsavel:
                chamado.responsavel = responsavel
                chamado.assumido_em = aberto_em + timedelta(minutes=minutos_assumir)
            if situacao == Chamado.RESOLVIDO:
                chamado.concluido_em = aberto_em + timedelta(minutes=minutos_resolver)
                chamado.solucao = sorteio.choice((SOLUCOES.get(tipo) or []) + SOLUCOES_GERAIS)
                chamado.incidente = sorteio.choices([c for c, _ in Chamado.INCIDENTES], weights=[5, 4, 1])[0]
            chamado.save()
            Chamado.objects.filter(pk=chamado.pk).update(aberto_em=aberto_em)
            historico = [HistoricoChamado(chamado=chamado, autor=professor, situacao=Chamado.ABERTO, texto='Chamado aberto pelo QR da sala.')]
            if responsavel:
                historico.append(HistoricoChamado(chamado=chamado, autor=responsavel, situacao=Chamado.EM_ATENDIMENTO,
                                                  texto=f'Assumido por {responsavel.get_full_name()}.'))
            if situacao == Chamado.RESOLVIDO:
                historico.append(HistoricoChamado(chamado=chamado, autor=responsavel, situacao=Chamado.RESOLVIDO, texto=chamado.solucao))
            HistoricoChamado.objects.bulk_create(historico)
            quandos = [aberto_em, chamado.assumido_em or aberto_em, chamado.concluido_em or aberto_em]
            for item, quando in zip(HistoricoChamado.objects.filter(chamado=chamado).order_by('pk'), quandos):
                HistoricoChamado.objects.filter(pk=item.pk).update(quando=quando)
            return chamado

        # Resolvidos, espalhados pelo período (mais no começo da manhã e da tarde, quando as aulas começam)
        for data in dias:
            for _ in range(sorteio.choices([0, 1, 2], weights=[4, 4, 2])[0]):
                hora = sorteio.choice([7, 7, 8, 9, 10, 13, 13, 14, 15, 16])
                aberto_em = timezone.make_aware(datetime.combine(data, time(hora, sorteio.randint(0, 50))))
                if aberto_em > agora - timedelta(hours=3):
                    continue
                impede = sorteio.random() < 0.25
                assumir = sorteio.randint(2, 12) if impede else sorteio.randint(5, 45)
                criar(aberto_em, sorteio.choices(tipos, weights=pesos)[0], impede, Chamado.RESOLVIDO,
                      sorteio.choice(equipe), assumir, assumir + sorteio.randint(5, 70))
                criados += 1
        # Em aberto agora: dois esperando alguém (um impede a aula) e um em atendimento
        for minutos, tipo, impede, situacao in ((25, 'projetor', True, Chamado.ABERTO), (70, 'internet', False, Chamado.ABERTO),
                                                (40, 'hdmi', False, Chamado.EM_ATENDIMENTO)):
            responsavel = equipe[0] if situacao == Chamado.EM_ATENDIMENTO else None
            criar(agora - timedelta(minutes=minutos), tipo, impede, situacao, responsavel, 10)
            criados += 1
        return criados

