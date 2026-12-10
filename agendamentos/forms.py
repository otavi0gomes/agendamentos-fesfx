from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db.models import Q
from django.forms.models import ModelChoiceIterator
from django.utils import timezone

from datetime import timedelta

from .config import horarios_em_uso, regras
from .dias import MINUTOS_ANTES_DO_FIM, dias_fechados_js, horario_passou, motivo_ambiente_bloqueado, motivo_fechado
from .models import Agendamento, Ambiente, Horario, Segmento, Turma
from .permissoes import turmas_permitidas
from .usuarios import nome_exibicao, normalizar_email, separar_nome, sincronizar_username


def _email_em_uso(email, exceto=None):
   """E-mail já usado por outra conta (como e-mail ou como nome de usuário interno)"""
   outros = User.objects.all()
   if exceto is not None:
      outros = outros.exclude(pk=exceto.pk)
   return outros.filter(email__iexact=email).exists() or outros.filter(username__iexact=email).exists()


class RegistroForm(UserCreationForm):
   """Cadastro de usuário comum: nome, sobrenome, e-mail e senha (o e-mail é o login)"""
   nome = forms.CharField(
      max_length=150,
      label='Nome',
      widget=forms.TextInput(attrs={'placeholder': 'Seu nome', 'autocomplete': 'given-name'}),
   )
   sobrenome = forms.CharField(
      max_length=150,
      label='Sobrenome',
      widget=forms.TextInput(attrs={'placeholder': 'Seu sobrenome', 'autocomplete': 'family-name'}),
   )
   email = forms.EmailField(
      label='E-mail',
      widget=forms.EmailInput(attrs={'placeholder': 'seu@email.com', 'autocomplete': 'email'}),
   )

   # Nome usado na mensagem do topo ("O campo senha é obrigatório."); as duas senhas
   # vazias geram uma única mensagem
   nomes_mensagem = {'password1': 'senha', 'password2': 'senha'}

   class Meta:
      model = User
      fields = ('email',)

   field_order = ('nome', 'sobrenome', 'email', 'password1', 'password2')

   def __init__(self, *args, **kwargs):
      super().__init__(*args, **kwargs)
      self.order_fields(self.field_order)
      self.fields['password1'].widget.attrs.update({'placeholder': 'Senha', 'autocomplete': 'new-password'})
      self.fields['password2'].widget.attrs.update({'placeholder': 'Confirme a senha', 'autocomplete': 'new-password'})
      for nome in ('password1', 'password2'):
         self.fields[nome].help_text = None

   def clean_email(self):
      # Não avisa se o e-mail já tem conta (isso revelaria quem está cadastrado): a view
      # trata esse caso mandando um aviso para o dono do e-mail
      return normalizar_email(self.cleaned_data.get('email'))

   def _post_clean(self):
      # Preenche nome e login interno antes da validação da senha, que compara a
      # senha com os dados da pessoa (ex.: não pode ser parecida com o nome)
      self.instance.first_name = ' '.join((self.cleaned_data.get('nome') or '').split())
      self.instance.last_name = ' '.join((self.cleaned_data.get('sobrenome') or '').split())
      super()._post_clean()
      sincronizar_username(self.instance)

   def save(self, commit=True):
      usuario = super().save(commit=False)
      sincronizar_username(usuario)
      if commit:
         usuario.save()
      return usuario


class LoginForm(AuthenticationForm):
   """Login pelo e-mail; o administrador também pode entrar com o nome de usuário"""

   error_messages = {
      'invalid_login': 'E-mail ou senha inválidos.',
      'inactive': 'Esta conta está desativada.',
   }

   def __init__(self, *args, **kwargs):
      super().__init__(*args, **kwargs)
      self.fields['username'].label = 'E-mail'
      self.fields['username'].widget.attrs.update({
         'placeholder': 'seu@email.com', 'autocomplete': 'username', 'inputmode': 'email',
      })
      self.fields['password'].label = 'Senha'
      self.fields['password'].widget.attrs.update({'placeholder': 'Sua senha'})


