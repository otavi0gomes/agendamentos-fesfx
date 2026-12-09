"""Relatórios → Resumo do mês: os números que a direção quer ver, num lugar só, comparados com o mês anterior.

Reservas (quantas, quantos professores, ocupação dos ambientes), uso das aulas (check-in) e chamados das salas
(quantos, resolvidos no prazo, tempo médio). Cada número traz a diferença para o mês anterior.
"""
from datetime import date, timedelta

from django.utils import timezone

from ..models import Agendamento
from . import sla

NOMES_MESES = ('janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro',
               'novembro', 'dezembro')


def limites(mes):
    """Primeiro e último dia do mês de `mes` (uma data qualquer dentro dele)"""
    inicio = mes.replace(day=1)
    fim = (inicio + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    return inicio, fim


def mes_anterior(mes):
    return (mes.replace(day=1) - timedelta(days=1)).replace(day=1)


def _numeros(inicio, fim):
    from ..views.relatorios import ocupacao
    agora = timezone.localtime()
    reservas = Agendamento.objects.filter(data__gte=inicio, data__lte=fim)
    ja_comecaram = reservas.filter(data__lt=agora.date()) | reservas.filter(data=agora.date(),
                                                                             horario__inicio__lte=agora.time())
    usadas = ja_comecaram.filter(uso=Agendamento.USOU).count()
    nao_usadas = ja_comecaram.filter(uso=Agendamento.NAO_USOU).count()
    respondidas = usadas + nao_usadas
    tabela = ocupacao(inicio, fim)
    ambientes = sorted(({'nome': linha['ambiente'].nome, 'porcentagem': linha['porcentagem']} for linha in tabela['linhas']),
                       key=lambda item: -item['porcentagem'])
    chamados = sla.relatorio(inicio, fim)
    return {
        'reservas': reservas.count(),
        'professores': reservas.exclude(usuario=None).values('usuario').distinct().count(),
        'turmas': reservas.values('turma').distinct().count(),
        'ambientes': ambientes,
        'ocupacao_media': round(sum(a['porcentagem'] for a in ambientes) / len(ambientes)) if ambientes else None,
        'usadas': usadas, 'nao_usadas': nao_usadas, 'sem_resposta': ja_comecaram.filter(uso='').count(),
        'taxa_uso': round(100 * usadas / respondidas) if respondidas else None,
        'chamados': chamados['total'],
        'chamados_resolvidos': chamados['resolvidos'],
        'chamados_em_aberto': chamados['em_aberto'],
        'pct_resolver': chamados['pct_resolver'],
        'pct_assumir': chamados['pct_assumir'],
        'media_resolver': chamados['media_resolver'],
        'media_assumir': chamados['media_assumir'],
        'equipamento_mais': chamados['por_tipo'][0] if chamados['por_tipo'] else None,
    }


def _diferenca(atual, anterior):
    """Diferença para o mês anterior, pronta para mostrar: {'valor': '+12', 'numero': 12, 'sentido': 'sobe'|'desce'|'igual'}"""
    if atual is None or anterior is None:
        return None
    delta = atual - anterior
    return {'valor': f'{delta:+d}', 'numero': abs(delta), 'sentido': 'sobe' if delta > 0 else 'desce' if delta < 0 else 'igual'}


def montar(mes=None):
    """Os números do mês (padrão: o atual) e a comparação com o anterior"""
    mes = (mes or timezone.localdate()).replace(day=1)
    inicio, fim = limites(mes)
    anterior_inicio, anterior_fim = limites(mes_anterior(mes))
    atual = _numeros(inicio, fim)
    anterior = _numeros(anterior_inicio, anterior_fim)
    comparar = ('reservas', 'professores', 'taxa_uso', 'chamados', 'pct_resolver', 'ocupacao_media')
    return {
        'mes': mes, 'inicio': inicio, 'fim': fim,
        'nome_mes': f'{NOMES_MESES[mes.month - 1]} de {mes.year}',
        'nome_mes_anterior': NOMES_MESES[anterior_inicio.month - 1],
        'atual': atual, 'anterior': anterior,
        'diferencas': {chave: _diferenca(atual[chave], anterior[chave]) for chave in comparar},
        'em_andamento': inicio <= timezone.localdate() <= fim,
    }


def meses_para_escolher(quantos=12):
    """Os últimos meses para o seletor ("dezembro de 2026", "novembro de 2026"...)"""
    mes = timezone.localdate().replace(day=1)
    meses = []
    for _ in range(quantos):
        meses.append((f'{mes:%Y-%m}', f'{NOMES_MESES[mes.month - 1]} de {mes.year}'))
        mes = mes_anterior(mes)
    return meses


def mes_do_texto(texto):
    """'2026-11' vira date(2026, 11, 1); inválido vira None"""
    try:
        ano, numero = (int(parte) for parte in (texto or '').split('-'))
        return date(ano, numero, 1)
    except (TypeError, ValueError):
        return None

