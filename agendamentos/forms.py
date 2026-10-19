from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Agendamento, Ambiente, Horario


class RegistroForm(UserCreationForm):
   """Formulário de registro de novo usuário"""
   email = forms.EmailField(
      required=True,
      label='E-mail',
      widget=forms.EmailInput(attrs={'placeholder': 'seu@email.com', 'autocomplete': 'email'}),
   )
   first_name = forms.CharField(
      max_length=30,
      required=True,
      label='Nome',
      widget=forms.TextInput(attrs={'placeholder': 'Seu nome', 'autocomplete': 'given-name'}),
   )

   # Nome usado na mensagem do topo ("O campo senha é obrigatório."); as duas senhas
   # vazias geram uma única mensagem
   nomes_mensagem = {'password1': 'senha', 'password2': 'senha'}

   class Meta:
      model = User
      fields = ('first_name', 'username', 'email', 'password1', 'password2')
      widgets = {
         'username': forms.TextInput(attrs={'placeholder': 'Nome de usuário', 'autocomplete': 'username'}),
      }

   def __init__(self, *args, **kwargs):
      super().__init__(*args, **kwargs)
      self.fields['password1'].widget.attrs.update({'placeholder': 'Senha', 'autocomplete': 'new-password'})
      self.fields['password2'].widget.attrs.update({'placeholder': 'Confirme a senha', 'autocomplete': 'new-password'})
      for nome in ('password1', 'password2', 'username'):
         self.fields[nome].help_text = None

   def clean_email(self):
      email = self.cleaned_data.get('email', '').strip().lower()
      if User.objects.filter(email__iexact=email).exists():
         raise forms.ValidationError('Este e-mail já está cadastrado.')
      return email


class LoginForm(AuthenticationForm):
   """Formulário de login (valida usuário, senha e conta ativa)"""

   error_messages = {
      'invalid_login': 'Usuário ou senha inválidos.',
      'inactive': 'Esta conta está desativada.',
   }

   def __init__(self, *args, **kwargs):
      super().__init__(*args, **kwargs)
      self.fields['username'].label = 'Usuário'
      self.fields['username'].widget.attrs.update({'placeholder': 'Nome de usuário'})
      self.fields['password'].label = 'Senha'
      self.fields['password'].widget.attrs.update({'placeholder': 'Sua senha'})


class PerfilForm(forms.ModelForm):
   """Edição dos dados pessoais do usuário logado"""

   class Meta:
      model = User
      fields = ('first_name', 'last_name', 'email')
      labels = {'first_name': 'Nome', 'last_name': 'Sobrenome', 'email': 'E-mail'}

   def __init__(self, *args, **kwargs):
      super().__init__(*args, **kwargs)
      self.fields['first_name'].required = True
      self.fields['email'].required = True

   def clean_email(self):
      email = self.cleaned_data.get('email', '').strip().lower()
      if User.objects.exclude(pk=self.instance.pk).filter(email__iexact=email).exists():
         raise forms.ValidationError('Este e-mail já está em uso.')
      return email


class HorarioChoiceField(forms.ModelChoiceField):
   def label_from_instance(self, horario):
      return str(horario)


