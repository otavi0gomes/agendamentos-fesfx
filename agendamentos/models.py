from datetime import datetime, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Ambiente(models.Model):
    """Espaço que pode ser reservado (laboratório, sala, anfiteatro...)"""

    codigo = models.SlugField(max_length=20, unique=True, help_text='Identificador curto, ex.: LAB_INFO')
    nome = models.CharField(max_length=100)
    capacidade = models.PositiveIntegerField(null=True, blank=True)
    descricao = models.TextField(blank=True)
    ativo = models.BooleanField(default=True, help_text='Ambientes inativos não aparecem para novas reservas')

    class Meta:
        ordering = ['nome']
        verbose_name = 'ambiente'
        verbose_name_plural = 'ambientes'

    def __str__(self):
        return self.nome


class Horario(models.Model):
    """Faixa de aula dentro de um turno (ex.: 07:00 às 07:50)"""

    MATUTINO = 'MATUTINO'
    VESPERTINO = 'VESPERTINO'
    NOTURNO = 'NOTURNO'
    TURNO_CHOICES = [
        (MATUTINO, 'Matutino'),
        (VESPERTINO, 'Vespertino'),
        (NOTURNO, 'Noturno'),
    ]

    turno = models.CharField(max_length=10, choices=TURNO_CHOICES)
    inicio = models.TimeField()
    fim = models.TimeField()
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ['inicio']
        verbose_name = 'horário'
        verbose_name_plural = 'horários'
        constraints = [
            models.UniqueConstraint(fields=['inicio', 'fim'], name='horario_unico'),
            models.CheckConstraint(condition=Q(fim__gt=models.F('inicio')), name='horario_fim_apos_inicio'),
        ]

    def __str__(self):
        return f'{self.inicio:%H:%M} às {self.fim:%H:%M}'

    @property
    def codigo(self):
        """Formato antigo usado no sistema (07:00-07:50)"""
        return f'{self.inicio:%H:%M}-{self.fim:%H:%M}'


def ano_atual():
    return timezone.localdate().year


# Cores das etiquetas de segmento (cada uma tem a sua classe etiqueta-cor-<valor> no CSS)
CORES = [
    ('azul', 'Azul'), ('rosa', 'Rosa'), ('verde', 'Verde'), ('laranja', 'Laranja'),
    ('roxo', 'Roxo'), ('amarelo', 'Amarelo'), ('vermelho', 'Vermelho'), ('cinza', 'Cinza'),
]


class Segmento(models.Model):
    """Etapa de ensino (EF I, EF II, EM). Cada turma pertence a um segmento."""

    codigo = models.CharField(max_length=10, unique=True, help_text='Código interno (ex.: EF_I)')
    nome = models.CharField(max_length=50, unique=True, help_text='Como aparece no sistema (ex.: EF I)')
    # Nos relatórios, no PDF e na planilha aparece por extenso (vazio: o nome curto)
    nome_completo = models.CharField('nome por extenso', max_length=80, blank=True,
                                     help_text='Como aparece nos relatórios e no PDF (ex.: Ensino Fundamental 1)')
    ordem = models.PositiveSmallIntegerField(default=0, help_text='Posição nas listas (menor primeiro)')
    cor = models.CharField(max_length=10, choices=CORES, default='azul', help_text='Cor da etiqueta do segmento')
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ['ordem', 'nome']
        verbose_name = 'segmento'
        verbose_name_plural = 'segmentos'

    def __str__(self):
        return self.nome

    @property
    def por_extenso(self):
        """Para relatórios: "Ensino Fundamental 1" (ou o nome curto, se não houver o por extenso)"""
        return self.nome_completo or self.nome


class Turma(models.Model):
    """Turma da escola num ano letivo (ex.: 71 de 2026). O segmento da reserva vem da turma.

    O mesmo código pode existir em anos diferentes ("71" de 2026 e "71" de 2027):
    cada reserva fica com a turma do seu ano, e o histórico não muda na virada do ano.
    """

    nome = models.CharField(max_length=50)
    ano = models.PositiveSmallIntegerField('ano letivo', default=ano_atual)
    segmento = models.ForeignKey(Segmento, on_delete=models.PROTECT, related_name='turmas')
    ativo = models.BooleanField(default=True, help_text='Turmas inativas não aparecem para novas reservas')
    # Sala de aula da turma (opcional): no Registrar atendimento, escolher a turma manda o chamado para esta sala
    sala = models.ForeignKey('SalaDeAula', on_delete=models.SET_NULL, null=True, blank=True, related_name='turmas')

    class Meta:
        ordering = ['ano', 'segmento__ordem', 'nome']
        constraints = [models.UniqueConstraint(fields=['nome', 'ano'], name='turma_unica_por_ano')]
        verbose_name = 'turma'
        verbose_name_plural = 'turmas'

    def __str__(self):
        return self.nome


