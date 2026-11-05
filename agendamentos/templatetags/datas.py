"""Filtros de data em português.

O Django abrevia sábado como "Sab" (sem acento) no formato "D"; aqui os nomes ficam certos.
Uso: {% load datas %} ... {{ reserva.data|dia_curto }}  →  "Sáb"
"""
from django import template

register = template.Library()

DIAS_CURTOS = ('Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom')


@register.filter
def dia_curto(data):
    """Dia da semana abreviado ("Seg" ... "Sáb", "Dom"); vazio se não for data"""
    try:
        return DIAS_CURTOS[data.weekday()]
    except AttributeError:
        return ''