class PerfilForm(forms.ModelForm):
   """Dados pessoais do usuário logado: nome e e-mail"""
   nome = forms.CharField(max_length=150, label='Nome', widget=forms.TextInput(attrs={'autocomplete': 'name'}))

   class Meta:
      model = User
      fields = ('email',)
      labels = {'email': 'E-mail'}

   field_order = ('nome', 'email')

   def __init__(self, *args, **kwargs):
      super().__init__(*args, **kwargs)
      self.order_fields(self.field_order)
      self.fields['email'].required = True
      self.fields['nome'].initial = self.instance.get_full_name()
      self.email_original = self.instance.email
      self.fields['email'].help_text = 'Ao trocar, enviamos um código para o e-mail novo; a troca só vale depois de confirmar.'

   def clean_email(self):
      email = normalizar_email(self.cleaned_data.get('email'))
      if _email_em_uso(email, exceto=self.instance):
         raise forms.ValidationError('Este e-mail já está em uso.')
      return email

   @property
   def email_novo(self):
      """E-mail digitado, se for diferente do atual (a troca precisa de confirmação)"""
      novo = self.cleaned_data.get('email')
      return novo if novo and novo != normalizar_email(self.email_original) else None

   def save(self, commit=True):
      """Salva o nome. O e-mail continua o antigo até o código ser confirmado."""
      usuario = super().save(commit=False)
      usuario.first_name, usuario.last_name = separar_nome(self.cleaned_data['nome'])
      usuario.email = self.email_original
      if commit:
         usuario.save(update_fields=['first_name', 'last_name'])
      return usuario


class IteradorEmMemoria(ModelChoiceIterator):
   """Monta as opções da lista sem nova consulta: usa os objetos já carregados pelo campo"""

   def __iter__(self):
      if self.field.empty_label is not None:
         yield ('', self.field.empty_label)
      for objeto in self.field.objetos():
         yield self.choice(objeto)

   def __len__(self):
      return len(self.field.objetos()) + (self.field.empty_label is not None)

   def __bool__(self):
      return self.field.empty_label is not None or bool(self.field.objetos())


class CampoEmMemoria(forms.ModelChoiceField):
   """Lista que busca os objetos no banco uma vez só por formulário.

   Sem isso, a mesma lista (ambientes, horários, turmas) era consultada de novo
   para desenhar o campo, para os dados do JavaScript e para o valor padrão.
   """
   iterator = IteradorEmMemoria
   _objetos = None

   def objetos(self):
      if self._objetos is None:
         self._objetos = list(self.queryset)
      return self._objetos

   def _set_queryset(self, queryset):
      self._objetos = None
      super()._set_queryset(queryset)

   queryset = property(forms.ModelChoiceField._get_queryset, _set_queryset)


class TurmaEmMemoria(CampoEmMemoria):
   """Turmas em ordem natural (1º A, 2º A, ..., 10, 11), e não como texto"""
   ano_decrescente = False

   def objetos(self):
      if self._objetos is None:
         from .ordem_turmas import ordenar_turmas
         self._objetos = ordenar_turmas(self.queryset, self.ano_decrescente)
      return self._objetos


class HorarioChoiceField(CampoEmMemoria):
   def label_from_instance(self, horario):
      return str(horario)


class ProfessorChoiceField(CampoEmMemoria):
   """Professor na nova reserva: só nome e sobrenome (os que ficariam iguais, com o nome inteiro)"""
   _curtos = None

   def _set_queryset(self, queryset):
      self._curtos = None
      super()._set_queryset(queryset)

   queryset = property(forms.ModelChoiceField._get_queryset, _set_queryset)

   def nomes(self):
      if self._curtos is None:
         from .usuarios import nomes_curtos
         self._curtos = nomes_curtos(self.objetos())
      return self._curtos

   def label_from_instance(self, usuario):
      return self.nomes().get(usuario.pk) or nome_exibicao(usuario)