class DiaSemAula(models.Model):
    """Data em que a escola não abre (feriado, recesso, férias). Domingo já é fechado por padrão.

    Com um ambiente, só ele fica fechado nesse dia (ex.: laboratório em manutenção).
    """

    data = models.DateField()
    descricao = models.CharField('descrição', max_length=100, help_text='Ex.: Feriado de Tiradentes, Recesso escolar')
    ambiente = models.ForeignKey(
        Ambiente, on_delete=models.CASCADE, null=True, blank=True, related_name='dias_bloqueados',
        help_text='Vazio: a escola toda fecha. Com um ambiente: só ele fica indisponível (ex.: manutenção).',
    )

    class Meta:
        ordering = ['data', 'ambiente__nome']
        verbose_name = 'dia sem aula'
        verbose_name_plural = 'dias sem aula'
        constraints = [
            models.UniqueConstraint(fields=['data', 'ambiente'], name='dia_sem_aula_unico_por_ambiente'),
        ]

    def __str__(self):
        onde = f' ({self.ambiente.nome})' if self.ambiente_id else ''
        return f'{self.data:%d/%m/%Y}{onde} — {self.descricao}'


class Configuracao(models.Model):
    """Regras ajustáveis pela tela Configurações. Uma linha só (pk=1); ver config.py."""

    reserva_max_dias = models.PositiveSmallIntegerField(
        'antecedência máxima (dias)', default=60,
        help_text='Até quantos dias à frente professores e coordenação podem reservar. 0 = sem limite. '
                  'A Tecnologia Educacional não tem limite.',
    )
    horario_bloqueia_ao_iniciar = models.BooleanField(
        'bloquear o horário quando a aula começa', default=True,
        help_text='Desmarcado: o horário de hoje aceita reserva até a aula terminar.',
    )
    dias_fechados = models.CharField('dias da semana sem aula', max_length=20, default='6', blank=True)
    ambiente_padrao = models.ForeignKey(
        Ambiente, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
        verbose_name='ambiente padrão', help_text='Já vem escolhido na nova reserva de quem ainda não reservou.',
    )
    noturno_ativo = models.BooleanField(
        'turno da noite disponível', default=True,
        help_text='Desmarcado: os horários da noite somem da nova reserva, da Agenda e da página pública. '
                  'As reservas da noite que já existem continuam valendo.',
    )
    lembrete_vespera = models.BooleanField(
        'lembrete na véspera', default=True,
        help_text='Cada professor recebe por e-mail, na véspera, as reservas do próximo dia de aula, '
                  'com o convite para o calendário. Precisa da tarefa diária ligada no servidor.',
    )
    resumo_semanal = models.BooleanField(
        'resumo da semana', default=True,
        help_text='No domingo, cada professor recebe por e-mail as reservas da semana que começa, '
                  'com o convite para o calendário. Precisa da tarefa diária ligada no servidor.',
    )
    backup_por_email = models.BooleanField(
        'enviar o backup por e-mail', default=True,
        help_text='Depois do backup diário, uma cópia compactada vai para o e-mail de cada conta da Tecnologia Educacional, '
                  'para ter o banco guardado fora do servidor. O arquivo traz todas as contas: guarde o e-mail com cuidado.',
    )
    confirmar_uso_no_login = models.BooleanField(
        'pedir a confirmação de uso ao entrar', default=True,
        help_text='Quem tem aulas dos últimos 14 dias sem check-in nem "Não utilizado" vê o card "Confirme o uso" ao entrar '
                  'e só segue depois de responder.',
    )
    agenda_publica = models.BooleanField(
        'mostrar os horários sem login', default=True,
        help_text='Página "Horários dos ambientes": qualquer pessoa vê o que está livre ou ocupado '
                  '(sem turma, aula nem professor). Para reservar, precisa entrar.',
    )
    chamado_assumir_urgente = models.PositiveSmallIntegerField(
        'assumir chamado que impede a aula em (minutos de aula)', default=15,
        validators=[MinValueValidator(5), MaxValueValidator(240)],
        help_text='De 5 a 240. O prazo para resolver é o fim do turno.',
    )
    chamado_assumir_normal = models.PositiveSmallIntegerField(
        'assumir os demais chamados em (minutos de aula)', default=120,
        validators=[MinValueValidator(15), MaxValueValidator(1440)],
        help_text='De 15 a 1440 (120 = 2 horas de aula).',
    )
    chamado_resolver_dias = models.PositiveSmallIntegerField(
        'resolver os demais chamados em (dias de aula)', default=3,
        validators=[MinValueValidator(1), MaxValueValidator(30)],
        help_text='Até o fim desse dia de aula, contado a partir do dia seguinte à abertura. De 1 a 30.',
    )
    atualizado_em = models.DateTimeField(auto_now=True)
    atualizado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')

    class Meta:
        verbose_name = 'configuração'
        verbose_name_plural = 'configurações'

    def __str__(self):
        return 'Configurações do sistema'

    def lista_dias_fechados(self):
        return tuple(sorted(int(d) for d in self.dias_fechados.split(',') if d.strip().isdigit()))


    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
        from .config import esquecer
        esquecer()


