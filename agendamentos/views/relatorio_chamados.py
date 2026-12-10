"""Relatórios → Chamados: a página com gráficos, a planilha (CSV) e o PDF, com os mesmos filtros.
Para quem vê os chamados das salas (equipe, coordenação e administrador)."""
import csv
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from ..forms_chamados import FiltroRelatorioChamadosForm
from ..models import Chamado
from ..permissoes import pode_ver_chamados
from ..services import relatorio_chamados
from ..utils import celula_csv_segura

LISTA_NA_TELA = 100


def _filtrar(request):
    """O formulário, os números do relatório e o texto do filtro (para o PDF)"""
    if not pode_ver_chamados(request.user):
        raise PermissionDenied
    administrador = request.user.is_superuser
    form = FiltroRelatorioChamadosForm(request.GET or None, administrador=administrador)
    filtro = form.cleaned_data if form.is_valid() else {}
    inicio_padrao, fim_padrao = relatorio_chamados.periodo_padrao()
    inicio = filtro.get('data_inicio') or (inicio_padrao if not filtro.get('data_fim') else filtro['data_fim'].replace(day=1))
    fim = filtro.get('data_fim') or (fim_padrao if not filtro.get('data_inicio') else
                                     relatorio_chamados.periodo_padrao(inicio)[1])
    fim = max(min(fim, inicio + timedelta(days=366)), inicio)  # até um ano por vez
    dados = relatorio_chamados.montar(
        inicio, fim, segmento=filtro.get('segmento'), sala=filtro.get('sala'), tipo=filtro.get('tipo', ''),
        incidente=filtro.get('incidente', ''), administrador=administrador)
    partes = [f'{inicio:%d/%m/%Y} a {fim:%d/%m/%Y}']
    if filtro.get('segmento'):
        partes.append(filtro['segmento'].nome_completo or filtro['segmento'].nome)
    if filtro.get('sala'):
        partes.append(filtro['sala'].nome_com_segmento)
    if filtro.get('tipo'):
        partes.append(dict(Chamado.TIPOS).get(filtro['tipo'], ''))
    if filtro.get('incidente'):
        partes.append('Incidente: ' + dict(Chamado.INCIDENTES).get(filtro['incidente'], ''))
    dados['descricao_filtro'] = ' · '.join(partes)
    return form, dados


@login_required
def relatorio_chamados_pagina(request):
    form, dados = _filtrar(request)
    dados['tabelas_incidente'] = [('Por segmento', 'Segmento', dados['incidente_por_segmento']),
                                  ('Por atendente', 'Atendente', dados['incidente_por_atendente'])]
    return render(request, 'agendamentos/chamados/relatorio_pagina.html', {
        'form': form,
        'chamados': dados,
        'lista': dados['chamados'][::-1][:LISTA_NA_TELA],  # os mais recentes primeiro
        'lista_cortada': len(dados['chamados']) > LISTA_NA_TELA,
        'query': request.GET.urlencode(),
    })


def _data_hora(momento):
    return f'{timezone.localtime(momento):%d/%m/%Y %H:%M}' if momento else ''


@login_required
def relatorio_chamados_planilha(request):
    """Planilha (CSV) com um chamado por linha; abre no Google Sheets e no Excel"""
    _, dados = _filtrar(request)
    administrador = dados['administrador']
    resposta = HttpResponse(content_type='text/csv; charset=utf-8')
    resposta['Content-Disposition'] = (f'attachment; filename="chamados-{dados["inicio"]:%Y-%m-%d}'
                                       f'-a-{dados["fim"]:%Y-%m-%d}.csv"')
    resposta.write('\ufeff')  # o Excel reconhece os acentos
    escritor = csv.writer(resposta, delimiter=';')
    cabecalho = ['Nº', 'Aberto em', 'Sala', 'Segmento', 'Turma', 'Equipamento', 'Impede a aula', 'Professor', 'Situação',
                 'Responsável', 'Assumido em', 'Concluído em', 'Tempo até concluir', 'O que aconteceu', 'O que foi feito']
    if administrador:
        cabecalho.append('Tipo de incidente')
    escritor.writerow(cabecalho)
    for c in dados['chamados']:
        segmento = c.sala.segmento
        linha = [
            c.pk, _data_hora(c.aberto_em), c.sala.nome_com_segmento, (segmento.nome_completo or segmento.nome) if segmento else '',
            c.nome_turma, c.get_tipo_display(), 'Sim' if c.impede_aula else 'Não', c.professor, c.get_situacao_display(),
            c.nome_responsavel, _data_hora(c.assumido_em), _data_hora(c.concluido_em),
            c.tempo_ate_concluir, c.descricao, c.solucao,
        ]
        if administrador:
            linha.append(c.get_incidente_display())
        escritor.writerow([celula_csv_segura(valor) for valor in linha])
    return resposta


@login_required
def relatorio_chamados_pdf(request):
    from ..services.pdf import gerar_pdf_chamados
    _, dados = _filtrar(request)
    resposta = HttpResponse(gerar_pdf_chamados(dados, request.user), content_type='application/pdf')
    resposta['Content-Disposition'] = (f'attachment; filename="chamados-{dados["inicio"]:%Y-%m-%d}'
                                       f'-a-{dados["fim"]:%Y-%m-%d}.pdf"')
    return resposta
