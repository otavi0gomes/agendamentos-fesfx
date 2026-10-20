import shutil
import subprocess
from pathlib import Path
from unittest import skipUnless

from django.conf import settings
from django.test import SimpleTestCase

NODE = shutil.which('node')
TESTES_JS = sorted((Path(settings.BASE_DIR) / 'tests_js').glob('*.test.js'))


@skipUnless(NODE and TESTES_JS, 'Node.js não instalado: os testes de JavaScript ficam de fora')
class TestesJavaScriptTest(SimpleTestCase):
    """Roda os testes de tests_js/ (regras de data e horário das telas) com o node --test"""

    def test_regras_das_telas(self):
        resultado = subprocess.run(
            [NODE, '--test', *map(str, TESTES_JS)], capture_output=True, text=True, encoding='utf-8', timeout=60,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