class PerfilUsuario(models.Model):
    """Dados extras da conta que o User do Django não tem"""

    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    # Na reserva, a pessoa vê só estas turmas (nenhuma marcada: todas)
    turmas = models.ManyToManyField(
        Turma, blank=True, related_name='perfis',
        help_text='Na nova reserva aparecem só estas turmas. Nenhuma marcada: todas.',
    )
    email_confirmado = models.BooleanField(
        default=True,
        help_text='Contas criadas pelo cadastro só entram depois de confirmar o e-mail com um código',
    )
    # Preferências de e-mail (tela Meu perfil)
    receber_lembrete = models.BooleanField(
        'lembrete na véspera e resumo da semana', default=True,
        help_text='E-mail na véspera com as reservas do próximo dia de aula e, no domingo, as reservas da semana.',
    )
    receber_avisos = models.BooleanField(
        'avisos de alteração', default=True,
        help_text='E-mail quando outra pessoa cria, altera, passa ou exclui uma reserva sua.',
    )
    # Calendário por assinatura: endereço secreto que o Google Agenda ou o Outlook acompanham
    token_calendario = models.CharField(max_length=43, blank=True, db_index=True, editable=False)

    class Meta:
        verbose_name = 'perfil de usuário'
        verbose_name_plural = 'perfis de usuário'

    def __str__(self):
        return f'Perfil de {self.usuario}'

    @classmethod
    def de(cls, usuario):
        """Perfil do usuário; contas antigas, sem perfil, contam como e-mail já confirmado"""
        perfil, _ = cls.objects.get_or_create(usuario=usuario)
        return perfil


class CodigoVerificacao(models.Model):
    """Código de 6 dígitos enviado por e-mail: segunda etapa do login (MFA),
    confirmação do e-mail no cadastro ou confirmação de um e-mail novo no perfil.

    Só o hash do código é guardado. Cada código vale por alguns minutos, pode
    ser usado uma vez e aceita um número limitado de tentativas.
    """

    LOGIN = 'login'
    CADASTRO = 'cadastro'
    TROCA_EMAIL = 'email'
    FINALIDADES = [
        (LOGIN, 'Login'),
        (CADASTRO, 'Confirmação do cadastro'),
        (TROCA_EMAIL, 'Troca de e-mail'),
    ]

    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='codigos_verificacao')
    finalidade = models.CharField(max_length=10, choices=FINALIDADES, default=LOGIN)
    destino = models.EmailField(blank=True, help_text='Para onde o código foi enviado (na troca, o e-mail novo)')
    codigo_hash = models.CharField(max_length=64)
    criado_em = models.DateTimeField(auto_now_add=True)
    expira_em = models.DateTimeField()
    tentativas = models.PositiveSmallIntegerField(default=0)
    usado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-criado_em']
        indexes = [models.Index(fields=['usuario', 'criado_em'], name='codigo_usuario_criado')]
        verbose_name = 'código de verificação'
        verbose_name_plural = 'códigos de verificação'

    def __str__(self):
        return f'Código de {self.usuario} ({self.criado_em:%d/%m/%Y %H:%M})'


class AgendamentoQuerySet(models.QuerySet):
    def _agora(self, agora=None):
        return timezone.localtime(agora) if agora else timezone.localtime()

    def passados(self, agora=None):
        """Agendamentos cuja aula já terminou"""
        agora = self._agora(agora)
        return self.filter(Q(data__lt=agora.date()) | Q(data=agora.date(), horario__fim__lte=agora.time()))

    def futuros(self, agora=None):
        """Agendamentos que ainda vão acontecer ou estão em andamento"""
        agora = self._agora(agora)
        return self.filter(Q(data__gt=agora.date()) | Q(data=agora.date(), horario__fim__gt=agora.time()))

    def nao_comecaram(self, agora=None):
        """Agendamentos cuja aula ainda não começou (sem as que estão acontecendo agora)"""
        agora = self._agora(agora)
        return self.filter(Q(data__gt=agora.date()) | Q(data=agora.date(), horario__inicio__gt=agora.time()))

    def com_relacionados(self):
        return self.select_related('ambiente', 'horario', 'usuario', 'turma__segmento')


