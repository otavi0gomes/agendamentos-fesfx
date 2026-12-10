"""Formulários da tela de turmas e segmentos (só administrador)"""

from datetime import timedelta

from django import forms
from django.conf import settings
from django.db.models import Q
from django.utils.text import slugify

from django.utils import timezone

from .config import regras
from .models import CORES, Ambiente, Segmento, Turma


def _limpar_nome(valor):
    return ' '.join((valor or '').split())


def _anos_letivos():
    atual = timezone.localdate().year
    anos = set(Turma.objects.values_list('ano', flat=True)) | {atual, atual + 1}
    return sorted(anos, reverse=True)


def _segmentos_ativos(incluir=None):
    segmentos = Segmento.objects.filter(ativo=True)
    if incluir:
        segmentos = segmentos | Segmento.objects.filter(pk=incluir)
    return segmentos.distinct().order_by('ordem', 'nome')


def _professores():
    """Quem pode ser ligado a uma turma: professores e coordenação ativos (o administrador vê todas)"""
    from django.contrib.auth.models import User
    from django.db.models import Q
    return (User.objects.filter(is_active=True, is_superuser=False)
            .filter(Q(groups__name=settings.GRUPO_PROFESSORES) | Q(is_staff=True))
            .distinct().order_by('first_name', 'last_name', 'email'))


class ProfessoresField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, usuario):
        return usuario.get_full_name() or usuario.email


class TurmaForm(forms.ModelForm):
    professores = ProfessoresField(
        queryset=Turma.objects.none(), required=False, label='Professores da turma',
        widget=forms.CheckboxSelectMultiple,
        help_text='Quem tem turmas marcadas vê só elas na nova reserva. Também dá para ligar pela tela Usuários.',
    )

    class Meta:
        model = Turma
        fields = ('nome', 'segmento', 'sala', 'ano', 'ativo')
        labels = {'nome': 'Nome da turma', 'segmento': 'Segmento', 'sala': 'Sala', 'ano': 'Ano letivo',
                  'ativo': 'Ativa (aparece na nova reserva)'}
        help_texts = {'nome': 'Como aparece nas reservas, ex.: 7º B ou 2º EM A.', 'ativo': '',
                      'sala': 'Opcional. No Registrar atendimento, escolher a turma manda o chamado para esta sala.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['segmento'].queryset = _segmentos_ativos(self.instance.segmento_id if self.instance.pk else None)
        self.fields['segmento'].empty_label = None
        # Sala: as salas de aula ativas, em ordem natural (Sala 2 antes de Sala 10), e a atual mesmo se desativada
        from .models import SalaDeAula, ordem_natural
        salas = SalaDeAula.objects.filter(ativa=True)
        if self.instance.pk and self.instance.sala_id:
            salas = SalaDeAula.objects.filter(Q(ativa=True) | Q(pk=self.instance.sala_id))
        # Primeiro as do segmento da turma; o segmento vai ao lado do nome (Sala 5 existe no EF I e no EF II)
        do_segmento = self.instance.segmento_id if self.instance.pk else self.initial.get('segmento')
        salas = sorted(salas.select_related('segmento'), key=lambda s: (
            str(s.segmento_id) != str(do_segmento), s.segmento.ordem if s.segmento else 99, ordem_natural(s.nome)))
        self.fields['sala'].queryset = SalaDeAula.objects.filter(pk__in=[s.pk for s in salas])
        self.fields['sala'].choices = [('', 'Sem sala')] + [(s.pk, s.nome_com_segmento) for s in salas]
        self.fields['ano'].widget = forms.Select(choices=[(a, a) for a in _anos_letivos()])
        self.fields['nome'].widget.attrs.update({'autofocus': True, 'autocomplete': 'off'})
        self.fields['professores'].queryset = _professores()
        if self.instance.pk:
            self.fields['professores'].initial = list(
                self.instance.perfis.values_list('usuario_id', flat=True))

    def save(self, commit=True):
        turma = super().save(commit=commit)
        if commit:
            self.salvar_professores(turma)
        return turma

    def salvar_professores(self, turma):
        from .models import PerfilUsuario
        escolhidos = list(self.cleaned_data.get('professores') or [])
        perfis = [PerfilUsuario.objects.get_or_create(usuario=u)[0] for u in escolhidos]
        turma.perfis.set(perfis)

    def clean_nome(self):
        return _limpar_nome(self.cleaned_data.get('nome'))

    def clean(self):
        dados = super().clean()
        nome, ano = dados.get('nome'), dados.get('ano')
        if nome and ano:
            repetida = Turma.objects.filter(nome__iexact=nome, ano=ano).exclude(pk=self.instance.pk).first()
            if repetida:
                self.add_error('nome', f'Já existe a turma "{repetida.nome}" em {ano} ({repetida.segmento}).')
        return dados


class VariasTurmasForm(forms.Form):
    """Cadastra várias turmas de um segmento colando a lista (uma por linha)"""
    segmento = forms.ModelChoiceField(queryset=Segmento.objects.none(), empty_label=None, label='Segmento')
    ano = forms.TypedChoiceField(coerce=int, label='Ano letivo')
    nomes = forms.CharField(
        label='Turmas', widget=forms.Textarea(attrs={'rows': 10, 'placeholder': '60\n61\n62'}),
        help_text='Uma por linha (vírgula também serve). As que já existem nesse ano são ignoradas.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['segmento'].queryset = _segmentos_ativos()
        self.fields['ano'].choices = [(a, a) for a in _anos_letivos()]
        self.fields['ano'].initial = timezone.localdate().year

    def clean_nomes(self):
        vistos, nomes = set(), []
        for parte in self.cleaned_data['nomes'].replace(',', '\n').splitlines():
            nome = _limpar_nome(parte)
            if nome and nome.lower() not in vistos:
                vistos.add(nome.lower())
                nomes.append(nome)
        if not nomes:
            raise forms.ValidationError('Escreva pelo menos uma turma.')
        if any(len(n) > 50 for n in nomes):
            raise forms.ValidationError('Cada turma pode ter até 50 caracteres.')
        return nomes


class SegmentoForm(forms.ModelForm):
    class Meta:
        model = Segmento
        fields = ('nome', 'nome_completo', 'cor', 'ordem', 'ativo')
        labels = {'nome': 'Nome do segmento', 'nome_completo': 'Nome por extenso', 'cor': 'Cor da etiqueta',
                  'ordem': 'Posição nas listas', 'ativo': 'Ativo'}
        widgets = {'cor': forms.RadioSelect}
        help_texts = {
            'nome': 'Curto, como aparece ao lado da turma: EF I, EF II, EM.',
            'nome_completo': 'Como aparece nos relatórios, no PDF e na planilha: Ensino Fundamental 1, Ensino Médio.',
            'ordem': 'Menor aparece primeiro.',
            'ativo': 'Segmento inativo não aparece ao cadastrar turmas.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['nome'].widget.attrs.update({'autofocus': True, 'autocomplete': 'off'})
        if not self.instance.pk:
            # Segmento novo começa numa cor que ainda ninguém usa
            usadas = set(Segmento.objects.values_list('cor', flat=True))
            self.initial.setdefault('cor', next((c for c, _ in CORES if c not in usadas), 'cinza'))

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
    ambiente = forms.ModelChoiceField(
        label='Ambiente', required=False, queryset=Ambiente.objects.filter(ativo=True),
        empty_label='Escola toda', help_text='Escolha um ambiente para bloquear só ele (ex.: manutenção).',
    )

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
        fechados = regras().dias_fechados
        return [d for d in dias if d.weekday() not in fechados] or dias
