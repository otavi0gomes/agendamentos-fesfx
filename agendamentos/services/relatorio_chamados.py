"""Relatórios → Chamados: os números, as séries dos gráficos e a lista dos chamados de um período, com filtros
(segmento, sala e equipamento; o tipo de incidente só para o administrador). A mesma base serve a página,
a planilha (CSV) e o PDF."""
from collections import Counter
from datetime import timedelta

from django.utils import timezone
from django.utils.text import slugify

from ..models import Chamado, ordem_natural, turmas_das_salas
from ..usuarios import nome_exibicao
from . import sla
from .graficos import linha_do_tempo
SALAS_NO_GRAFICO = 10  # em cada segmento


def periodo_padrao(hoje=None):
    """O mês atual, do dia 1 ao último dia"""
    hoje = hoje or timezone.localdate()
    inicio = hoje.replace(day=1)
    fim = (inicio.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    return inicio, fim


def montar(inicio, fim, segmento=None, sala=None, tipo='', incidente='', administrador=False):
    """Tudo o que a página, a planilha e o PDF mostram"""
    def filtrar(consulta):
        if segmento:
            consulta = consulta.filter(sala__segmento=segmento)
        if sala:
            consulta = consulta.filter(sala=sala)
        if tipo:
            consulta = consulta.filter(tipo=tipo)
        if incidente and administrador:
            consulta = consulta.filter(incidente=incidente)
        return consulta

    dados = sla.relatorio(inicio, fim, filtrar)
    chamados = sorted(dados['chamados'], key=lambda c: c.aberto_em)
    dados['chamados'] = chamados
    dados['administrador'] = administrador
    dados['graficos'] = _graficos(chamados, inicio, fim, administrador)
    dados['problemas_comuns'] = problemas_comuns(chamados)
    # Turma: a gravada no chamado ou, sem ela, as turmas da sala no ano do chamado ("71 / 72")
    turmas = turmas_das_salas((c.sala_id, timezone.localtime(c.aberto_em).year) for c in chamados if not c.turma_id)
    for c in chamados:  # prontos para a lista da página, a planilha e o PDF
        c.nome_turma = c.turma.nome if c.turma_id else turmas.get((c.sala_id, timezone.localtime(c.aberto_em).year), '')
        c.tempo_ate_concluir = _duracao_ate_concluir(c)
        c.nome_responsavel = nome_exibicao(c.responsavel) if c.responsavel else ''
    return dados


def _contar(chamados, chave, ordenar_por_nome=False):
    contagem = Counter(chave(c) for c in chamados)
    if ordenar_por_nome:
        itens = sorted(contagem.items(), key=lambda item: ordem_natural(item[0]))
    else:
        itens = sorted(contagem.items(), key=lambda item: (-item[1], ordem_natural(item[0])))
    return {'rotulos': [nome for nome, _ in itens], 'valores': [n for _, n in itens]}


def _graficos(chamados, inicio, fim, administrador):
    # Linha do tempo: por dia até 45 dias; mais que isso, por mês
    tempo = linha_do_tempo((timezone.localtime(c.aberto_em).date() for c in chamados), inicio, fim)
    graficos = {
        'tempo': tempo,
        'equipamento': _contar(chamados, lambda c: c.get_tipo_display()),
        'salas_por_segmento': _salas_por_segmento(chamados),
        'segmento': _por_segmento(chamados),
        'situacao': _contar(chamados, lambda c: c.get_situacao_display()),
        'atendente': _contar([c for c in chamados if c.responsavel_id], lambda c: nome_exibicao(c.responsavel)),
    }
    if administrador:
        rotulos = dict(Chamado.INCIDENTES)
        graficos['incidente'] = _contar(chamados, lambda c: rotulos.get(c.incidente, 'Sem classificar'))
    return graficos


def problemas_comuns(chamados, limite=10):
    """O mesmo problema no mesmo equipamento, 2 vezes ou mais (as sugestões do Registrar atendimento padronizam
    os textos). Ignora maiúsculas, espaços e o ponto final."""
    contagem, exemplo = Counter(), {}
    for c in chamados:
        texto = ' '.join((c.descricao or '').split()).rstrip('.').strip()
        if not texto:
            continue
        chave = (c.get_tipo_display(), texto.lower())
        contagem[chave] += 1
        exemplo.setdefault(chave, texto[:1].upper() + texto[1:])
    itens = [(chave, n) for chave, n in contagem.items() if n >= 2]
    itens.sort(key=lambda item: (-item[1], item[0]))
    return [{'equipamento': chave[0], 'problema': exemplo[chave], 'total': n} for chave, n in itens[:limite]]


def _salas_por_segmento(chamados):
    """Um gráfico de salas para cada segmento (10/12/2026): cada prédio tem a sua numeração, então a "Sala 5" do
    EF I e a do EF II são salas diferentes e não se misturam. Na ordem dos segmentos, sem segmento no fim; em cada
    um, as salas com mais chamados (até SALAS_NO_GRAFICO), só com o nome."""
    grupos = {}
    for c in chamados:
        grupos.setdefault(c.sala.segmento_id, []).append(c)
    segmentos = {pk: lista[0].sala.segmento for pk, lista in grupos.items()}
    chaves = sorted(grupos, key=lambda pk: (segmentos[pk] is None, segmentos[pk].ordem if segmentos[pk] else 0,
                                            segmentos[pk].nome if segmentos[pk] else ''))
    resultado = []
    for n, pk in enumerate(chaves):
        segmento = segmentos[pk]
        salas = _contar(grupos[pk], lambda c: c.sala.nome)
        resultado.append({
            'id': f'grafico-sala-{n + 1}',
            'segmento': segmento.nome if segmento else 'Sem segmento',
            'arquivo': slugify(segmento.nome) if segmento else 'sem-segmento',  # nome do PNG do Download
            'cor': segmento.cor if segmento else 'cinza',
            'total': len(grupos[pk]),
            'salas': len(salas['rotulos']),
            'rotulos': salas['rotulos'][:SALAS_NO_GRAFICO],
            'valores': salas['valores'][:SALAS_NO_GRAFICO],
        })
    return resultado


def _por_segmento(chamados):
    """Por extenso e com a cor da etiqueta de cada segmento, na ordem dos segmentos (como em Relatórios)"""
    contagem, segmentos = Counter(), {}
    for c in chamados:
        segmento = c.sala.segmento
        contagem[segmento.pk if segmento else None] += 1
        segmentos[segmento.pk if segmento else None] = segmento
    chaves = sorted(contagem, key=lambda pk: (segmentos[pk] is None, segmentos[pk].ordem if segmentos[pk] else 0,
                                              segmentos[pk].nome if segmentos[pk] else ''))
    return {
        'rotulos': [(segmentos[pk].nome_completo or segmentos[pk].nome) if segmentos[pk] else 'Sem segmento'
                    for pk in chaves],
        'valores': [contagem[pk] for pk in chaves],
        'cores': [segmentos[pk].cor if segmentos[pk] else 'cinza' for pk in chaves],
    }


def _duracao_ate_concluir(chamado):
    """Do aberto ao concluído, em texto curto ("45 min", "2 h 10", "3 dias"); vazio se ainda está em aberto"""
    if not chamado.concluido_em:
        return ''
    minutos = max(round((chamado.concluido_em - chamado.aberto_em).total_seconds() / 60), 0)
    if minutos < 60:
        return f'{minutos} min'
    if minutos < 24 * 60:
        horas, resto = divmod(minutos, 60)
        return f'{horas} h {resto:02d}' if resto else f'{horas} h'
    dias = round(minutos / (24 * 60))
    return f'{dias} dia{"s" if dias != 1 else ""}'