class Agendamento(models.Model):
    NENHUMA = 'NENHUMA'
    DIARIA = 'DIARIA'
    SEMANAL = 'SEMANAL'
    RECORRENCIA_CHOICES = [
        (NENHUMA, 'Não recorrente'),
        (DIARIA, 'Diária'),
        (SEMANAL, 'Semanal'),
    ]

    # Excluir a conta não apaga o histórico: a reserva fica sem dono, mas mantém o nome em "professor"
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='agendamentos', null=True, blank=True)
    data = models.DateField()
    ambiente = models.ForeignKey(Ambiente, on_delete=models.PROTECT, related_name='agendamentos')
    horario = models.ForeignKey(Horario, on_delete=models.PROTECT, related_name='agendamentos')
    professor = models.CharField(max_length=100)
    turma = models.ForeignKey(Turma, on_delete=models.PROTECT, related_name='agendamentos')
    aula = models.CharField(max_length=100)
    # O que o professor vai precisar (projetor, programa instalado...): a equipe vê para deixar pronto
    observacao = models.CharField('observação', max_length=300, blank=True, default='')
    # Pedido: o professor reservou depois do prazo (prazo_reserva.py) e a Tecnologia Educacional ou o
    # administrador precisa aprovar no Painel de controle. Enquanto isso, o horário fica preso para ele.
    aguardando_aprovacao = models.BooleanField('aguardando aprovação', default=False, db_index=True)
    recorrencia = models.CharField(
        max_length=10, choices=RECORRENCIA_CHOICES, default=NENHUMA, verbose_name='Recorrência'
    )
    serie = models.UUIDField(
        null=True, blank=True, db_index=True,
        help_text='Agendamentos criados juntos por recorrência compartilham o mesmo valor',
    )
    # Usei / Não usei: o professor confirma depois da aula
    USOU = 'USOU'
    NAO_USOU = 'NAO_USOU'
    USO_CHOICES = [(USOU, 'Check-in feito'), (NAO_USOU, 'Não utilizado')]
    uso = models.CharField('uso', max_length=10, choices=USO_CHOICES, blank=True, default='')
    uso_em = models.DateTimeField(null=True, blank=True)
    uso_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    criado_em = models.DateTimeField(auto_now_add=True, null=True)
    atualizado_em = models.DateTimeField(auto_now=True, null=True)

    objects = AgendamentoQuerySet.as_manager()

    class Meta:
        ordering = ['data', 'horario__inicio']
        verbose_name = 'agendamento'
        verbose_name_plural = 'agendamentos'
        constraints = [
            models.UniqueConstraint(fields=['data', 'ambiente', 'horario'], name='agendamento_unico_por_horario'),
        ]
        indexes = [
            models.Index(fields=['usuario', 'data'], name='agendamento_usuario_data'),
            models.Index(fields=['data', 'ambiente'], name='agendamento_data_ambiente'),
        ]

    def __str__(self):
        return f'{self.data:%d/%m/%Y} - {self.ambiente} - {self.horario}'

    @property
    def turno(self):
        return self.horario.turno

    def get_turno_display(self):
        return self.horario.get_turno_display()

    @property
    def segmento(self):
        """O segmento vem da turma"""
        return self.turma.segmento

    def get_segmento_display(self):
        return self.turma.segmento.nome

    def get_segmento_extenso(self):
        """Para relatórios, PDF e planilha: o segmento por extenso"""
        return self.turma.segmento.por_extenso

    @property
    def inicio(self):
        return timezone.make_aware(datetime.combine(self.data, self.horario.inicio))

    @property
    def fim(self):
        return timezone.make_aware(datetime.combine(self.data, self.horario.fim))

    @property
    def eh_hoje(self):
        return self.data == timezone.localdate()

    @property
    def eh_amanha(self):
        return self.data == timezone.localdate() + timedelta(days=1)

    @property
    def numero(self):
        """O número interno da reserva, o mesmo do banco de dados (aparece como #245)"""
        return self.pk

    @property
    def ja_passou(self):
        return self.fim <= timezone.now()

    @property
    def ja_comecou(self):
        return self.inicio <= timezone.now()

    def clean(self):
        super().clean()
        if self.data and self.data < timezone.localdate() and not self.pk:
            raise ValidationError({'data': 'A data não pode estar no passado.'})


