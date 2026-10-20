"""Dias em que a escola está fechada (DIAS_FECHADOS; padrão: domingo)"""

from datetime import timedelta

from django.conf import settings

NOMES_DIAS = ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo']
NOMES_DIAS_PLURAL = ['segundas-feiras', 'terças-feiras', 'quartas-feiras', 'quintas-feiras', 'sextas-feiras', 'sábados', 'domingos']


def esta_fechado(data):
    return data.weekday() in settings.DIAS_FECHADOS


def proximo_dia_aberto(data):
    """A própria data, ou o primeiro dia seguinte em que a escola abre"""
    for _ in range(7):
        if not esta_fechado(data):
            return data
        data += timedelta(days=1)
    return data


def dias_fechados_js():
    """Os mesmos dias na numeração do JavaScript (0 = domingo)"""
    return sorted((dia + 1) % 7 for dia in settings.DIAS_FECHADOS)
