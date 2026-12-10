"""Filtros de nome para as telas: {% load nomes %} e {{ reserva.professor|nome_curto }}"""
from django import template

from ..usuarios import nome_curto as _nome_curto

register = template.Library()


@register.filter
def nome_curto(nome):
    """Só o primeiro nome e o último sobrenome (Agenda e nova reserva)"""
    return _nome_curto(nome)