class HistoricoReserva(models.Model):
    """Quem criou, alterou, passou para outro professor, excluiu ou restaurou uma reserva"""

    CRIADA, ALTERADA, TRANSFERIDA, EXCLUIDA, RESTAURADA = 'criada', 'alterada', 'transferida', 'excluida', 'restaurada'
    TROCADA = 'trocada'
    ACOES = [
        (CRIADA, 'Criada'), (ALTERADA, 'Alterada'), (TRANSFERIDA, 'Passada para outro professor'),
        (EXCLUIDA, 'Excluída'), (RESTAURADA, 'Restaurada'), (TROCADA, 'Trocada com outro professor'),
    ]

    # Continua no histórico depois que a reserva é excluída (a ligação fica vazia)
    agendamento = models.ForeignKey(Agendamento, on_delete=models.SET_NULL, null=True, blank=True, related_name='historico')
    # O número interno da reserva (#245). Diferente da ligação acima, continua depois que ela é excluída
    numero_reserva = models.PositiveBigIntegerField('nº da reserva', null=True, blank=True, db_index=True)
    acao = models.CharField('ação', max_length=12, choices=ACOES)
    reserva = models.CharField('reserva', max_length=300, help_text='Como a reserva estava, em texto')
    detalhes = models.TextField(blank=True, help_text='O que mudou')
    autor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    autor_nome = models.CharField('quem fez', max_length=150)
    quando = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-quando', '-pk']
        verbose_name = 'alteração de reserva'
        verbose_name_plural = 'histórico de alterações'

    def __str__(self):
        return f'{timezone.localtime(self.quando):%d/%m/%Y %H:%M} · {self.get_acao_display()} · {self.reserva}'


class EventoSeguranca(models.Model):
    """Registro de segurança (Configurações → Segurança): entradas, falhas, bloqueios, backups etc.
    Guardado por 180 dias; a tarefa diária apaga o mais antigo."""

    ENTRADA = 'entrada'
    FALHA = 'falha'
    BLOQUEIO = 'bloqueio'
    CODIGO_ERRADO = 'codigo_errado'
    SENHA_PEDIDA = 'senha_pedida'
    VER_COMO = 'ver_como'
    BACKUP = 'backup'
    CONTA = 'conta'
    CHAMADO = 'chamado'
    TIPOS = [
        (ENTRADA, 'Entrou no sistema'),
        (FALHA, 'Senha errada'),
        (BLOQUEIO, 'Bloqueado por tentativas'),
        (CODIGO_ERRADO, 'Código de acesso errado'),
        (SENHA_PEDIDA, 'Pediu nova senha'),
        (VER_COMO, 'Ver como'),
        (BACKUP, 'Baixou o backup'),
        (CONTA, 'Conta alterada'),
        (CHAMADO, 'Chamado excluído ou rede bloqueada'),
    ]
    DIAS_GUARDADOS = 180

    quando = models.DateTimeField(auto_now_add=True, db_index=True)
    tipo = models.CharField(max_length=20, choices=TIPOS, db_index=True)
    usuario = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='eventos_seguranca',
                                help_text='Quem fez (vazio quando a pessoa não entrou)')
    alvo = models.CharField(max_length=150, blank=True, help_text='E-mail digitado ou conta afetada')
    detalhe = models.CharField(max_length=200, blank=True)
    ip = models.CharField('endereço de internet', max_length=45, blank=True)

    class Meta:
        ordering = ['-quando']
        verbose_name = 'evento de segurança'
        verbose_name_plural = 'registro de segurança'

    def __str__(self):
        return f'{self.quando:%d/%m/%Y %H:%M} {self.get_tipo_display()} {self.alvo}'


DIAS_CURTOS = ['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom']


def _codigo_da_sala():
    """Código curto e difícil de adivinhar para o endereço do QR da sala (/s/CODIGO/)"""
    import secrets
    letras = 'abcdefghjkmnpqrstuvwxyz23456789'
    return ''.join(secrets.choice(letras) for _ in range(8))


