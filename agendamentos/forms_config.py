"""Formulário da tela Configurações (só administrador)"""

from django import forms

from .dias import NOMES_DIAS
from .models import Ambiente, Configuracao


class ConfiguracaoForm(forms.ModelForm):
    dias_fechados = forms.TypedMultipleChoiceField(
        choices=[(i, nome.capitalize()) for i, nome in enumerate(NOMES_DIAS)], coerce=int, required=False,
        widget=forms.CheckboxSelectMultiple, label='Dias da semana sem aula',
        help_text='Feriados e recessos ficam em "Dias sem aula".',
    )

    class Meta:
        model = Configuracao
        fields = ('reserva_max_dias', 'horario_bloqueia_ao_iniciar', 'noturno_ativo', 'lembrete_vespera', 'dias_fechados', 'ambiente_padrao',
                  'cadastro_dominios', 'agenda_publica')
        widgets = {'cadastro_dominios': forms.TextInput(attrs={'placeholder': 'csfx.com.br'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['ambiente_padrao'].queryset = Ambiente.objects.filter(ativo=True)
        self.fields['ambiente_padrao'].empty_label = 'Nenhum (primeiro da lista)'
        self.initial['dias_fechados'] = list(self.instance.lista_dias_fechados())

    def clean_dias_fechados(self):
        dias = sorted(set(self.cleaned_data['dias_fechados']))
        if len(dias) == 7:
            raise forms.ValidationError('Pelo menos um dia da semana precisa ter aula.')
        return dias

    def clean_cadastro_dominios(self):
        dominios = [d.strip().lower().lstrip('@') for d in self.cleaned_data['cadastro_dominios'].split(',') if d.strip()]
        invalidos = [d for d in dominios if '.' not in d or ' ' in d]
        if invalidos:
            raise forms.ValidationError(f'Domínio inválido: {", ".join(invalidos)}. Use só a parte depois do @, ex.: csfx.com.br.')
        return ', '.join(dominios)

    def save(self, commit=True):
        config = super().save(commit=False)
        config.dias_fechados = ','.join(str(d) for d in self.cleaned_data['dias_fechados'])
        if commit:
            config.save()
        return config