class AgendamentoForm(forms.ModelForm):
   # Botões abaixo do campo "Aula": um toque preenche o campo (dá para escrever outra coisa). 09/12/2026
   SUGESTOES_AULA = ('Atividade', 'Edify Play', 'Avaliar')
   # O turno não é escolhido: vem do horário (cada horário pertence a um turno no banco)
   horario = HorarioChoiceField(queryset=Horario.objects.none(), label='Horário')
   # Horários a mais no mesmo dia e ambiente (botão "+ Adicionar horário"; só na criação)
   horarios_extras = forms.ModelMultipleChoiceField(
      queryset=Horario.objects.none(), required=False, widget=forms.MultipleHiddenInput,
   )
   recorrencia = forms.ChoiceField(
      choices=Agendamento.RECORRENCIA_CHOICES, required=False, initial=Agendamento.NENHUMA, label='Recorrência',
   )
   quantidade = forms.IntegerField(
      required=False, min_value=1, max_value=365, initial=1,
      label='Quantidade de repetições',
      help_text='Quantas vezes a reserva se repete (contando a primeira).',
   )
   pular_fim_de_semana = forms.BooleanField(
      required=False, initial=True, label='Pular sábados e domingos',
   )
   ignorar_conflitos = forms.BooleanField(
      required=False, widget=forms.HiddenInput,
   )
   # A mesma turma (ou o mesmo professor) já está em outro ambiente no mesmo horário: confirmar
   confirmar_simultaneo = forms.BooleanField(required=False, label='Reservar mesmo assim')

   class Meta:
      model = Agendamento
      # recorrencia, quantidade e pular_fim_de_semana são tratados pelo serviço de criação
      fields = ('data', 'ambiente', 'horario', 'turma', 'aula', 'observacao')
      widgets = {
         'data': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
         'aula': forms.TextInput(attrs={'placeholder': 'Ex.: Matemática, Reunião pedagógica'}),
         'observacao': forms.Textarea(attrs={'rows': 2, 'maxlength': 300,
                                             'placeholder': 'Ex.: preciso do projetor; instalar o Scratch; fones para 30 alunos'}),
      }
      labels = {'ambiente': 'Ambiente', 'turma': 'Turma', 'aula': 'Aula', 'observacao': 'Observação (opcional)'}
      help_texts = {'observacao': 'O que você vai precisar. A coordenação vê para deixar tudo pronto.'}
      field_classes = {'ambiente': CampoEmMemoria, 'turma': TurmaEmMemoria}

   def __init__(self, *args, usuario=None, **kwargs):
      super().__init__(*args, **kwargs)
      self.usuario = usuario
      # Aula: as sugestões aparecem dentro do campo, em cinza, completando o que a pessoa digita; Tab aceita
      # (agendamento_form.js). O placeholder já mostra quais são.
      self.fields['aula'].widget.attrs.update({
         'placeholder': 'Ex.: ' + ', '.join(self.SUGESTOES_AULA),
         'data-completar': '|'.join(self.SUGESTOES_AULA),
         'autocomplete': 'off',
      })

      ambientes = Ambiente.objects.filter(ativo=True)
      horarios = horarios_em_uso()  # sem os da noite, se o turno estiver desligado
      # Turmas ativas do ano letivo atual em diante (as de anos anteriores ficam só no histórico)
      turmas = Turma.objects.filter(ativo=True, ano__gte=timezone.localdate().year)
      # Pessoa ligada a turmas (Usuários → Editar): só elas
      permitidas = turmas_permitidas(usuario)
      if permitidas:
         turmas = turmas.filter(pk__in=permitidas)
      # Ao editar, mantém visível um ambiente/horário/turma que tenha sido desativado depois
      if self.instance.pk:
         ambientes = Ambiente.objects.filter(pk=self.instance.ambiente_id) | ambientes
         horarios = Horario.objects.filter(pk=self.instance.horario_id) | horarios
         turmas = Turma.objects.filter(pk=self.instance.turma_id) | turmas
      # O segmento não é escolhido: vem da turma (cada turma pertence a um segmento no banco)
      self.fields['turma'].queryset = turmas.distinct().select_related('segmento').order_by('ano', 'segmento__ordem', 'nome')
      self.fields['turma'].empty_label = 'Escolha a turma'
      if permitidas:
         self.fields['turma'].error_messages['invalid_choice'] = (
            'Esta turma não está ligada à sua conta. Escolha uma da lista.')
      self.fields['turma'].widget.attrs['class'] = 'lista-agrupada'
      self.fields['ambiente'].queryset = ambientes.distinct()
      self.fields['ambiente'].empty_label = None
      # Nova reserva já vem com o ambiente e a turma da última reserva da pessoa
      # (o professor costuma repetir); sem histórico, o ambiente padrão (AMBIENTE_PADRAO).
      # O que já veio escolhido (ex.: atalho da grade de disponibilidade) não muda.
      self.extras_iniciais = []
      self.sugestoes = {'horarios': [], 'ambientes': []}
      if not self.instance.pk and not self.is_bound:
         ultima = (Agendamento.objects.filter(usuario=usuario).order_by('-criado_em', '-pk').first()
                   if usuario and usuario.is_authenticated else None)
         ambientes_ok = {a.pk: a for a in self.fields['ambiente'].objetos()}
         if not self.initial.get('ambiente'):
            if ultima and ultima.ambiente_id in ambientes_ok:
               self.initial['ambiente'] = ultima.ambiente_id
            else:
               padrao = next((a for a in ambientes_ok.values() if a.codigo == regras().ambiente_padrao), None)
               if padrao:
                  self.initial['ambiente'] = padrao.pk
         if not self.initial.get('turma') and ultima:
            if ultima.turma_id in {t.pk for t in self.fields['turma'].objetos()}:
               self.initial['turma'] = ultima.turma_id
      self.fields['horario'].queryset = horarios.distinct().order_by('inicio')
      self.fields['horario'].empty_label = None
      self.fields['horario'].widget.attrs['class'] = 'lista-agrupada lista-horarios'
      self.fields['horarios_extras'].queryset = self.fields['horario'].queryset

      self.fields['data'].widget.attrs['min'] = timezone.localdate().isoformat()

      # Na edição cada reserva tem um único horário
      if self.instance.pk:
         del self.fields['horarios_extras']
      # O administrador escolhe em nome de qual professor a reserva fica (na criação e na edição)
      if usuario and usuario.is_superuser:
         pessoas = User.objects.filter(is_active=True).filter(
            Q(is_superuser=True) | Q(groups__name=settings.GRUPO_PROFESSORES)
         )
         if self.instance.pk and self.instance.usuario_id:
            pessoas = pessoas | User.objects.filter(pk=self.instance.usuario_id)
         self.fields['para'] = ProfessorChoiceField(
            queryset=pessoas.distinct().order_by('first_name', 'last_name', 'email'),
            initial=self.instance.usuario_id if self.instance.pk else usuario.pk,
            empty_label=None, required=False, label='Professor',
            help_text='A reserva fica em nome desta pessoa, que recebe um aviso por e-mail.',
         )

      # Professores e coordenação reservam até RESERVA_MAX_DIAS à frente
      self.limite_data = None
      self.max_dias = regras().reserva_max_dias
      if usuario and not usuario.is_superuser and self.max_dias:
         self.limite_data = timezone.localdate() + timedelta(days=self.max_dias)
         self.fields['data'].widget.attrs['max'] = self.limite_data.isoformat()

      # Só administradores criam séries; na edição a recorrência não se aplica
      if self.instance.pk or not (usuario and usuario.is_superuser):
         for nome in ('recorrencia', 'quantidade', 'pular_fim_de_semana'):
            del self.fields[nome]

   def extras_enviados(self):
      """Horários adicionais já escolhidos, para o JavaScript recriar as linhas ao reabrir o formulário"""
      if 'horarios_extras' not in self.fields:
         return []
      if not self.is_bound:
         return list(self.extras_iniciais)  # ex.: "Repetir" uma reserva de vários horários
      return [int(v) for v in self.data.getlist('horarios_extras') if str(v).isdigit()]

   def horarios_por_turno(self):
      """Horários agrupados por turno, na ordem do dia (o JavaScript mostra o turno do escolhido)"""
      nomes = dict(Horario.TURNO_CHOICES)
      grupos = []
      for horario in self.fields['horario'].objetos():
         if not grupos or grupos[-1]['codigo'] != horario.turno:
            grupos.append({'codigo': horario.turno, 'turno': nomes[horario.turno], 'horarios': []})
         grupos[-1]['horarios'].append({
            'id': horario.pk, 'rotulo': str(horario),
            'inicio': horario.inicio.hour * 60 + horario.inicio.minute,
            'fim': horario.fim.hour * 60 + horario.fim.minute,
         })
      return grupos

   def relogio(self):
      """Data e hora do servidor, para o JavaScript apagar os horários de hoje que já passaram"""
      agora = timezone.localtime()
      return {
         'hoje': agora.date().isoformat(), 'minutos': agora.hour * 60 + agora.minute,
         'bloquearAoIniciar': regras().horario_bloqueia_ao_iniciar,
         'minutosAntesDoFim': MINUTOS_ANTES_DO_FIM,
         # Para os atalhos de data ("Amanhã" pula o dia em que a escola fecha)
         'diasFechados': dias_fechados_js(),
      }

   def turmas_recentes(self, quantas=5):
      """As turmas que a pessoa mais usou (das que ela pode escolher), para aparecerem primeiro"""
      from django.db.models import Count
      dono = self._dono()
      if not dono or not getattr(dono, 'pk', None):
         return []
      possiveis = {t.pk for t in self.fields['turma'].objetos()}
      usadas = (Agendamento.objects.filter(usuario=dono, turma_id__in=possiveis).values('turma_id')
                .annotate(n=Count('pk')).order_by('-n', 'turma_id')[:quantas])
      return [linha['turma_id'] for linha in usadas]

   # ----- Sugestões mostradas junto do erro, para resolver com um clique -----

   def sugerir_horarios(self, data, ambiente, quantos=3):
      """Próximos horários livres nesse dia e ambiente (os de hoje que já passaram ficam de fora)"""
      if not data or not ambiente:
         return
      from .ocupacao import ocupados as reservados
      ocupados = {h for (_d, _a, h) in reservados([data], [ambiente.pk], excluir=[self.instance.pk])}
      agora = timezone.localtime()
      livres = [h for h in self.fields['horario'].objetos()
                if h.pk not in ocupados and not (data == agora.date() and horario_passou(h, agora.time()))]
      self.sugestoes['horarios'] = [(h.pk, f'{h.inicio:%H:%M}') for h in livres[:quantos]]

   def sugerir_ambientes(self, data, horario):
      """Outros ambientes livres no mesmo dia e horário"""
      from .ocupacao import ocupados
      ambientes = self.fields['ambiente'].objetos()
      reservados = {a for (_d, a, _h) in ocupados([data], [a.pk for a in ambientes], [horario.pk], excluir=[self.instance.pk])}
      self.sugestoes['ambientes'] = [(a.pk, a.nome) for a in ambientes if a.pk not in reservados]

   def _dono(self):
      """Em nome de quem a reserva fica (o administrador escolhe em "Professor")"""
      dados = getattr(self, 'cleaned_data', None) or {}
      return dados.get('para') or (self.instance.usuario if self.instance.pk else None) or self.usuario

   def turmas_por_segmento(self):
      """Turmas agrupadas por segmento (o JavaScript separa os grupos e mostra o segmento da escolhida)"""
      ano = timezone.localdate().year
      grupos = []
      for turma in self.fields['turma'].objetos():
         chave = (turma.ano, turma.segmento_id)
         if not grupos or grupos[-1]['chave'] != chave:
            grupos.append({
               'chave': chave, 'ano': turma.ano, 'codigo': turma.segmento.codigo, 'cor': turma.segmento.cor,
               'nome': turma.segmento.nome if turma.ano == ano else f'{turma.segmento.nome} {turma.ano}',
               'turmas': [],
            })
         # Turma de outro ano letivo leva o ano no nome, para não confundir com a de agora
         rotulo = turma.nome if turma.ano == ano else f'{turma.nome} ({turma.ano})'
         grupos[-1]['turmas'].append({'id': turma.pk, 'rotulo': rotulo})
      for grupo in grupos:
         del grupo['chave']
      return grupos

   def turmas_dos_professores(self):
      """{id do professor: [ids das turmas ligadas a ele]}, para a lista de turmas seguir o professor escolhido
      pelo administrador (Nova reserva e Agenda clássica). Quem não tem turma ligada fica de fora: vê todas."""
      if 'para' not in self.fields:
         return {}
      from .models import PerfilUsuario
      ligacoes = PerfilUsuario.turmas.through.objects.filter(
         perfilusuario__usuario_id__in=[u.pk for u in self.fields['para'].objetos() if not u.is_superuser],
         turma__ativo=True, turma__ano__gte=timezone.localdate().year,
      ).values_list('perfilusuario__usuario_id', 'turma_id')
      turmas = {}
      for usuario_id, turma_id in ligacoes:
         turmas.setdefault(str(usuario_id), []).append(turma_id)
      return turmas

   def clean_observacao(self):
      # Espaços e linhas em branco a mais não contam
      return ' '.join((self.cleaned_data.get('observacao') or '').split())

   def clean_data(self):
      data = self.cleaned_data.get('data')
      mudou = not self.instance.pk or data != self.instance.data
      if data and mudou and data < timezone.localdate():
         raise forms.ValidationError('A data não pode estar no passado.')
      if data and mudou and self.limite_data and data > self.limite_data:
         raise forms.ValidationError(
            f'Dá para reservar até {self.max_dias} dias à frente (até {self.limite_data:%d/%m/%Y}).'
         )
      motivo = motivo_fechado(data) if data and mudou else None
      if motivo:
         raise forms.ValidationError(f'{motivo} Escolha outro dia.')
      return data

   def clean(self):
      cleaned_data = super().clean()
      horario = cleaned_data.get('horario')
      cleaned_data['recorrencia'] = cleaned_data.get('recorrencia') or Agendamento.NENHUMA
      if cleaned_data['recorrencia'] == Agendamento.NENHUMA:
         cleaned_data['quantidade'] = 1
      else:
         cleaned_data['quantidade'] = cleaned_data.get('quantidade') or 1

      # Horário principal + adicionais, sem repetição e em ordem
      horarios = [horario] if horario else []
      for extra in cleaned_data.get('horarios_extras') or []:
         if extra not in horarios:
            horarios.append(extra)
      cleaned_data['horarios'] = sorted(horarios, key=lambda h: h.inicio)

      # Hoje, só horários que ainda não começaram (ou terminaram; ver HORARIO_BLOQUEIA_AO_INICIAR).
      # Na edição, só se a data ou o horário mudou.
      data = cleaned_data.get('data')
      agora = timezone.localtime()
      mudou = not self.instance.pk or data != self.instance.data or (horario and horario.pk != self.instance.horario_id)
      if data == agora.date() and mudou:
         encerrados = [h for h in cleaned_data['horarios'] if horario_passou(h, agora.time())]
         if encerrados:
            lista = ', '.join(f'{h.inicio:%H:%M}' for h in encerrados)
            if regras().horario_bloqueia_ao_iniciar:
               self.add_error('horario', f'Já passou hoje: {lista}. Escolha um horário que ainda não começou.')
            else:
               self.add_error('horario', f'Não dá mais para reservar hoje: {lista} (faltam menos de '
                                         f'{MINUTOS_ANTES_DO_FIM} minutos para a aula terminar). Escolha outro horário.')
            self.sugerir_horarios(data, cleaned_data.get('ambiente'))

      # Ambiente fechado só nesse dia (manutenção, evento)
      ambiente = cleaned_data.get('ambiente')
      if data and ambiente and (not self.instance.pk or data != self.instance.data or ambiente.pk != self.instance.ambiente_id):
         motivo = motivo_ambiente_bloqueado(data, ambiente)
         if motivo:
            self.add_error('ambiente', f'{motivo} Escolha outro ambiente ou outro dia.')

      # Série (só o administrador cria): no máximo até o fim do ano letivo da primeira data
      if data and cleaned_data['recorrencia'] != Agendamento.NENHUMA and cleaned_data['quantidade'] > 1:
         from .services.recorrencia import gerar_datas
         datas = gerar_datas(data, cleaned_data['recorrencia'], cleaned_data['quantidade'],
                             cleaned_data.get('pular_fim_de_semana', False))
         no_ano = sum(1 for d in datas if d.year == data.year)
         if no_ano < len(datas):
            self.add_error('quantidade', f'A série passaria do fim do ano letivo (31/12/{data.year}). '
                                         f'Use no máximo {no_ano} repetiç{"ão" if no_ano == 1 else "ões"}.')

      # A turma precisa ser do ano letivo da reserva
      turma = cleaned_data.get('turma')
      if turma and data and (not self.instance.pk or turma.pk != self.instance.turma_id or data != self.instance.data):
         if turma.ano != data.year:
            self.add_error('turma', f'A turma {turma.nome} é do ano letivo {turma.ano}. Escolha uma turma de {data.year}.')

      # Reserva em nome de um professor ligado a turmas (o administrador escolhe em "Professor"): só as turmas dele,
      # como quando ele mesmo reserva. Uma reserva antiga que não muda de turma nem de dono continua valendo.
      dono = cleaned_data.get('para')
      if turma and dono and not dono.is_superuser and 'turma' not in self.errors and (
            not self.instance.pk or turma.pk != self.instance.turma_id or dono.pk != self.instance.usuario_id):
         permitidas = turmas_permitidas(dono)
         if permitidas and turma.pk not in permitidas:
            self.add_error('turma', f'A turma {turma.nome} não está entre as turmas de {nome_exibicao(dono)}. '
                                    'Escolha uma delas (as turmas de cada professor ficam em Usuários).')

      if not self.errors:
         self.verificar_simultaneo(cleaned_data)

      # Conflito de um agendamento único; com vários horários ou datas o serviço lista todos os conflitos
      data, ambiente = cleaned_data.get('data'), cleaned_data.get('ambiente')
      if data and ambiente and horario \
            and cleaned_data.get('quantidade', 1) == 1 and len(cleaned_data['horarios']) == 1:
         from .ocupacao import motivo_conflito
         mesmo_lugar = self.instance.pk and (data, ambiente.pk, horario.pk) == (
            self.instance.data, self.instance.ambiente_id, self.instance.horario_id)
         # Na edição, sem mudar de lugar, não há o que conferir
         if not mesmo_lugar:
            motivo = motivo_conflito(data, ambiente, horario, self._dono(), excluir=[self.instance.pk])
            if motivo:
               self.sugerir_ambientes(data, horario)
               self.sugerir_horarios(data, ambiente)
               raise forms.ValidationError(motivo)
      return cleaned_data

   def verificar_simultaneo(self, dados):
      """Avisa se a turma ou o professor da reserva já está em outro ambiente no mesmo dia e horário.

      Não impede: às vezes é de propósito (turma dividida). Pede "Reservar mesmo assim".
      Na edição, só confere se a data, o horário, o ambiente ou a turma mudaram.
      """
      self.pede_confirmar_simultaneo = False
      data, ambiente, turma = dados.get('data'), dados.get('ambiente'), dados.get('turma')
      horarios = dados.get('horarios') or []
      if not (data and ambiente and turma and horarios) or dados.get('confirmar_simultaneo'):
         return
      instancia = self.instance
      if instancia.pk and (data, ambiente.pk, turma.pk, horarios[0].pk) == (
            instancia.data, instancia.ambiente_id, instancia.turma_id, instancia.horario_id):
         return
      datas = [data]
      if dados.get('recorrencia', Agendamento.NENHUMA) != Agendamento.NENHUMA and dados.get('quantidade', 1) > 1:
         from .services.recorrencia import gerar_datas
         datas = gerar_datas(data, dados['recorrencia'], dados['quantidade'], dados.get('pular_fim_de_semana', False))
      dono = dados.get('para') or (instancia.usuario if instancia.pk else None) or self.usuario
      filtro = Q(turma=turma)
      if dono is not None:
         filtro |= Q(usuario=dono)
      outros = (Agendamento.objects.filter(data__in=datas, horario__in=horarios).exclude(ambiente=ambiente)
                .filter(filtro).select_related('ambiente', 'horario', 'turma'))
      if instancia.pk:
         outros = outros.exclude(pk=instancia.pk)
      outros = list(outros[:4])
      if not outros:
         return
      linhas = []
      for outro in outros[:3]:
         quem = f'a turma {outro.turma}' if outro.turma_id == turma.pk else outro.professor
         linhas.append(f'{quem} já tem reserva em {outro.ambiente.nome} ({outro.data:%d/%m}, {outro.horario.inicio:%H:%M})')
      mais = ' e outras' if len(outros) > 3 else ''
      self.pede_confirmar_simultaneo = True
      self.add_error(None, 'Atenção: ' + '; '.join(linhas) + mais + '. Confira se não é engano; '
                           'se for de propósito, marque "Reservar mesmo assim".')

   # Conflitos de data/ambiente/horário já são verificados em clean() com uma
   # mensagem clara; a validação automática da constraint repetiria o erro
   def validate_unique(self):
      pass

   def validate_constraints(self):
      pass