class SalaDeAula(models.Model):
    """Sala de aula (Sala 1, Sala 2...) para os chamados. Não é reservável: não é um Ambiente."""

    # O nome se repete entre segmentos (cada prédio tem a sua numeração: Sala 5 do EF I e Sala 5 do EF II)
    nome = models.CharField(max_length=60)
    codigo = models.SlugField(max_length=20, unique=True, default=_codigo_da_sala,
                              help_text='Vai no endereço do QR; muda só ao gerar um novo QR')
    ativa = models.BooleanField(default=True, help_text='Sala desativada não recebe chamados')
    # Segmento da sala (EF I, EF II, EM...): agrupa as salas e filtra os chamados no Painel. Opcional.
    segmento = models.ForeignKey('Segmento', on_delete=models.SET_NULL, null=True, blank=True, related_name='salas')
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nome']
        constraints = [models.UniqueConstraint(fields=['nome', 'segmento'], name='sala_unica_por_segmento')]
        verbose_name = 'sala de aula'
        verbose_name_plural = 'salas de aula'

    def __str__(self):
        return self.nome

    @property
    def nome_com_segmento(self):
        """Para listas e textos fora da tela de salas, onde "Sala 5" sozinha seria ambígua"""
        return f'{self.nome} · {self.segmento.nome}' if self.segmento_id else self.nome

    def novo_codigo(self):
        """Troca o código: a placa antiga para de funcionar"""
        codigo = _codigo_da_sala()
        while SalaDeAula.objects.filter(codigo=codigo).exists():
            codigo = _codigo_da_sala()
        self.codigo = codigo
        self.save(update_fields=['codigo'])


def ordem_natural(texto):
    """Chave para ordenar 'Sala 2' antes de 'Sala 10'"""
    import re
    return [int(parte) if parte.isdigit() else parte.lower() for parte in re.split(r'(\d+)', texto)]


def turma_unica_da_sala(sala, ano=None):
    """Para o chamado pelo QR: a turma da sala, se houver só uma ativa no ano letivo (manhã e tarde na mesma sala,
    ou nenhuma: None, porque não dá para saber qual estava lá)"""
    turmas = list(Turma.objects.filter(sala=sala, ano=ano or ano_atual(), ativo=True)[:2])
    return turmas[0] if len(turmas) == 1 else None


def turmas_das_salas(salas_e_anos):
    """{(sala_id, ano): "71 / 72"}: as turmas ativas de cada sala no ano, para o chamado sem turma gravada"""
    pares = set(salas_e_anos)
    if not pares:
        return {}
    nomes = {}
    consulta = Turma.objects.filter(ativo=True, sala_id__in={s for s, _ in pares}, ano__in={a for _, a in pares})
    for turma in sorted(consulta, key=lambda t: ordem_natural(t.nome)):
        nomes.setdefault((turma.sala_id, turma.ano), []).append(turma.nome)
    return {par: ' / '.join(nomes.get(par, [])) for par in pares}