class AgendamentoForm(forms.ModelForm):
   turno = forms.ChoiceField(choices=Horario.TURNO_CHOICES, label='Turno')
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
      help_text='Quantas vezes o agendamento se repete (contando a primeira).',
   )
   pular_fim_de_semana = forms.BooleanField(
      required=False, initial=True, label='Pular sábados e domingos',
   )
   ignorar_conflitos = forms.BooleanField(
      required=False, widget=forms.HiddenInput,
   )

   class Meta:
      model = Agendamento
      # recorrencia, quantidade e pular_fim_de_semana são tratados pelo serviço de criação
      fields = ('data', 'ambiente', 'turno', 'horario', 'segmento', 'turma', 'aula')
      widgets = {
         'data': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
      }
      labels = {'ambiente': 'Ambiente', 'turma': 'Turma', 'aula': 'Aula', 'segmento': 'Segmento'}

   def __init__(self, *args, usuario=None, **kwargs):
      super().__init__(*args, **kwargs)
      self.usuario = usuario

      ambientes = Ambiente.objects.filter(ativo=True)
      horarios = Horario.objects.filter(ativo=True)
      # Ao editar, mantém visível um ambiente/horário que tenha sido desativado depois
      if self.instance.pk:
         ambientes = Ambiente.objects.filter(pk=self.instance.ambiente_id) | ambientes
         horarios = Horario.objects.filter(pk=self.instance.horario_id) | horarios
         self.fields['turno'].initial = self.instance.horario.turno
      self.fields['ambiente'].queryset = ambientes.distinct()
      self.fields['ambiente'].empty_label = None
      self.fields['horario'].queryset = horarios.distinct().order_by('inicio')
      self.fields['horario'].empty_label = None
      self.fields['horarios_extras'].queryset = self.fields['horario'].queryset

      self.fields['data'].widget.attrs['min'] = timezone.localdate().isoformat()

      # Na edição cada reserva tem um único horário
      if self.instance.pk:
         del self.fields['horarios_extras']
      # Só administradores criam séries; na edição a recorrência não se aplica
      if self.instance.pk or not (usuario and usuario.is_superuser):
         for nome in ('recorrencia', 'quantidade', 'pular_fim_de_semana'):
            del self.fields[nome]

   def extras_enviados(self):
      """Horários adicionais já escolhidos, para o JavaScript recriar as linhas ao reabrir o formulário"""
      if 'horarios_extras' not in self.fields or not self.is_bound:
         return []
      return [int(v) for v in self.data.getlist('horarios_extras') if str(v).isdigit()]

   def horarios_por_turno(self):
      """Usado pelo JavaScript para filtrar a lista de horários conforme o turno"""
      grupos = {}
      for horario in self.fields['horario'].queryset:
         grupos.setdefault(horario.turno, []).append({'id': horario.pk, 'rotulo': str(horario)})
      return grupos

   def clean_data(self):
      data = self.cleaned_data.get('data')
      mudou = not self.instance.pk or data != self.instance.data
      if data and mudou and data < timezone.localdate():
         raise forms.ValidationError('A data não pode estar no passado.')
      return data

   def clean(self):
      cleaned_data = super().clean()
      turno = cleaned_data.get('turno')
      horario = cleaned_data.get('horario')
      if turno and horario and horario.turno != turno:
         self.add_error('horario', 'Horário incompatível com o turno selecionado.')
      cleaned_data['recorrencia'] = cleaned_data.get('recorrencia') or Agendamento.NENHUMA
      if cleaned_data['recorrencia'] == Agendamento.NENHUMA:
         cleaned_data['quantidade'] = 1
      else:
         cleaned_data['quantidade'] = cleaned_data.get('quantidade') or 1

      # Horário principal + adicionais, sem repetição e em ordem
      horarios = [horario] if horario else []
      for extra in cleaned_data.get('horarios_extras') or []:
         if turno and extra.turno != turno:
            self.add_error('horario', 'Todos os horários precisam ser do turno escolhido.')
            break
         if extra not in horarios:
            horarios.append(extra)
      cleaned_data['horarios'] = sorted(horarios, key=lambda h: h.inicio)

      # Conflito de um agendamento único; com vários horários ou datas o serviço lista todos os conflitos
      data, ambiente = cleaned_data.get('data'), cleaned_data.get('ambiente')
      if data and ambiente and horario and cleaned_data['quantidade'] == 1 and len(cleaned_data['horarios']) == 1:
         conflito = Agendamento.objects.filter(data=data, ambiente=ambiente, horario=horario)
         if self.instance.pk:
            conflito = conflito.exclude(pk=self.instance.pk)
         if conflito.exists():
            raise forms.ValidationError(
               f'{ambiente} já está reservado em {data:%d/%m/%Y}, das {horario}. Escolha outro horário ou ambiente.'
            )
      return cleaned_data

   # Conflitos de data/ambiente/horário já são verificados em clean() com uma
   # mensagem clara; a validação automática da constraint repetiria o erro
   def validate_unique(self):
      pass

   def validate_constraints(self):
      pass


class FiltroPeriodoForm(forms.Form):
   """Filtro de período e ambiente usado em relatórios e na exportação em PDF"""
   data_inicio = forms.DateField(required=False, label='De', widget=forms.DateInput(attrs={'type': 'date'}))
   data_fim = forms.DateField(required=False, label='Até', widget=forms.DateInput(attrs={'type': 'date'}))
   ambiente = forms.ModelChoiceField(
      queryset=Ambiente.objects.all(), required=False, label='Ambiente', empty_label='Todos os ambientes',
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
      return queryset
