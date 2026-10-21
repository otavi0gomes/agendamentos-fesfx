"""Os testes rodam sempre no mesmo dia e hora, para o resultado não depender de quando rodam.

Sem isso, um teste podia falhar só por cair num domingo (escola fechada) ou depois das
aulas da manhã. O relógio começa numa quarta-feira às 06:30, antes da primeira aula, e
anda normalmente a partir daí.

Para rodar com o relógio de verdade: TESTES_RELOGIO_REAL=1.
"""
import os
from datetime import datetime
from unittest import mock

from django.test.runner import DiscoverRunner

INICIO = (2026, 10, 21, 6, 30)  # quarta-feira


class ExecutorComDataFixa(DiscoverRunner):
    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        self._relogio = None
        if os.environ.get('TESTES_RELOGIO_REAL') == '1':
            return
        from django.utils import timezone
        real = timezone.now
        inicio = timezone.make_aware(datetime(*INICIO))
        partida = real()
        self._relogio = mock.patch.object(timezone, 'now', lambda: inicio + (real() - partida))
        self._relogio.start()

    def teardown_test_environment(self, **kwargs):
        if self._relogio:
            self._relogio.stop()
        super().teardown_test_environment(**kwargs)