class Chamado(models.Model):
    """Problema relatado numa sala de aula pelo QR (com ou sem login)"""

    ABERTO = 'aberto'
    EM_ATENDIMENTO = 'atendimento'
    AGUARDANDO = 'aguardando'
    RESOLVIDO = 'resolvido'
    FECHADO = 'fechado'
    SITUACOES = [
        (ABERTO, 'Aberto'),
        (EM_ATENDIMENTO, 'Em atendimento'),
        (AGUARDANDO, 'Aguardando'),
        (RESOLVIDO, 'Resolvido'),
        (FECHADO, 'Fechado sem resolver'),
    ]
    EM_ABERTO = (ABERTO, EM_ATENDIMENTO, AGUARDANDO)

    # Os equipamentos que o professor escolhe no formulário do QR (lista da equipe de Tecnologia Educacional)
    # Os mais usados primeiro (Cabo HDMI, Notebook, Projetor, Internet e Lousa Digital)
    TIPOS_ATUAIS = [
        ('hdmi', 'Cabo HDMI'),
        ('notebook', 'Notebook'),
        ('projetor', 'Projetor'),
        ('internet', 'Internet'),
        ('lousa', 'Lousa Digital'),
        ('amplificador', 'Amplificador de Áudio'),
        ('interface_audio', 'Interface de áudio'),
        ('usb', 'Extensor USB'),
        ('webcam', 'Webcam'),
        ('software', 'Programas'),
        ('outro', 'Outro'),
    ]
    # Tipos da primeira lista: não aparecem mais no formulário, mas os chamados antigos continuam com o nome certo
    TIPOS_ANTIGOS = [
        ('computador', 'Computador'),
        ('som', 'Som'),
        ('ar', 'Ar-condicionado'),
        ('mobilia', 'Mobília'),
    ]
    TIPOS = TIPOS_ATUAIS + TIPOS_ANTIGOS
    TAMANHO_DESCRICAO = 1000

    sala = models.ForeignKey(SalaDeAula, on_delete=models.PROTECT, related_name='chamados')
    # Turma da sala na hora do chamado (10/12/2026): a escolhida no Registrar atendimento ou, pelo QR, a única turma
    # da sala no ano; vazia quando a sala tem mais de uma turma ou nenhuma (o relatório mostra as turmas da sala)
    turma = models.ForeignKey('Turma', on_delete=models.SET_NULL, null=True, blank=True, related_name='chamados')
    tipo = models.CharField(max_length=20, choices=TIPOS)
    descricao = models.TextField('o que aconteceu', max_length=TAMANHO_DESCRICAO, blank=True)  # opcional (04/12/2026)
    impede_aula = models.BooleanField('impede a aula', default=False)
    professor = models.CharField('professor', max_length=100, help_text='Nome informado no formulário')
    aberto_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='chamados_abertos',
                                   help_text='Vazio quando foi aberto sem login')
    rede = models.CharField(max_length=64, blank=True, db_index=True,
                            help_text='Endereço de internet embaralhado (para o limite e o bloqueio)')
    situacao = models.CharField(max_length=20, choices=SITUACOES, default=ABERTO, db_index=True)
    responsavel = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='chamados_atendidos')
    aberto_em = models.DateTimeField(auto_now_add=True, db_index=True)
    concluido_em = models.DateTimeField(null=True, blank=True)
    solucao = models.TextField('o que foi feito', blank=True)
    # Tipo de incidente: a classificação da equipe (Usuário, Técnico ou Manutenção), escolhida ao abrir (equipe logada)
    # e ao resolver. O equipamento continua no "tipo".
    INCIDENTE_USUARIO, INCIDENTE_TECNICO, INCIDENTE_MANUTENCAO = 'usuario', 'tecnico', 'manutencao'
    INCIDENTES = [
        (INCIDENTE_USUARIO, 'Usuário'),
        (INCIDENTE_TECNICO, 'Técnico'),
        (INCIDENTE_MANUTENCAO, 'Manutenção'),
    ]
    incidente = models.CharField('tipo de incidente', max_length=12, choices=INCIDENTES, blank=True,
                                 help_text='Classificação da equipe: Usuário, Técnico ou Manutenção')
    # Prazos (SLA), contados só no horário escolar (services/sla.py)
    prazo_assumir = models.DateTimeField(null=True, blank=True)
    prazo_resolver = models.DateTimeField(null=True, blank=True)
    assumido_em = models.DateTimeField(null=True, blank=True, help_text='Quando alguém da equipe assumiu pela primeira vez')
    pausado_em = models.DateTimeField(null=True, blank=True, help_text='Desde quando está em Aguardando')
    atraso_avisado_para = models.DateTimeField(
        null=True, blank=True, help_text='O prazo vencido que já foi avisado por e-mail e push (um aviso por prazo)')

    class Meta:
        ordering = ['-aberto_em']
        verbose_name = 'chamado'
        verbose_name_plural = 'chamados'

    def __str__(self):
        return f'Chamado nº {self.pk} · {self.sala}'

    @property
    def em_aberto(self):
        return self.situacao in self.EM_ABERTO

    def save(self, *args, **kwargs):
        if self._state.adding and self.prazo_resolver is None and self.prazo_assumir is None:
            from .services.sla import definir_prazos
            definir_prazos(self)
        super().save(*args, **kwargs)

    def prazo_atual(self, agora=None):
        """O próximo prazo para mostrar no painel: {'texto', 'estado'} (ok, perto, atrasado, pausado) ou None"""
        if not self.em_aberto:
            return None
        if self.situacao == self.AGUARDANDO:
            return {'texto': 'Pausado (aguardando)', 'estado': 'pausado'}
        agora = agora or timezone.now()
        assumir = self.assumido_em is None and self.prazo_assumir is not None
        alvo = self.prazo_assumir if assumir else self.prazo_resolver
        if alvo is None:
            return None
        return self._etiqueta_do_prazo('Assumir' if assumir else 'Resolver', alvo, agora)

    @staticmethod
    def _etiqueta_do_prazo(acao, alvo, agora):
        """'Assumir até 09:00' (ok ou perto, a 30 min) ou 'Assumir: atrasado há 2 horas'; sem ação: 'Até 09:00'"""
        from django.utils.timesince import timesince
        if agora > alvo:
            texto = f'atrasado há {timesince(alvo, agora, depth=1)}'
            return {'texto': f'{acao}: {texto}' if acao else texto.capitalize(), 'estado': 'atrasado'}
        local = timezone.localtime(alvo)
        if local.date() == timezone.localdate():
            quando = f'{local:%H:%M}'
        else:
            quando = f'{DIAS_CURTOS[local.weekday()]} {local:%d/%m %H:%M}'
        estado = 'perto' if alvo - agora <= timedelta(minutes=30) else 'ok'
        return {'texto': f'{acao} até {quando}' if acao else f'Até {quando}', 'estado': estado}

    def etiqueta_prazo(self, etapa, agora=None):
        """A etiqueta de um prazo ('assumir' ou 'resolver') na tela do chamado, no lugar da data:
        cumprido ou não, pausado, atrasado ou "Até 09:00". None quando não há o que mostrar."""
        if etapa == 'assumir':
            prazo, feito = self.prazo_assumir, self.assumido_em
            rotulos = ('Assumido no prazo', 'Assumido fora do prazo')
        else:
            prazo, feito = self.prazo_resolver, self.concluido_em if self.situacao == self.RESOLVIDO else None
            rotulos = ('Resolvido no prazo', 'Resolvido fora do prazo')
        if prazo is None:
            return None
        if feito:
            return {'texto': rotulos[0], 'estado': 'cumprido'} if feito <= prazo else {'texto': rotulos[1], 'estado': 'fora'}
        if not self.em_aberto:
            return None
        if self.situacao == self.AGUARDANDO:
            return {'texto': 'Pausado (aguardando)', 'estado': 'pausado'}
        return self._etiqueta_do_prazo('', prazo, agora or timezone.now())

    @property
    def etiqueta_assumir(self):
        return self.etiqueta_prazo('assumir')

    @property
    def etiqueta_resolver(self):
        return self.etiqueta_prazo('resolver')

    def no_prazo(self, campo):
        """True/False se o prazo ('assumir' ou 'resolver') foi cumprido, ou None se ainda não se sabe"""
        if campo == 'assumir':
            feito, prazo = self.assumido_em, self.prazo_assumir
        else:
            feito = self.concluido_em if self.situacao == self.RESOLVIDO else None
            prazo = self.prazo_resolver
        if not feito or not prazo:
            return None
        return feito <= prazo

    @property
    def no_prazo_assumir(self):
        return self.no_prazo('assumir')

    @property
    def no_prazo_resolver(self):
        return self.no_prazo('resolver')

    @property
    def resumo_curto(self):
        """Uma linha para a notificação, ex.: nº 12 · Sala 5 · Projetor · impede a aula"""
        urgencia = ' · impede a aula' if self.impede_aula else ''
        return f'nº {self.pk} · {self.sala.nome_com_segmento} · {self.get_tipo_display()}{urgencia}'


