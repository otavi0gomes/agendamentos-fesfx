from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from .models import Agendamento


class RegistroForm(UserCreationForm):
   """Formulário de registro de novo usuário"""
   email = forms.EmailField(
      required=True,
      widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'seu@email.com'})
   )
   first_name = forms.CharField(
      max_length=30,
      required=True,
      label='Nome',
      widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Seu Nome'})
   )
   
   # Nome usado na mensagem do topo ("O campo senha é obrigatório."); as duas senhas
   # vazias geram uma única mensagem
   nomes_mensagem = {'password1': 'senha', 'password2': 'senha'}

   class Meta:
      model = User
      fields = ('username', 'first_name', 'email', 'password1', 'password2')
      widgets = {
         'username': forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nome de usuário'
         }),
      }

   def __init__(self, *args, **kwargs):
      super(RegistroForm, self).__init__(*args, **kwargs)
      # Aplicar CSS aos campos de senha
      self.fields['password1'].widget.attrs.update({
         'class': 'form-control',
         'placeholder': 'Senha'
      })
      self.fields['password2'].widget.attrs.update({
         'class': 'form-control',
         'placeholder': 'Confirme a senha'
      })
      # Remover textos de ajuda verbose
      self.fields['password1'].help_text = None
      self.fields['password2'].help_text = None
      self.fields['username'].help_text = None

   def clean_email(self):
      """Validar se email já existe"""
      email = self.cleaned_data.get('email')
      if User.objects.filter(email=email).exists():
         raise forms.ValidationError('Este email já está cadastrado.')
      return email


class LoginForm(forms.Form):
   """Formulário de login"""
   username = forms.CharField(
      max_length=150,
      label='Usuário',
      widget=forms.TextInput(attrs={
         'class': 'form-control',
         'placeholder': 'Nome de usuário'
      })
   )
   password = forms.CharField(
      label='Senha',
      widget=forms.PasswordInput(attrs={
         'class': 'form-control',
         'placeholder': 'Sua senha'
      })
   )


class AgendamentoForm(forms.ModelForm):
   class Meta:
      model = Agendamento
      fields = ('data', 'ambiente', 'turno', 'horario', 'professor', 'segmento', 'turma', 'aula', 'recorrencia', 'quantidade_dias')
      widgets = {
         'data': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
         'ambiente': forms.Select(attrs={'class': 'form-control'}),
         'turno': forms.Select(attrs={'class': 'form-control'}),
         'horario': forms.Select(attrs={'class': 'form-control'}),
         'professor': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
         'turma': forms.TextInput(attrs={'class': 'form-control'}),
         'aula': forms.TextInput(attrs={'class': 'form-control'}),
         'segmento': forms.Select(attrs={'class': 'form-control'}),
         'recorrencia': forms.Select(attrs={'class': 'form-control'}),
         'quantidade_dias': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 365}),
      }

   def __init__(self, *args, usuario=None, **kwargs):
      super(AgendamentoForm, self).__init__(*args, **kwargs)
      # Pré-preencher o campo professor com o nome do usuário logado
      if usuario:
         nome_professor = usuario.first_name or usuario.username
         self.fields['professor'].initial = nome_professor
         # Fazer o campo readonly adicionando atributo disabled
         self.fields['professor'].widget.attrs['readonly'] = True
      self.fields['recorrencia'].required = False
      self.fields['recorrencia'].initial = 'NENHUMA'
      self.fields['quantidade_dias'].required = False
      self.fields['data'].widget.attrs['min'] = timezone.localdate().isoformat()

   def clean_quantidade_dias(self):
      quantidade = self.cleaned_data.get('quantidade_dias')
      if quantidade is not None and not 1 <= quantidade <= 365:
         raise forms.ValidationError('Informe entre 1 e 365 dias.')
      return quantidade or 1

   def clean(self):
      cleaned_data = super().clean()
      turno = cleaned_data.get('turno')
      horario = cleaned_data.get('horario')
      if not cleaned_data.get('recorrencia'):
         cleaned_data['recorrencia'] = 'NENHUMA'
      if not turno or not horario:
         return cleaned_data

      turno_para_grupo = {
         'MATUTINO': 'Matutino',
         'VESPERTINO': 'Vespertino',
         'NOTURNO': 'Noturno',
      }
      horarios_por_grupo = {
         grupo: {valor for valor, _ in opcoes}
         for grupo, opcoes in Agendamento.HORARIO_CHOICES
      }
      grupo_esperado = turno_para_grupo.get(turno)
      if grupo_esperado and horario not in horarios_por_grupo.get(grupo_esperado, set()):
         self.add_error('horario', 'Horario incompatível com o turno selecionado.')
      return cleaned_data
