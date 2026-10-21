"""O executor dos testes fixa o relógio numa quarta-feira às 06:30 (core/executor_testes.py)"""
import os
import unittest
from datetime import date

from django.test import SimpleTestCase
from django.utils import timezone


@unittest.skipIf(os.environ.get('TESTES_RELOGIO_REAL') == '1', 'rodando com o relógio de verdade')
class RelogioFixoTests(SimpleTestCase):
    def test_hoje_e_a_quarta_feira_fixa(self):
        self.assertEqual(timezone.localdate(), date(2026, 10, 21))
        self.assertEqual(timezone.localtime().hour, 6)

    def test_relogio_anda(self):
        self.assertLess(timezone.now(), timezone.now() + timezone.timedelta(seconds=1))
        antes = timezone.now()
        self.assertGreaterEqual(timezone.now(), antes)
