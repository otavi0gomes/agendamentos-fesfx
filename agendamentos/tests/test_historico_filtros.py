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
        self.assertContains(resposta, '1 de 2 reservas')  # do total do histórico


class HistoricoFiltroRefinadoTests(BaseTestCase):
    """docs/REGRAS.md, "Página Histórico (filtro)" """

    def setUp(self):
        self.antiga = self.criar_agendamento(data=self.hoje - timedelta(days=40), aula='Robótica', horario=self.manha_1)
        self.recente = self.criar_agendamento(data=self.hoje - timedelta(days=3), aula='Planilhas', ambiente=self.sala,
                                              horario=self.manha_1, uso='NAO_USOU')
        self.client.force_login(self.professor)

    def get(self, **parametros):
        return self.client.get(reverse('historico'), parametros)

    def test_mais_filtros_recolhido_e_abre_com_filtro_ligado(self):
        self.assertContains(self.get(), '<details class="filtros-recolhiveis mais-filtros">')
        resposta = self.get(ambiente_filtro=self.sala.codigo, turno_filtro='MATUTINO')
        self.assertContains(resposta, '<details class="filtros-recolhiveis mais-filtros" open>')
        self.assertContains(resposta, '<span data-parte-filtro="contagem"> (2)</span>', html=False)

    def test_filtrando_por_com_x_para_tirar_cada_um(self):
        resposta = self.get(busca='plan', ambiente_filtro=self.sala.codigo)
        ativos = {f['rotulo']: f['url'] for f in resposta.context['ativos']}
        self.assertEqual(set(ativos), {'Busca: "plan"', 'Ambiente: Sala Invertida'})
        # Tirar o ambiente mantém a busca
        self.assertIn('busca=plan', ativos['Ambiente: Sala Invertida'])
        self.assertNotIn('ambiente_filtro', ativos['Ambiente: Sala Invertida'])
        self.assertNotIn('busca', ativos['Busca: "plan"'])

    def test_atalhos_de_uso(self):
        resposta = self.get()
        nao_usei = next(a for a in resposta.context['atalhos'] if a['rotulo'] == 'Não utilizado')
        resposta = self.client.get(reverse('historico') + nao_usei['url'])
        self.assertEqual(list(resposta.context['agendamentos']), [self.recente])
        ligado = next(a for a in resposta.context['atalhos'] if a['rotulo'] == 'Não utilizado')
        self.assertTrue(ligado['ativo'])
        self.assertNotIn('uso=', ligado['url'])  # clicar de novo desliga

    def test_datas_invertidas_sao_trocadas_e_vao_ate_hoje(self):
        de, ate = self.hoje - timedelta(days=1), self.hoje - timedelta(days=10)
        resposta = self.get(de=de.isoformat(), ate=ate.isoformat())
        self.assertEqual(list(resposta.context['agendamentos']), [self.recente])
        self.assertEqual((resposta.context['filtros']['de'], resposta.context['filtros']['ate']), (ate.isoformat(), de.isoformat()))
        self.assertContains(resposta, f'max="{self.hoje.isoformat()}"')

    def test_partes_trocadas_pela_busca_automatica(self):
        html = self.get().content.decode()
        for parte in ('rapidos', 'ativos', 'contagem', 'resultados', 'limpar'):
            self.assertIn(f'data-parte-filtro="{parte}"', html, parte)
