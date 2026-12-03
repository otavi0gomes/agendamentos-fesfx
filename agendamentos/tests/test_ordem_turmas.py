"""Turmas em ordem natural (1º A, 2º A, ..., 10, 11) em todas as listas"""
from django.urls import reverse

from ..ordem_turmas import chave_natural
from .base import BaseTestCase


class OrdemNaturalTest(BaseTestCase):
    def test_numeros_contam_como_numeros(self):
        nomes = ['10', '1º A', '2B', '11', '9º A', 'Integral', '2º A', 'Turma 100', 'Turma 20']
        self.assertEqual(sorted(nomes, key=chave_natural),
                         ['1º A', '2B', '2º A', '9º A', '10', '11', 'Integral', 'Turma 20', 'Turma 100'])

    def _ordem(self, html, nomes):
        posicoes = [html.index(f'>{nome}<') for nome in nomes]
        return posicoes == sorted(posicoes)

    def test_filtro_dos_relatorios_e_nova_reserva(self):
        for nome in ('Grupo 10', 'Grupo 1', 'Grupo 9', 'Grupo 11'):
            self.turma(nome, self.ef2)
        esperada = ['Grupo 1', 'Grupo 9', 'Grupo 10', 'Grupo 11']
        self.entrar(self.professor)
        html = self.client.get(reverse('relatorios')).content.decode()
        self.assertTrue(self._ordem(html, esperada), 'filtro de Relatórios')
        # Nova reserva: os dados da busca de turmas saem na mesma ordem
        html = self.client.get(reverse('home')).content.decode()
        dados = html.split('id="turmas-dados"')[1].split('</script>')[0]
        posicoes = [dados.index(f'"rotulo": "{nome}"') for nome in esperada]
        self.assertEqual(posicoes, sorted(posicoes))