class SegmentoExtensoField(forms.ModelChoiceField):
   """Filtro dos relatórios: o segmento por extenso (Ensino Fundamental 1)"""
   def label_from_instance(self, segmento):
      return segmento.por_extenso


class TurmaFiltroField(TurmaEmMemoria):
   """Filtro dos relatórios: o ano letivo mais novo primeiro, em ordem natural"""
   ano_decrescente = True

   def label_from_instance(self, turma):
      return turma.nome if turma.ano == timezone.localdate().year else f'{turma.nome} ({turma.ano})'


class FiltroPeriodoForm(forms.Form):
   """Filtro de período, ambiente, segmento e turma usado em relatórios e na exportação em PDF"""
   data_inicio = forms.DateField(required=False, label='De', widget=forms.DateInput(attrs={'type': 'date'}))
   data_fim = forms.DateField(required=False, label='Até', widget=forms.DateInput(attrs={'type': 'date'}))
   ambiente = forms.ModelChoiceField(
      queryset=Ambiente.objects.all(), required=False, label='Ambiente', empty_label='Todos os ambientes',
   )
   segmento = SegmentoExtensoField(
      queryset=Segmento.objects.all(), required=False, label='Segmento', empty_label='Todos os segmentos',
   )
   turma = TurmaFiltroField(
      queryset=Turma.objects.select_related('segmento').order_by('-ano', 'segmento__ordem', 'nome'),
      required=False, label='Turma', empty_label='Todas as turmas',
   )

   def clean(self):
      cleaned_data = super().clean()
      inicio, fim = cleaned_data.get('data_inicio'), cleaned_data.get('data_fim')
      if inicio and fim and inicio > fim:
         raise forms.ValidationError('A data inicial deve ser anterior à final.')
      return cleaned_data

   def aplicar(self, queryset):
      if not self.is_valid():
         return queryset
      dados = self.cleaned_data
      if dados.get('data_inicio'):
         queryset = queryset.filter(data__gte=dados['data_inicio'])
      if dados.get('data_fim'):
         queryset = queryset.filter(data__lte=dados['data_fim'])
      if dados.get('ambiente'):
         queryset = queryset.filter(ambiente=dados['ambiente'])
      if dados.get('segmento'):
         queryset = queryset.filter(turma__segmento=dados['segmento'])
      if dados.get('turma'):
         queryset = queryset.filter(turma=dados['turma'])
      return queryset
