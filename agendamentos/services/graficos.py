"""Peças comuns dos gráficos dos relatórios (reservas e chamados)"""
from collections import Counter
from datetime import timedelta

MESES = ('jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez')
DIAS_NO_MAXIMO_POR_DIA = 45
MESES_NO_MAXIMO = 24


def linha_do_tempo(datas, inicio=None, fim=None):
    """Quantos por dia (período de até 45 dias) ou por mês (mais que isso; os últimos 24 meses).
    Sem início ou fim, usa a primeira e a última data. Devolve {'rotulos', 'valores', 'por'}."""
    datas = list(datas)
    if not datas and not (inicio and fim):
        return {'rotulos': [], 'valores': [], 'por': 'dia'}
    inicio = inicio or min(datas)
    fim = fim or max(datas)
    if fim < inicio:
        inicio, fim = fim, inicio
    if (fim - inicio).days <= DIAS_NO_MAXIMO_POR_DIA:
        dias = [inicio + timedelta(days=n) for n in range((fim - inicio).days + 1)]
        por_dia = Counter(datas)
        return {'rotulos': [f'{d:%d/%m}' for d in dias], 'valores': [por_dia[d] for d in dias], 'por': 'dia'}
    meses, mes = [], inicio.replace(day=1)
    while mes <= fim:
        meses.append(mes)
        mes = (mes.replace(day=28) + timedelta(days=4)).replace(day=1)
    meses = meses[-MESES_NO_MAXIMO:]
    por_mes = Counter(d.replace(day=1) for d in datas)
    return {'rotulos': [f'{MESES[m.month - 1]}/{m:%y}' for m in meses], 'valores': [por_mes[m] for m in meses], 'por': 'mês'}