class HistoricoChamado(models.Model):
    """Cada mudança de um chamado: quem fez, quando e o recado"""

    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE, related_name='historico')
    quando = models.DateTimeField(auto_now_add=True)
    autor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    situacao = models.CharField(max_length=20, choices=Chamado.SITUACOES, blank=True,
                                help_text='A situação depois da mudança (vazio: só um recado)')
    texto = models.TextField(blank=True)

    class Meta:
        ordering = ['quando', 'pk']
        verbose_name = 'histórico do chamado'
        verbose_name_plural = 'históricos dos chamados'


class RedeBloqueada(models.Model):
    """Rede (endereço de internet embaralhado) que não pode mais abrir chamados"""

    rede = models.CharField(max_length=64, unique=True)
    motivo = models.CharField(max_length=200, blank=True)
    bloqueada_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    bloqueada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-bloqueada_em']
        verbose_name = 'rede bloqueada'
        verbose_name_plural = 'redes bloqueadas'


class InscricaoPush(models.Model):
    """Um aparelho (navegador) que recebe as notificações push dos chamados, mesmo com o sistema fechado"""

    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='inscricoes_push')
    endpoint = models.URLField(max_length=700, unique=True)  # MySQL utf8mb4: campo único cabe no índice até 768
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    navegador = models.CharField(max_length=200, blank=True)
    criada_em = models.DateTimeField(auto_now_add=True)
    usada_em = models.DateTimeField(null=True, blank=True, help_text='Último envio que deu certo')

    class Meta:
        ordering = ['-criada_em']
        verbose_name = 'aparelho com notificação push'
        verbose_name_plural = 'aparelhos com notificação push'

    def __str__(self):
        return f'{self.usuario} · {self.navegador or "navegador"}'

    def dados_para_envio(self):
        return {'endpoint': self.endpoint, 'keys': {'p256dh': self.p256dh, 'auth': self.auth}}
