"""Formulários da tela de usuários e grupos (só superusuário)"""

from django import forms
from django.conf import settings
from django.contrib.auth.models import Group, Permission, User

from .forms import _email_em_uso
from .models import PerfilUsuario, Segmento
from .usuarios import normalizar_email, separar_nome

PENDENTE = 'pendente'
PROFESSOR = 'professor'
COORDENACAO = 'coordenacao'
ADMINISTRADOR = 'administrador'
PAPEIS = [
    (PENDENTE, 'Aguardando liberação'),
    (PROFESSOR, 'Professor'),
    (COORDENACAO, 'Coordenação'),
    (ADMINISTRADOR, 'Administrador'),
]
AJUDA_PAPEIS = {
    PENDENTE: 'Entra no sistema, mas não cria reservas.',
    PROFESSOR: 'Cria, edita e exclui as próprias reservas; vê só as dele.',
    COORDENACAO: 'Tudo do professor + vê, edita e exclui as reservas de todos.',
    ADMINISTRADOR: 'Acesso total: usuários, grupos, recorrência, backup e administração.',
}


def grupo_professores():
    grupo, _ = Group.objects.get_or_create(name=settings.GRUPO_PROFESSORES)
    return grupo


def papel_de(usuario):
    if usuario.is_superuser:
        return ADMINISTRADOR
    if usuario.is_staff:
        return COORDENACAO
    if usuario.groups.filter(name=settings.GRUPO_PROFESSORES).exists():
        return PROFESSOR
    return PENDENTE


def aplicar_papel(usuario, papel):
    """Ajusta is_superuser, is_staff e o grupo Professores conforme o papel (usuário já salvo)"""
    usuario.is_superuser = papel == ADMINISTRADOR
    usuario.is_staff = papel in (COORDENACAO, ADMINISTRADOR)
    usuario.save(update_fields=['is_superuser', 'is_staff'])
    if papel in (PROFESSOR, COORDENACAO):
        usuario.groups.add(grupo_professores())
    else:
        usuario.groups.remove(grupo_professores())


class UsuarioForm(forms.ModelForm):
    nome = forms.CharField(max_length=150, label='Nome')
    papel = forms.ChoiceField(choices=PAPEIS, label='Papel', initial=PROFESSOR, widget=forms.RadioSelect)
    outros_grupos = forms.ModelMultipleChoiceField(
        queryset=Group.objects.none(), required=False, label='Outros grupos',
        widget=forms.CheckboxSelectMultiple,
    )
    segmentos = forms.ModelMultipleChoiceField(
        queryset=Segmento.objects.none(), required=False, label='Segmentos',
        widget=forms.CheckboxSelectMultiple,
        help_text='Na nova reserva, a pessoa vê só as turmas destes segmentos. Nenhum marcado: vê todas. '
                  'Não vale para administradores.',
    )

    class Meta:
        model = User
        fields = ('email',)
        labels = {'email': 'E-mail'}

    field_order = ('nome', 'email', 'papel', 'segmentos', 'outros_grupos')

    def __init__(self, *args, editor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.editor = editor
        self.order_fields(self.field_order)
        self.fields['email'].required = True
        self.fields['email'].help_text = 'É com este e-mail que a pessoa entra e recebe o código de acesso.'
        self.fields['outros_grupos'].queryset = Group.objects.exclude(name=settings.GRUPO_PROFESSORES).order_by('name')
        self.fields['segmentos'].queryset = Segmento.objects.filter(ativo=True)
        if self.instance.pk:
            perfil = PerfilUsuario.objects.filter(usuario=self.instance).first()
            if perfil:
                self.fields['segmentos'].queryset = (Segmento.objects.filter(ativo=True)
                                                     | perfil.segmentos.all()).distinct()
                self.fields['segmentos'].initial = list(perfil.segmentos.values_list('pk', flat=True))
        if self.instance.pk:
            self.fields['nome'].initial = self.instance.get_full_name()
            self.fields['papel'].initial = papel_de(self.instance)
            self.fields['outros_grupos'].initial = self.instance.groups.exclude(name=settings.GRUPO_PROFESSORES)
        if not self.fields['outros_grupos'].queryset.exists():
            del self.fields['outros_grupos']

    def clean_email(self):
        email = normalizar_email(self.cleaned_data.get('email'))
        if _email_em_uso(email, exceto=self.instance if self.instance.pk else None):
            raise forms.ValidationError('Este e-mail já está em uso por outra conta.')
        return email

    def clean_papel(self):
        papel = self.cleaned_data['papel']
        instancia = self.instance
        if instancia.pk and instancia.is_superuser and papel != ADMINISTRADOR:
            if self.editor and instancia.pk == self.editor.pk:
                raise forms.ValidationError('Você não pode tirar o seu próprio acesso de administrador.')
            if not User.objects.filter(is_superuser=True, is_active=True).exclude(pk=instancia.pk).exists():
                raise forms.ValidationError('Esta é a única conta de administrador ativa; crie outra antes.')
        return papel

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.first_name, usuario.last_name = separar_nome(self.cleaned_data['nome'])
        # Contas criadas por aqui são identificadas pelo e-mail, inclusive administradores novos
        if not usuario.pk or not usuario.is_superuser:
            usuario.username = usuario.email
        if not usuario.pk:
            usuario.set_unusable_password()  # a pessoa define a senha pelo link enviado por e-mail
        usuario.save()
        aplicar_papel(usuario, self.cleaned_data['papel'])
        perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
        perfil.segmentos.set(self.cleaned_data.get('segmentos') or [])
        if 'outros_grupos' in self.fields:
            usuario.groups.set(
                list(self.cleaned_data['outros_grupos'])
                + list(usuario.groups.filter(name=settings.GRUPO_PROFESSORES))
            )
        return usuario


class PermissaoChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, permissao):
        return permissao.name  # já em português ("Pode adicionar horário"), ver permissoes_pt.py


class GrupoForm(forms.ModelForm):
    membros = forms.ModelMultipleChoiceField(
        queryset=User.objects.filter(is_active=True).order_by('first_name', 'last_name', 'email'),
        required=False, label='Membros', widget=forms.CheckboxSelectMultiple,
    )
    permissoes = PermissaoChoiceField(
        queryset=Permission.objects.filter(content_type__app_label='agendamentos')
        .select_related('content_type').order_by('content_type__model', 'codename'),
        required=False, label='Permissões', widget=forms.CheckboxSelectMultiple,
        help_text='Valem no painel de administração. O que cada papel faz no sistema é definido pelo papel do usuário.',
    )

    class Meta:
        model = Group
        fields = ('name',)
        labels = {'name': 'Nome do grupo'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['membros'].label_from_instance = lambda u: f'{u.get_full_name() or u.email} ({u.email})'
        if self.instance.pk:
            self.fields['membros'].initial = self.instance.user_set.all()
            self.fields['permissoes'].initial = self.instance.permissions.all()
            if self.instance.name == settings.GRUPO_PROFESSORES:
                # O sistema usa este nome para saber quem pode agendar
                self.fields['name'].disabled = True
                self.fields['name'].help_text = 'Grupo do sistema: o nome não pode ser alterado.'

    def save(self, commit=True):
        grupo = super().save(commit=True)
        grupo.user_set.set(self.cleaned_data['membros'])
        grupo.permissions.set(self.cleaned_data['permissoes'])
        return grupo
