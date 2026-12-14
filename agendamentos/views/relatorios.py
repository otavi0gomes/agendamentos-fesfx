from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from datetime import timedelta

from ..config import horarios_em_uso
from ..dias import ambientes_bloqueados, dias_sem_aula, esta_fechado
from ..forms import FiltroPeriodoForm
from ..utils import celula_csv_segura
from ..models import Agendamento, Ambiente, Horario
from ..services.graficos import linha_do_tempo
from ..services.pdf import gerar_pdf_agendamentos
from .comum import _escopo

DIAS_SEMANA = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']


def _troca_de_mes(form):
    """Setas ‹ mês › no filtro dos Relatórios (11/12/2026): cada uma preenche De e Até com o mês inteiro.

    O mês de referência é o do "De" escolhido; sem ele, o mês atual. 'ativo' diz se o filtro é exatamente esse mês."""
    from ..services.resumo_mes import NOMES_MESES
    dados = form.cleaned_data if form.is_valid() else {}
    inicio, fim = dados.get('data_inicio'), dados.get('data_fim')
    base = (inicio or timezone.localdate()).replace(day=1)

    def mes(primeiro):
        ultimo = (primeiro + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        return {'data_inicio': primeiro.isoformat(), 'data_fim': ultimo.isoformat(),
                'nome': f'{NOMES_MESES[primeiro.month - 1].capitalize()} de {primeiro.year}', 'primeiro': primeiro, 'ultimo': ultimo}

    atual = mes(base)
    return {
        'atual': atual,
        'anterior': mes((base - timedelta(days=1)).replace(day=1)),
        'proximo': mes((base + timedelta(days=32)).replace(day=1)),
        'ativo': inicio == atual['primeiro'] and fim == atual['ultimo'],
    }


def _descrever_filtro(form):
    if not form.is_valid():
        return 'Agendamentos futuros'
    dados = form.cleaned_data
    partes = []
    if dados.get('data_inicio'):
        partes.append(f'de {dados["data_inicio"]:%d/%m/%Y}')
    if dados.get('data_fim'):
        partes.append(f'até {dados["data_fim"]:%d/%m/%Y}')
    if dados.get('ambiente'):
        partes.append(dados['ambiente'].nome)
    if dados.get('segmento'):
        partes.append(dados['segmento'].por_extenso)
    if dados.get('turma'):
        partes.append(f'turma {dados["turma"]}')
    return ', '.join(partes) or 'Agendamentos futuros'


def ocupacao(inicio, fim, ambiente=None):
    """Quanto de cada ambiente foi reservado no período, por turno (de todos os professores).

    Capacidade = dias de aula do período x horários do turno, sem os dias em que o ambiente
    esteve bloqueado (manutenção). Devolve {'turnos': [...], 'linhas': [{ambiente, celulas, total}]}.
    """
    datas = [inicio + timedelta(days=n) for n in range((fim - inicio).days + 1)]
    sem_aula = dias_sem_aula(inicio, fim)
    abertos = [d for d in datas if not esta_fechado(d, sem_aula)]
    bloqueados = ambientes_bloqueados(inicio, fim)
    horarios_por_turno = {}
    for horario in horarios_em_uso():
        horarios_por_turno[horario.turno] = horarios_por_turno.get(horario.turno, 0) + 1
    turnos = [(codigo, nome) for codigo, nome in Horario.TURNO_CHOICES if codigo in horarios_por_turno]

    ambientes = [ambiente] if ambiente else list(Ambiente.objects.filter(ativo=True))
    reservas = {}
    for amb, turno, n in (Agendamento.objects.filter(data__gte=inicio, data__lte=fim, ambiente__in=ambientes)
                          .values('ambiente', 'horario__turno').annotate(n=Count('pk'))
                          .values_list('ambiente', 'horario__turno', 'n')):
        reservas[(amb, turno)] = n

    linhas = []
    for amb in ambientes:
        dias = sum(1 for d in abertos if (d, amb.pk) not in bloqueados)
        celulas, usados, capacidade_total = [], 0, 0
        for codigo, _nome in turnos:
            capacidade = dias * horarios_por_turno[codigo]
            n = reservas.get((amb.pk, codigo), 0)
            usados, capacidade_total = usados + n, capacidade_total + capacidade
            celulas.append({'reservas': n, 'capacidade': capacidade,
                            'porcentagem': round(100 * n / capacidade) if capacidade else 0})
        linhas.append({'ambiente': amb, 'celulas': celulas,
                       'porcentagem': round(100 * usados / capacidade_total) if capacidade_total else 0})
    return {'turnos': turnos, 'linhas': linhas, 'inicio': inicio, 'fim': fim, 'dias': len(abertos)}


def _nivel(porcentagem):
    """0 a 4, para a cor do mapa de uso (mais forte = mais cheio)"""
    if porcentagem <= 0:
        return 0
    return min(4, 1 + porcentagem // 25)


def mapa_de_uso(inicio, fim, ambiente=None):
    """Horários x dias da semana: a parte reservada de cada um no período (somando os ambientes,
    ou só o do filtro). Também devolve os horários que não tiveram nenhuma reserva."""
    datas = [inicio + timedelta(days=n) for n in range((fim - inicio).days + 1)]
    sem_aula = dias_sem_aula(inicio, fim)
    abertos = [d for d in datas if not esta_fechado(d, sem_aula)]
    bloqueados = ambientes_bloqueados(inicio, fim)
    ambientes = [ambiente] if ambiente else list(Ambiente.objects.filter(ativo=True))
    ids = [a.pk for a in ambientes]
    horarios = list(horarios_em_uso().order_by('inicio'))

    # Quantos ambientes abertos cada dia da semana somou no período
    capacidade_dia = [0] * 7
    for data in abertos:
        capacidade_dia[data.weekday()] += sum(1 for pk in ids if (data, pk) not in bloqueados)
    dias = [n for n in range(7) if capacidade_dia[n]]

    reservas = {}
    for data, horario_id, n in (Agendamento.objects.filter(data__in=abertos, ambiente_id__in=ids)
                                .values('data', 'horario').annotate(n=Count('pk'))
                                .values_list('data', 'horario', 'n')):
        chave = (data.weekday(), horario_id)
        reservas[chave] = reservas.get(chave, 0) + n

    linhas, sem_reserva = [], []
    for horario in horarios:
        celulas = []
        for dia in dias:
            n = reservas.get((dia, horario.pk), 0)
            porcentagem = round(100 * n / capacidade_dia[dia]) if capacidade_dia[dia] else 0
            celulas.append({'reservas': n, 'capacidade': capacidade_dia[dia], 'porcentagem': porcentagem,
                            'nivel': _nivel(porcentagem)})
            if not n:
                sem_reserva.append(f'{DIAS_SEMANA[dia]} {horario.inicio:%H:%M}')
        linhas.append({'horario': horario, 'celulas': celulas})
    return {'dias': [DIAS_SEMANA[n] for n in dias], 'linhas': linhas, 'sem_reserva': sem_reserva,
            'ambiente': ambiente}


def _periodo_ocupacao(form):
    """O período do filtro ou, sem ele, o mês atual"""
    hoje = timezone.localdate()
    dados = form.cleaned_data if form.is_valid() else {}
    inicio = dados.get('data_inicio') or hoje.replace(day=1)
    fim = dados.get('data_fim') or ((inicio.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1))
    if fim < inicio:
        fim = inicio
    return inicio, min(fim, inicio + timedelta(days=366)), dados.get('ambiente')


def _filtro_ativo(form):
    return form.is_valid() and any(form.cleaned_data.values())


@login_required
def relatorios(request):
    base, ver_todos = _escopo(request)
    form = FiltroPeriodoForm(request.GET or None)
    agendamentos = form.aplicar(base)

    rotulos_turno = dict(Horario.TURNO_CHOICES)
    por_turno = agendamentos.values('horario__turno').annotate(total=Count('id')).order_by('-total')
    por_ambiente = agendamentos.values('ambiente__nome').annotate(total=Count('id')).order_by('-total')
    por_segmento = agendamentos.values('turma__segmento__nome', 'turma__segmento__nome_completo', 'turma__segmento__cor',
                                       'turma__segmento__ordem') \
        .annotate(total=Count('id')).order_by('turma__segmento__ordem')
    por_turma = agendamentos.values('turma__nome', 'turma__ano').annotate(total=Count('id')).order_by('-total', 'turma__nome')

    datas = list(agendamentos.values_list('data', flat=True))
    por_dia = [0] * 7
    for data in datas:
        por_dia[data.weekday()] += 1
    dados_filtro = form.cleaned_data if form.is_valid() else {}
    por_horario = agendamentos.values('horario__inicio', 'horario__turno').annotate(total=Count('id')).order_by('horario__inicio')

    graficos = {
        'turno': {
            'rotulos': [rotulos_turno.get(item['horario__turno'], item['horario__turno']) for item in por_turno],
            'valores': [item['total'] for item in por_turno],
        },
        'ambiente': {
            'rotulos': [item['ambiente__nome'] for item in por_ambiente],
            'valores': [item['total'] for item in por_ambiente],
        },
        'dia_semana': {'rotulos': DIAS_SEMANA[:6], 'valores': por_dia[:6]},
        # Ao longo do tempo: no período do filtro ou, sem ele, da primeira à última reserva (por dia ou por mês)
        'tempo': linha_do_tempo(datas, dados_filtro.get('data_inicio'), dados_filtro.get('data_fim')),
        # Por horário de aula (07:00, 07:50...), com o turno para a cor
        'horario': {
            'rotulos': [f"{item['horario__inicio']:%H:%M}" for item in por_horario],
            'valores': [item['total'] for item in por_horario],
            'turnos': [item['horario__turno'] for item in por_horario],
        },
        'segmento': {
            # Por extenso nos relatórios ("Ensino Fundamental 1" em vez de "EF I")
            'rotulos': [item['turma__segmento__nome_completo'] or item['turma__segmento__nome'] for item in por_segmento],
            'valores': [item['total'] for item in por_segmento],
            'cores': [item['turma__segmento__cor'] for item in por_segmento],
        },
    }

    # Usei / Não usei: só das aulas que já começaram
    uso = agendamentos.filter(Q(data__lt=timezone.localdate()) | Q(
        data=timezone.localdate(), horario__inicio__lte=timezone.localtime().time())).aggregate(
        usadas=Count('pk', filter=Q(uso=Agendamento.USOU)),
        nao_usadas=Count('pk', filter=Q(uso=Agendamento.NAO_USOU)),
        sem_resposta=Count('pk', filter=Q(uso='')),
    )
    respondidas = uso['usadas'] + uso['nao_usadas']
    uso['taxa'] = round(100 * uso['usadas'] / respondidas) if respondidas else None
    # Em linguagem simples: "de cada 10 respondidas, 7 tiveram check-in"
    uso['taxa_em_10'] = round(10 * uso['usadas'] / respondidas) if respondidas else None
    graficos['uso'] = {'rotulos': ['Com check-in', 'Não utilizadas', 'Sem resposta'],
                       'valores': [uso['usadas'], uso['nao_usadas'], uso['sem_resposta']]}

    return render(request, 'agendamentos/relatorios.html', {
        'form': form,
        'troca_de_mes': _troca_de_mes(form),
        'uso': uso,
        # Só para quem vê as reservas de todos: quem reserva e não usa
        'nao_usadas_por_professor': _nao_usadas_por_professor(agendamentos) if ver_todos else None,
        'ver_todos': ver_todos,
        'total': agendamentos.count(),
        'total_futuros': agendamentos.futuros().count(),
        'total_passados': agendamentos.passados().count(),
        'total_ambientes': agendamentos.values('ambiente').distinct().count(),
        'por_turma': por_turma,
        'ano_atual': timezone.localdate().year,
        'graficos': graficos,
        'query_pdf': request.GET.urlencode(),
        # Ocupação é da escola toda: só para quem vê as reservas de todos
        'ocupacao': ocupacao(*_periodo_ocupacao(form)) if ver_todos else None,
        'mapa_uso': mapa_de_uso(*_periodo_ocupacao(form)) if ver_todos else None,
        # Chamados das salas (equipe, coordenação e administrador), no mesmo período da ocupação
        'chamados': _relatorio_chamados(request, form),
    })


def _relatorio_chamados(request, form):
    from ..permissoes import pode_ver_chamados
    from ..services.sla import relatorio
    if not pode_ver_chamados(request.user):
        return None
    inicio, fim, _ = _periodo_ocupacao(form)
    dados = relatorio(inicio, fim)
    dados['grupos'] = [('Por sala', dados['por_sala']), ('Por tipo', dados['por_tipo'])]
    # Tipo de incidente: só o administrador (é ele quem classifica)
    dados['ver_incidentes'] = request.user.is_superuser
    dados['tabelas_incidente'] = [('Por segmento', 'Segmento', dados['incidente_por_segmento']),
                                  ('Por atendente', 'Atendente', dados['incidente_por_atendente'])]
    return dados


def _nao_usadas_por_professor(agendamentos, limite=20):
    """Por professor, das aulas que já terminaram: usadas, não usadas e sem resposta (mais não usadas primeiro)"""
    linhas = (agendamentos.passados().values('professor')
              .annotate(total=Count('pk'),
                        usadas=Count('pk', filter=Q(uso=Agendamento.USOU)),
                        nao_usadas=Count('pk', filter=Q(uso=Agendamento.NAO_USOU)),
                        sem_resposta=Count('pk', filter=Q(uso='')))
              .order_by('-nao_usadas', '-sem_resposta', 'professor'))
    resultado = []
    for linha in linhas[:limite]:
        respondidas = linha['usadas'] + linha['nao_usadas']
        linha['taxa_nao_usadas'] = round(100 * linha['nao_usadas'] / respondidas) if respondidas else None
        resultado.append(linha)
    return resultado


@login_required
def exportar_pdf(request):
    """PDF dos agendamentos; sem filtro de período, exporta os futuros"""
    base, ver_todos = _escopo(request)
    form = FiltroPeriodoForm(request.GET or None)
    if _filtro_ativo(form):
        agendamentos = form.aplicar(base)
    else:
        agendamentos = base.futuros()

    conteudo = gerar_pdf_agendamentos(
        agendamentos.order_by('data', 'horario__inicio'),
        request.user,
        _descrever_filtro(form),
        incluir_professor=ver_todos,
    )
    nome = f'agendamentos-{timezone.localdate():%Y-%m-%d}.pdf'
    resposta = HttpResponse(conteudo, content_type='application/pdf')
    resposta['Content-Disposition'] = f'attachment; filename="{nome}"'
    return resposta


@login_required
def exportar_csv(request):
    """Planilha (CSV) com os mesmos filtros do PDF; abre no Google Sheets e no Excel"""
    import csv
    base, ver_todos = _escopo(request)
    form = FiltroPeriodoForm(request.GET or None)
    agendamentos = form.aplicar(base) if _filtro_ativo(form) else base.futuros()
    resposta = HttpResponse(content_type='text/csv; charset=utf-8')
    resposta['Content-Disposition'] = f'attachment; filename="reservas-{timezone.localdate():%Y-%m-%d}.csv"'
    resposta.write('\ufeff')  # o Excel reconhece os acentos
    escritor = csv.writer(resposta, delimiter=';')
    escritor.writerow(['Data', 'Dia', 'Início', 'Fim', 'Turno', 'Ambiente', 'Turma', 'Segmento', 'Aula', 'Professor', 'Observação'])
    for a in agendamentos.order_by('data', 'horario__inicio', 'ambiente__nome'):
        escritor.writerow([celula_csv_segura(valor) for valor in (
            a.data.strftime('%d/%m/%Y'), DIAS_SEMANA[a.data.weekday()], a.horario.inicio.strftime('%H:%M'),
            a.horario.fim.strftime('%H:%M'), a.get_turno_display(), a.ambiente.nome, a.turma.nome,
            a.get_segmento_extenso(), a.aula, a.professor, a.observacao,
        )])
    return resposta


@login_required
def resumo_do_mes(request):
    """Relatórios → Resumo do mês (coordenação e administrador): os números para a direção, com o mês anterior"""
    from django.core.exceptions import PermissionDenied

    from ..permissoes import pode_ver_todos
    from ..services import resumo_mes
    if not pode_ver_todos(request.user):
        raise PermissionDenied('O resumo do mês é da coordenação e do administrador.')
    mes = resumo_mes.mes_do_texto(request.GET.get('mes'))
    if mes and mes > timezone.localdate():
        mes = None
    return render(request, 'agendamentos/resumo_mes.html', {
        'resumo': resumo_mes.montar(mes),
        'meses': resumo_mes.meses_para_escolher(),
        'gerado_em': timezone.localtime(),
    })

