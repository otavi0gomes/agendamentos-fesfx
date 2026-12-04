"""Formulários dos chamados das salas de aula e do cadastro das salas"""

from django import forms
from django.db.models import Q
from django.utils.html import conditional_escape
from django.utils.safestring import mark_safe

from .models import Chamado, SalaDeAula, Segmento


class ImpedeAulaField(forms.TypedChoiceField):
    """"A aula parou?" como escolha clara (Sim / Não), e não uma caixinha fácil de esquecer: é ela que
    define a urgência. Aceita também o "on" de uma caixa de seleção (formulários antigos ainda abertos)."""

    def __init__(self, **kwargs):
        super().__init__(choices=[('sim', 'Sim, a aula parou'), ('nao', 'Não, dá para continuar')],
                         coerce=lambda valor: valor == 'sim', empty_value=False, widget=forms.RadioSelect,
                         error_messages={'required': 'Diga se o problema impede a aula.'}, **kwargs)

    def to_python(self, value):
        return {'on': 'sim', 'True': 'sim', 'true': 'sim', 'False': 'nao', 'false': 'nao'}.get(value, value)

    def prepare_value(self, value):
        return {True: 'sim', False: 'nao'}.get(value, value)


class ChamadoForm(forms.ModelForm):
    """Formulário aberto pelo QR da sala (com ou sem login). A sala vem do QR."""

    # Campo invisível para pessoas (fica fora da tela pelo CSS): só robôs preenchem
    site = forms.CharField(required=False, label='Deixe em branco',
                           widget=forms.TextInput(attrs={'autocomplete': 'off', 'tabindex': '-1'}))

    impede_aula = ImpedeAulaField(label='O problema impede a aula?')

    class Meta:
        model = Chamado
        fields = ('professor', 'tipo', 'descricao', 'impede_aula')
        labels = {
            'professor': 'Professor',
            'tipo': 'Tipo de problema',
            'descricao': 'O que aconteceu',
            'impede_aula': 'O problema impede a aula',
        }
        widgets = {
            'professor': forms.TextInput(attrs={'placeholder': 'Seu nome', 'autocomplete': 'name'}),
            'tipo': forms.RadioSelect,
            'descricao': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Ex.: o projetor não liga, a luz pisca e apaga.'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['professor'].help_text = ''  # o texto de ajuda do modelo é para a equipe, não para quem preenche
        # Só a lista atual, sem a opção vazia "---------". Depois da "/" a linha pode quebrar no celular
        # ("Software/Programas" não cabia no botão)
        self.fields['tipo'].choices = [(codigo, mark_safe(conditional_escape(rotulo).replace('/', '/<wbr>')))
                                       for codigo, rotulo in Chamado.TIPOS_ATUAIS]
        self.fields['descricao'].max_length = Chamado.TAMANHO_DESCRICAO
        self.fields['descricao'].widget.attrs['maxlength'] = Chamado.TAMANHO_DESCRICAO

    def clean_professor(self):
        nome = ' '.join(self.cleaned_data['professor'].split())
        if not nome:
            raise forms.ValidationError('Informe o nome do professor.')
        return nome

    def clean_descricao(self):
        texto = self.cleaned_data['descricao'].strip()
        if not texto:
            raise forms.ValidationError('Conte o que aconteceu.')
        return texto

    @property
    def robo(self):
        """O campo invisível veio preenchido"""
        return bool(self.data.get('site', '').strip())


def _limpar_nome(nome):
    return ' '.join((nome or '').split())


class NovasSalasForm(forms.Form):
    """Uma ou várias salas de uma vez: um nome por linha"""

    nomes = forms.CharField(
        label='Nomes das salas', widget=forms.Textarea(attrs={'rows': 6, 'placeholder': 'Sala 1\nSala 2\nSala 3'}),
        help_text='Um nome por linha. Nomes que já existem são ignorados.',
    )
    segmento = forms.ModelChoiceField(
        queryset=Segmento.objects.none(), required=False, label='Segmento', empty_label='Sem segmento',
        help_text='Vale para todas as salas desta lista. Dá para mudar depois, sala por sala.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['segmento'].queryset = Segmento.objects.filter(ativo=True)

    def clean_nomes(self):
        nomes, vistos = [], set()
        for linha in self.cleaned_data['nomes'].splitlines():
            nome = _limpar_nome(linha)
            if not nome or nome.lower() in vistos:
                continue
            if len(nome) > 60:
                raise forms.ValidationError(f'Nome muito longo (até 60 letras): "{nome[:30]}…".')
            vistos.add(nome.lower())
            nomes.append(nome)
        if not nomes:
            raise forms.ValidationError('Escreva pelo menos um nome.')
        if len(nomes) > 200:
            raise forms.ValidationError('No máximo 200 salas de uma vez.')
        return nomes


class SalaForm(forms.ModelForm):
    """Renomear uma sala ou mudar o segmento (o QR continua o mesmo)"""

    class Meta:
        model = SalaDeAula
        fields = ('nome', 'segmento')
        labels = {'nome': 'Nome', 'segmento': 'Segmento'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        atual = self.instance.segmento_id
        self.fields['segmento'].queryset = Segmento.objects.filter(Q(ativo=True) | Q(pk=atual))
        self.fields['segmento'].empty_label = 'Sem segmento'

    def clean_nome(self):
        nome = _limpar_nome(self.cleaned_data['nome'])
        if SalaDeAula.objects.filter(nome__iexact=nome).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Já existe uma sala com esse nome.')
        return nome
