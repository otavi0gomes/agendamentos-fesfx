from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from ..forms import FiltroPeriodoForm
from ..models import Horario
from ..services.pdf import gerar_pdf_agendamentos
from .agenda import _escopo

DIAS_SEMANA = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']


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
    return ', '.join(partes) or 'Agendamentos futuros'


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
    por_segmento = agendamentos.values('turma__segmento__nome', 'turma__segmento__cor', 'turma__segmento__ordem') \
        .annotate(total=Count('id')).order_by('turma__segmento__ordem')
    por_turma = agendamentos.values('turma__nome', 'turma__ano').annotate(total=Count('id')).order_by('-total', 'turma__nome')

    por_dia = [0] * 7
    for data in agendamentos.values_list('data', flat=True):
        por_dia[data.weekday()] += 1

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
        'segmento': {
            'rotulos': [item['turma__segmento__nome'] for item in por_segmento],
            'valores': [item['total'] for item in por_segmento],
            'cores': [item['turma__segmento__cor'] for item in por_segmento],
        },
    }

    return render(request, 'agendamentos/relatorios.html', {
        'form': form,
        'ver_todos': ver_todos,
        'total': agendamentos.count(),
        'total_futuros': agendamentos.futuros().count(),
        'total_passados': agendamentos.passados().count(),
        'total_ambientes': agendamentos.values('ambiente').distinct().count(),
        'por_turma': por_turma,
        'ano_atual': timezone.localdate().year,
        'graficos': graficos,
        'query_pdf': request.GET.urlencode(),
    })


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
