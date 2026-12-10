"""Formulários dos chamados das salas de aula e do cadastro das salas"""

from django import forms
from django.db.models import Q
from django.utils.html import conditional_escape
from django.utils.safestring import mark_safe

from .models import Chamado, SalaDeAula, Segmento, Turma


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
            'descricao': 'O que aconteceu (opcional)',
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
        # Opcional: o tipo de problema já diz o principal; o texto ajuda quando há o que contar
        return self.cleaned_data['descricao'].strip()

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
        return _limpar_nome(self.cleaned_data['nome'])

    def validate_unique(self):
        """O nome só não pode se repetir no mesmo segmento (Sala 5 do EF I e Sala 5 do EF II existem)"""
        nome, segmento = self.cleaned_data.get('nome'), self.cleaned_data.get('segmento')
        if nome and SalaDeAula.objects.filter(nome__iexact=nome, segmento=segmento).exclude(pk=self.instance.pk).exists():
            self.add_error('nome', 'Já existe uma sala com esse nome neste segmento.')


def salas_em_ordem(consulta=None):
    """Salas pelo segmento (na ordem da escola; sem segmento no fim) e, dentro dele, em ordem natural"""
    from .models import ordem_natural
    consulta = SalaDeAula.objects.all() if consulta is None else consulta
    return sorted(consulta.select_related('segmento'), key=lambda s: (
        s.segmento is None, s.segmento.ordem if s.segmento else 0, s.segmento.nome if s.segmento else '',
        ordem_natural(s.nome)))


