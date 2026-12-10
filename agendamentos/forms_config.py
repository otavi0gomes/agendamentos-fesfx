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
        fields = ('reserva_max_dias', 'horario_bloqueia_ao_iniciar', 'noturno_ativo', 'lembrete_vespera', 'resumo_semanal', 'backup_por_email', 'dias_fechados', 'ambiente_padrao',
                  'agenda_publica', 'confirmar_uso_no_login',
                  'chamado_assumir_urgente', 'chamado_assumir_normal', 'chamado_resolver_dias')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['ambiente_padrao'].queryset = Ambiente.objects.filter(ativo=True)
        self.fields['ambiente_padrao'].empty_label = 'Nenhum (primeiro da lista)'
        self.initial['dias_fechados'] = list(self.instance.lista_dias_fechados())
        # Em branco volta ao padrão (1 hora)
        self.fields['horario_bloqueia_ao_iniciar'].help_text = (
            'Desmarcado: o horário de hoje aceita reserva durante a aula, até faltarem 20 minutos para ela terminar.')
        for campo, minimo, maximo in (('chamado_assumir_urgente', 5, 240), ('chamado_assumir_normal', 15, 1440),
                                      ('chamado_resolver_dias', 1, 30)):
            self.fields[campo].required = False
            self.fields[campo].widget.attrs.update({'min': minimo, 'max': maximo})

    def clean_chamado_assumir_urgente(self):
        return self.cleaned_data.get('chamado_assumir_urgente') or 15

    def clean_chamado_assumir_normal(self):
        return self.cleaned_data.get('chamado_assumir_normal') or 120

    def clean_chamado_resolver_dias(self):
        return self.cleaned_data.get('chamado_resolver_dias') or 3


    def clean_dias_fechados(self):
        dias = sorted(set(self.cleaned_data['dias_fechados']))
        if len(dias) == 7:
            raise forms.ValidationError('Pelo menos um dia da semana precisa ter aula.')
        return dias


    def save(self, commit=True):
        config = super().save(commit=False)
        config.dias_fechados = ','.join(str(d) for d in self.cleaned_data['dias_fechados'])
        if commit:
            config.save()
        return config


class AmbienteForm(forms.ModelForm):
    """Novo ambiente ou edição (o código é criado a partir do nome e não muda depois)"""

    class Meta:
        model = Ambiente
        fields = ('nome', 'capacidade', 'descricao')
        labels = {'nome': 'Nome', 'capacidade': 'Capacidade (lugares)', 'descricao': 'Descrição'}
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex.: Laboratório de Informática 2'}),
            'descricao': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Opcional: o que tem no ambiente, observações...'}),
        }

    def clean_nome(self):
        nome = ' '.join(self.cleaned_data['nome'].split())
        repetido = Ambiente.objects.filter(nome__iexact=nome).exclude(pk=self.instance.pk)
        if repetido.exists():
            raise forms.ValidationError('Já existe um ambiente com esse nome.')
        return nome

    def save(self, commit=True):
        ambiente = super().save(commit=False)
        if not ambiente.codigo:
            ambiente.codigo = codigo_livre(ambiente.nome)
        if commit:
            ambiente.save()
        return ambiente


def codigo_livre(nome):
    """Código curto e único a partir do nome, ex.: "Laboratório 2" -> LABORATORIO_2"""
    from django.utils.text import slugify
    base = (slugify(nome).replace('-', '_').upper() or 'AMBIENTE')[:16]
    codigo, n = base, 2
    while Ambiente.objects.filter(codigo=codigo).exists():
        codigo, n = f'{base}_{n}', n + 1
    return codigo
