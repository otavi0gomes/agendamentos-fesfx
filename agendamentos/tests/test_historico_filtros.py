"""Filtros da página Histórico"""
from datetime import timedelta

from django.urls import reverse

from .base import BaseTestCase


class HistoricoFiltrosTests(BaseTestCase):
    def setUp(self):
        self.antiga = self.criar_agendamento(data=self.hoje - timedelta(days=40), aula='Robótica', horario=self.manha_1)
        self.recente = self.criar_agendamento(data=self.hoje - timedelta(days=3), aula='Planilhas', ambiente=self.sala, horario=self.manha_1)
        self.do_outro = self.criar_agendamento(data=self.hoje - timedelta(days=2), aula='Teatro', usuario=self.outro_professor,
                                               professor='Bruno', ambiente=self.anfiteatro, horario=self.manha_1)
        self.futura = self.criar_agendamento(data=self.daqui_5, aula='Futura')

    def lista(self, usuario, **parametros):
        self.client.force_login(usuario)
        return list(self.client.get(reverse('historico'), parametros).context['agendamentos'])

    def test_sem_filtro_so_o_que_ja_aconteceu(self):
        self.assertEqual(self.lista(self.professor), [self.recente, self.antiga])

    def test_busca_periodo_e_ambiente(self):
        self.assertEqual(self.lista(self.professor, busca='robó'), [self.antiga])
        self.assertEqual(self.lista(self.professor, de=(self.hoje - timedelta(days=7)).isoformat()), [self.recente])
        self.assertEqual(self.lista(self.professor, ambiente_filtro=self.sala.codigo), [self.recente])

    def test_professor_so_para_quem_ve_todos(self):
        self.assertEqual(self.lista(self.coordenador, todos='1', professor=self.outro_professor.pk), [self.do_outro])
        self.client.force_login(self.professor)
        self.assertNotContains(self.client.get(reverse('historico')), 'id="professor"')

    def test_atalho_ultimos_7_dias(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('historico'))
        atalho = next(a for a in resposta.context['atalhos'] if a['rotulo'] == 'Últimos 7 dias')
        self.assertIn('de=', atalho['url'])
        resposta = self.client.get(reverse('historico') + atalho['url'])
        self.assertEqual(list(resposta.context['agendamentos']), [self.recente])
        self.assertContains(resposta, '1 reserva')
