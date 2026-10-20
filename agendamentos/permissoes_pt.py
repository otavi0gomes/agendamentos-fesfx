"""Nomes das permissões em português.

O Django grava o nome de cada permissão em inglês ("Can add agendamento") na hora
em que cria a tabela, e esse texto aparece nas telas de grupos. Depois de cada
migrate, os nomes padrão (adicionar, alterar, excluir, ver) são reescritos em
português com o nome do modelo: "Pode adicionar horário".
"""

from django.contrib.auth.models import Permission
from django.utils import translation

VERBOS = {'add': 'adicionar', 'change': 'alterar', 'delete': 'excluir', 'view': 'ver'}


def nome_em_portugues(permissao):
    """Nome traduzido, ou None se não for uma das quatro permissões padrão"""
    acao, _, modelo = permissao.codename.partition('_')
    classe = permissao.content_type.model_class()
    if acao not in VERBOS or classe is None or modelo != classe._meta.model_name:
        return None
    with translation.override('pt-br'):
        return f'Pode {VERBOS[acao]} {classe._meta.verbose_name}'[:255]


def traduzir_permissoes(**kwargs):
    for permissao in Permission.objects.select_related('content_type'):
        nome = nome_em_portugues(permissao)
        if nome and nome != permissao.name:
            permissao.name = nome
            permissao.save(update_fields=['name'])
