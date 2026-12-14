"""Filtros de tempo para as telas: {% load tempo %} e {{ chamado.aberto_em|ha_quanto }} -> "há 25 min" """
from django import template
from django.utils import timezone

register = template.Library()


@register.filter
def ha_quanto(momento):
    """Quanto tempo faz, curto: "agora", "há 25 min", "há 2 h", "há 3 dias" (Painel de controle, 11/12/2026)"""
    if not momento:
        return ''
    minutos = int((timezone.now() - momento).total_seconds() // 60)
    if minutos < 1:
        return 'agora'
    if minutos < 60:
        return f'há {minutos} min'
    horas = minutos // 60
    if horas < 24:
        return f'há {horas} h'
    dias = horas // 24
    return f'há {dias} dia{"s" if dias > 1 else ""}'
