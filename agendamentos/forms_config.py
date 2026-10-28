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
                  'cadastro_dominios', 'agenda_publica', 'confirmar_uso_no_login', 'prazo_lista_espera',
                  'ligar_computadores', 'minutos_ligar_antes')
        widgets = {'cadastro_dominios': forms.TextInput(attrs={'placeholder': 'csfx.com.br'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['ambiente_padrao'].queryset = Ambiente.objects.filter(ativo=True)
        self.fields['ambiente_padrao'].empty_label = 'Nenhum (primeiro da lista)'
        self.initial['dias_fechados'] = list(self.instance.lista_dias_fechados())
        # Em branco volta ao padrão (1 hora)
        self.fields['horario_bloqueia_ao_iniciar'].help_text = (
            'Desmarcado: o horário de hoje aceita reserva durante a aula, até faltarem 15 minutos para ela terminar.')
        self.fields['prazo_lista_espera'].required = False
        self.fields['prazo_lista_espera'].widget.attrs.update({'min': 15, 'max': 240, 'step': 5})
        self.fields['minutos_ligar_antes'].required = False
        self.fields['minutos_ligar_antes'].widget.attrs.update({'min': 5, 'max': 60})

    def clean_prazo_lista_espera(self):
        return self.cleaned_data.get('prazo_lista_espera') or 60

    def clean_minutos_ligar_antes(self):
        return self.cleaned_data.get('minutos_ligar_antes') or 10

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


class AmbienteForm(forms.ModelForm):
    """Novo ambiente ou edição (o código é criado a partir do nome e não muda depois)"""

    class Meta:
        model = Ambiente
        fields = ('nome', 'capacidade', 'unidades', 'descricao', 'computadores')
        labels = {'nome': 'Nome', 'capacidade': 'Capacidade (lugares)', 'unidades': 'Unidades (equipamento)',
                  'descricao': 'Descrição', 'computadores': 'Computadores (para ligar antes da aula)'}
        help_texts = {'unidades': 'Só para equipamentos divididos entre turmas (ex.: 30 notebooks). '
                                  'Deixe vazio para um ambiente comum, com uma reserva por horário.'}
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex.: Laboratório de Informática 2'}),
            'descricao': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Opcional: equipamentos, observações...'}),
            'computadores': forms.Textarea(attrs={'rows': 3, 'placeholder': 'PC01 00:1A:2B:3C:4D:5E'}),
        }

    def clean_computadores(self):
        from .services.wol import linhas_invalidas
        texto = self.cleaned_data.get('computadores', '').strip()
        erradas = linhas_invalidas(texto)
        if erradas:
            raise forms.ValidationError(f'Sem endereço MAC reconhecível: {", ".join(erradas[:3])}. '
                                        'Use o formato 00:1A:2B:3C:4D:5E (um por linha).')
        return texto

    def clean_nome(self):
        nome = ' '.join(self.cleaned_data['nome'].split())
        repetido = Ambiente.objects.filter(nome__iexact=nome).exclude(pk=self.instance.pk)
        if repetido.exists():
            raise forms.ValidationError('Já existe um ambiente com esse nome.')
        return nome

    def clean_unidades(self):
        unidades = self.cleaned_data.get('unidades')
        if unidades is not None and unidades < 2:
            raise forms.ValidationError('Um equipamento tem pelo menos 2 unidades. Para uma só, deixe vazio.')
        if self.instance.pk and not unidades and self.instance.eh_equipamento:
            from django.db.models import Count
            from .models import Agendamento
            dividido = (Agendamento.objects.futuros().filter(ambiente=self.instance)
                        .values('data', 'horario').annotate(n=Count('pk')).filter(n__gt=1).exists())
            if dividido:
                raise forms.ValidationError('Há horários futuros com mais de uma reserva neste equipamento. '
                                            'Para virar um ambiente comum, deixe uma reserva por horário antes.')
        return unidades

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