class RegistrarAtendimentoForm(forms.Form):
    """Atendimento presencial já feito (como a planilha antiga de suporte): a equipe lança e o chamado já nasce
    resolvido, com o horário de quando foi. O tipo de incidente só aparece para o administrador."""

    quando = forms.DateTimeField(
        label='Quando foi', input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'))
    # Segmento: só filtra a lista de turmas na tela (não é gravado)
    segmento = forms.ModelChoiceField(queryset=Segmento.objects.none(), label='Segmento', required=False,
                                      empty_label='Todos')
    # Turma (10/12/2026): o chamado vai para a sala da turma e guarda a turma
    turma = forms.ModelChoiceField(queryset=Turma.objects.none(), label='Turma/Sala', required=False,
                                   empty_label='Escolha a turma')
    # Sala: à parte só para turma sem sala, vindo do QR da sala ou se não houver turmas no ano (conferida no clean)
    sala = forms.ModelChoiceField(queryset=SalaDeAula.objects.none(), label='Sala', empty_label='Escolha a sala',
                                  required=False)
    professor = forms.CharField(label='Professor', max_length=100, error_messages={'required': 'Informe o professor.'},
                                widget=forms.TextInput(attrs={'placeholder': 'Quem pediu o atendimento',
                                                              'list': 'professores-sugeridos', 'autocomplete': 'off'}))
    # Botões com ícone, como no formulário do QR (07/12/2026): um toque escolhe e troca as sugestões
    tipo = forms.ChoiceField(label='Equipamento', choices=Chamado.TIPOS_ATUAIS, widget=forms.RadioSelect,
                             error_messages={'required': 'Escolha o equipamento.'})
    incidente = forms.ChoiceField(label='Tipo de incidente', choices=Chamado.INCIDENTES, widget=forms.RadioSelect)
    descricao = forms.CharField(label='Problema (opcional)', required=False, max_length=Chamado.TAMANHO_DESCRICAO,
                                widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Toque numa sugestão ou escreva'}))
    solucao = forms.CharField(label='Solução', max_length=2000, error_messages={'required': 'Escreva a solução.'},
                              widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Toque numa sugestão ou escreva'}))

    def __init__(self, *args, administrador=False, **kwargs):
        from django.utils import timezone
        super().__init__(*args, **kwargs)
        salas = salas_em_ordem(SalaDeAula.objects.filter(ativa=True))
        self.fields['sala'].queryset = SalaDeAula.objects.filter(pk__in=[s.pk for s in salas])
        self.fields['sala'].choices = [('', 'Escolha a sala')] + [
            (s.pk, s.nome_com_segmento) for s in salas]
        self._montar_turmas(salas)
        if not self.is_bound:
            self.initial.setdefault('quando', timezone.localtime().replace(second=0, microsecond=0))
        if not administrador:
            del self.fields['incidente']

    def _montar_turmas(self, salas):
        """Turmas ativas do ano letivo atual, por segmento e em ordem natural, com a sala de cada uma
        (para a lista com a sala em cinza). Sem turmas no ano, ficam só os campos de sala, como antes."""
        from .models import ano_atual, ordem_natural
        salas_ativas = {s.pk for s in salas}
        turmas = sorted(Turma.objects.filter(ativo=True, ano=ano_atual()).select_related('segmento', 'sala__segmento'),
                        key=lambda t: (t.segmento.ordem, t.segmento.nome, ordem_natural(t.nome)))
        if not turmas:
            del self.fields['turma'], self.fields['segmento']
            self.fields['sala'].required = True
            self.turmas_da_lista, self.mostrar_sala = [], True
            return

        def sala_de(turma):
            return turma.sala if turma.sala_id in salas_ativas else None

        def nome_da_sala(turma):
            """Só o nome ("Sala 5"); com o segmento quando a sala é de outro segmento que o da turma"""
            sala = sala_de(turma)
            if not sala:
                return ''
            return sala.nome if sala.segmento_id == turma.segmento_id else sala.nome_com_segmento

        self.fields['turma'].queryset = Turma.objects.filter(pk__in=[t.pk for t in turmas])
        self.fields['turma'].choices = [('', 'Escolha a turma')] + [
            (t.pk, f'{t.nome} · {nome_da_sala(t) or "sem sala"}') for t in turmas]
        segmentos = []
        for t in turmas:
            if t.segmento not in segmentos:
                segmentos.append(t.segmento)
        self.fields['segmento'].queryset = Segmento.objects.filter(pk__in=[s.pk for s in segmentos])
        self.fields['segmento'].choices = [('', 'Todos')] + [(s.pk, s.nome) for s in segmentos]
        self.turmas_da_lista = [
            {'id': str(t.pk), 'nome': t.nome, 'segmento': str(t.segmento_id), 'grupo': t.segmento.nome,
             'sala': nome_da_sala(t)} for t in turmas]
        self.turmas_sem_sala = {t.pk for t in turmas if not sala_de(t)}
        self._salas_ativas = salas_ativas
        # Campo Sala aberto: veio do QR (sala no endereço), ou voltou com turma sem sala ou com erro na sala
        escolhida = str(self['turma'].value() or '')
        self.mostrar_sala = bool(
            self.initial.get('sala') and not self.is_bound
            or self.is_bound and (self.data.get('sala') or escolhida in {str(pk) for pk in self.turmas_sem_sala}))

    def clean(self):
        dados = super().clean()
        turma, sala = dados.get('turma'), dados.get('sala')
        if 'turma' not in self.fields:
            return dados
        if turma and turma.sala_id in self._salas_ativas:
            dados['sala'] = turma.sala
        elif not sala:
            if turma:
                self.add_error('sala', f'A turma {turma.nome} não tem sala cadastrada: escolha a sala.')
                self.mostrar_sala = True
            elif not self.errors.get('turma'):
                self.add_error('turma', 'Escolha a turma.')
        return dados

    def clean_quando(self):
        from datetime import timedelta

        from django.utils import timezone
        quando = self.cleaned_data['quando']
        if quando > timezone.now() + timedelta(minutes=5):
            raise forms.ValidationError('O atendimento não pode estar no futuro.')
        if quando < timezone.now() - timedelta(days=60):
            raise forms.ValidationError('Só dá para registrar atendimentos dos últimos 60 dias.')
        return quando

    def clean_professor(self):
        nome = ' '.join(self.cleaned_data['professor'].split())
        if not nome:
            raise forms.ValidationError('Informe o professor.')
        return nome

    def clean_solucao(self):
        texto = self.cleaned_data['solucao'].strip()
        if not texto:
            raise forms.ValidationError('Escreva a solução.')
        return texto


class FiltroRelatorioChamadosForm(forms.Form):
    """Relatórios → Chamados: período, segmento, sala e equipamento; o tipo de incidente só para o administrador"""
    data_inicio = forms.DateField(required=False, label='De', widget=forms.DateInput(attrs={'type': 'date'}))
    data_fim = forms.DateField(required=False, label='Até', widget=forms.DateInput(attrs={'type': 'date'}))
    segmento = forms.ModelChoiceField(queryset=Segmento.objects.all(), required=False, label='Segmento',
                                      empty_label='Todos os segmentos')
    sala = forms.ModelChoiceField(queryset=SalaDeAula.objects.all(), required=False, label='Sala',
                                  empty_label='Todas as salas')
    tipo = forms.ChoiceField(choices=[('', 'Todos os equipamentos')] + Chamado.TIPOS, required=False, label='Equipamento')
    incidente = forms.ChoiceField(choices=[('', 'Todos os incidentes')] + Chamado.INCIDENTES, required=False,
                                  label='Tipo de incidente')

    def __init__(self, *args, administrador=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not administrador:
            del self.fields['incidente']
        self.fields['segmento'].label_from_instance = lambda segmento: segmento.nome_completo or segmento.nome
        # Por segmento e em ordem natural (Sala 2 antes da Sala 10), com o segmento ao lado do nome
        self.fields['sala'].choices = [('', 'Todas as salas')] + [(s.pk, s.nome_com_segmento) for s in salas_em_ordem()]

    def clean(self):
        dados = super().clean()
        inicio, fim = dados.get('data_inicio'), dados.get('data_fim')
        if inicio and fim and inicio > fim:
            raise forms.ValidationError('A data inicial deve ser anterior à final.')
        return dados
