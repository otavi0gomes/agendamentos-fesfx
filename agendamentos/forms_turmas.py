"""Formulários da tela de turmas e segmentos (só administrador)"""

from datetime import timedelta

from django import forms
from django.conf import settings
from django.utils.text import slugify

from .models import Segmento, Turma


def _limpar_nome(valor):
    return ' '.join((valor or '').split())


class TurmaForm(forms.ModelForm):
    class Meta:
        model = Turma
        fields = ('nome', 'segmento', 'ativo')
        labels = {'nome': 'Nome da turma', 'segmento': 'Segmento', 'ativo': 'Ativa (aparece na nova reserva)'}
        help_texts = {'nome': 'Como aparece nas reservas, ex.: 7º B ou 2º EM A.', 'ativo': ''}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        segmentos = Segmento.objects.filter(ativo=True)
        if self.instance.pk:
            segmentos = segmentos | Segmento.objects.filter(pk=self.instance.segmento_id)
        self.fields['segmento'].queryset = segmentos.distinct().order_by('ordem', 'nome')
        self.fields['segmento'].empty_label = None
        self.fields['nome'].widget.attrs.update({'autofocus': True, 'autocomplete': 'off'})

    def clean_nome(self):
        nome = _limpar_nome(self.cleaned_data.get('nome'))
        repetida = Turma.objects.filter(nome__iexact=nome).exclude(pk=self.instance.pk).first()
        if repetida:
            raise forms.ValidationError(f'Já existe a turma "{repetida.nome}" ({repetida.segmento}).')
        return nome


class SegmentoForm(forms.ModelForm):
    class Meta:
        model = Segmento
        fields = ('nome', 'ordem', 'ativo')
        labels = {'nome': 'Nome do segmento', 'ordem': 'Posição nas listas', 'ativo': 'Ativo'}
        help_texts = {
            'nome': 'Curto, como aparece ao lado da turma: EF I, EF II, EM.',
            'ordem': 'Menor aparece primeiro.',
            'ativo': 'Segmento inativo não aparece ao cadastrar turmas.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['nome'].widget.attrs.update({'autofocus': True, 'autocomplete': 'off'})

    def clean_nome(self):
        nome = _limpar_nome(self.cleaned_data.get('nome'))
        if Segmento.objects.filter(nome__iexact=nome).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Já existe um segmento com esse nome.')
        return nome

    def save(self, commit=True):
        segmento = super().save(commit=False)
        # O código interno é criado uma vez a partir do nome e não muda depois
        # (ele dá a cor da etiqueta; os segmentos que vêm com o sistema já têm o seu)
        if not segmento.codigo:
            base = slugify(segmento.nome).upper().replace('-', '_')[:8] or 'SEG'
            codigo, n = base, 2
            while Segmento.objects.filter(codigo=codigo).exists():
                codigo, n = f'{base[:7]}{n}', n + 1
            segmento.codigo = codigo
        if commit:
            segmento.save()
        return segmento


class DiasSemAulaForm(forms.Form):
    """Um dia ou um período (recesso, férias) sem aula"""
    inicio = forms.DateField(label='Data', widget=forms.DateInput(attrs={'type': 'date'}))
    fim = forms.DateField(
        label='Até (opcional)', required=False, widget=forms.DateInput(attrs={'type': 'date'}),
        help_text='Para um período, como recesso ou férias.',
    )
    descricao = forms.CharField(label='Motivo', max_length=100,
                                widget=forms.TextInput(attrs={'placeholder': 'Ex.: Feriado de Tiradentes'}))

    def clean(self):
        dados = super().clean()
        inicio, fim = dados.get('inicio'), dados.get('fim')
        if inicio and fim:
            if fim < inicio:
                self.add_error('fim', 'A data final deve ser depois da inicial.')
            elif (fim - inicio).days > 120:
                self.add_error('fim', 'Período longo demais (mais de 120 dias).')
        return dados

    def datas(self):
        """Datas do período que precisam ser cadastradas (os domingos já são fechados)"""
        inicio = self.cleaned_data['inicio']
        fim = self.cleaned_data.get('fim') or inicio
        dias = [inicio + timedelta(days=n) for n in range((fim - inicio).days + 1)]
        return [d for d in dias if d.weekday() not in settings.DIAS_FECHADOS] or dias
