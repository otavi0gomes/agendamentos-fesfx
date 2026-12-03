import re

from django.urls import reverse

from .base import BaseTestCase


class PoliticaDeConteudoTest(BaseTestCase):
    def test_cabecalho_csp_e_nonce_do_script_do_tema(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'))
        politica = resposta.headers['Content-Security-Policy']
        for trecho in ("default-src 'self'", "object-src 'none'", "frame-ancestors 'none'",
                       "form-action 'self'", "base-uri 'self'"):
            self.assertIn(trecho, politica)
        self.assertNotIn('unsafe-inline', politica)
        nonce = re.search(r"'nonce-([^']+)'", politica).group(1)
        self.assertContains(resposta, f'<script nonce="{nonce}">')

    def test_paginas_sem_script_nem_estilo_inline(self):
        self.criar_agendamento()
        self.entrar(self.admin)
        for nome in ('home', 'disponibilidade', 'historico', 'relatorios', 'perfil', 'lista_usuarios'):
            html = self.client.get(reverse(nome), {'novo': '1'} if nome == 'home' else {}).content.decode()
            self.assertNotRegex(html, r'\son[a-z]+="', nome)  # onclick=, onchange=...
            self.assertNotIn(' style="', html, nome)
            # Todo <script> sem src é dado (json_script) ou leva o nonce
            for tag in re.findall(r'<script(?![^>]*\bsrc=)[^>]*>', html):
                self.assertTrue('application/json' in tag or 'nonce=' in tag, f'{nome}: {tag}')

    def test_chart_js_com_integridade(self):
        self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.get(reverse('relatorios'))
        self.assertContains(resposta, 'integrity="sha512-')
        self.assertContains(resposta, 'data-largura="100"')

    def test_paginas_de_erro_tambem_tem_csp(self):
        resposta = self.client.get('/nao-existe/')
        self.assertEqual(resposta.status_code, 404)
        self.assertIn('Content-Security-Policy', resposta.headers)

    def test_erro_500_tem_o_nonce_no_script_do_tema(self):
        from unittest import mock
        self.client.raise_request_exception = False
        with mock.patch('agendamentos.views.novidades.render', side_effect=RuntimeError('falha')):
            self.entrar(self.professor)
            resposta = self.client.get(reverse('novidades'))
        self.assertEqual(resposta.status_code, 500)
        nonce = re.search(r"'nonce-([^']+)'", resposta.headers['Content-Security-Policy']).group(1)
        self.assertContains(resposta, f'<script nonce="{nonce}">', status_code=500)
        self.assertContains(resposta, 'Algo deu errado', status_code=500)


class EstilosTest(BaseTestCase):
    """Os estilos estão em arquivos numerados (css/01-base.css, 02-...): a página carrega todos, na ordem"""

    def test_pagina_carrega_todos_os_arquivos_na_ordem(self):
        from pathlib import Path

        from django.conf import settings
        pasta = Path(settings.BASE_DIR) / 'agendamentos' / 'static' / 'agendamentos' / 'css'
        arquivos = sorted(arquivo.name for arquivo in pasta.glob('*.css'))
        self.assertGreater(len(arquivos), 1)
        html = self.client.get(reverse('login')).content.decode()
        carregados = re.findall(r'agendamentos/css/([\w-]+\.css)', html)
        self.assertEqual(carregados, arquivos)


class FonteLocalTest(BaseTestCase):
    """A fonte Poppins fica no próprio sistema (fontes/), sem buscar nada no Google Fonts"""

    def test_fonte_vem_do_proprio_sistema(self):
        from pathlib import Path

        from django.conf import settings

        from .base import css_completo
        resposta = self.client.get(reverse('login'))
        html = resposta.content.decode()
        self.assertNotIn('googleapis', html)
        self.assertNotIn('gstatic', html)
        self.assertRegex(html, r'<link rel="preload" href="[^"]*agendamentos/fontes/poppins-400\.woff2" as="font" type="font/woff2" crossorigin>')
        # Estilos e fontes só daqui
        politica = resposta.headers['Content-Security-Policy']
        self.assertIn("style-src 'self';", politica)
        self.assertIn("font-src 'self';", politica)
        # Os três pesos usados (400, 500 e 600), com os arquivos e a licença na pasta
        pasta = Path(settings.BASE_DIR) / 'agendamentos' / 'static' / 'agendamentos' / 'fontes'
        css = css_completo()
        for peso in (400, 500, 600):
            self.assertIn(f"font-weight: {peso}; font-display: swap;\n   src: url('../fontes/poppins-{peso}.woff2')", css)
            self.assertEqual((pasta / f'poppins-{peso}.woff2').read_bytes()[:4], b'wOF2')
        self.assertIn('SIL Open Font License', (pasta / 'OFL.txt').read_text(encoding='utf-8'))
