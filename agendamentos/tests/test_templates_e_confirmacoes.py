"""Cuidados gerais: comentários de template numa linha só e nenhuma confirmação do navegador"""
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

PASTA = Path(settings.BASE_DIR) / 'agendamentos'


class TemplatesEConfirmacoesTests(SimpleTestCase):
    def test_comentario_de_template_em_uma_linha_so(self):
        # {# ... #} do Django vale só numa linha: em duas, o texto aparece na página
        problemas = []
        for arquivo in (PASTA / 'templates').rglob('*.html'):
            for numero, linha in enumerate(arquivo.read_text(encoding='utf-8').splitlines(), 1):
                if re.search(r'\{#(?!.*#\})', linha):
                    problemas.append(f'{arquivo.name}:{numero}')
        self.assertEqual(problemas, [], 'Use {% comment %} para comentários de várias linhas')

    def test_sem_confirmacao_do_navegador(self):
        # window.confirm pode vir bloqueado (responde "não" sozinho): use as janelas do sistema
        usos = [f.name for f in (PASTA / 'static' / 'agendamentos' / 'js').glob('*.js')
                if 'window.confirm(' in f.read_text(encoding='utf-8')]
        self.assertEqual(usos, [])
