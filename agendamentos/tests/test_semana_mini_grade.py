"""Semana da Agenda em mini grade: ocupação de todos, detalhes conforme a permissão, lista enxuta"""
from datetime import timedelta

from django.urls import reverse

from ..models import Agendamento
from ..views.calendario import sigla
from .base import BaseTestCase


class SemanaMiniGradeTests(BaseTestCase):
    def api(self, usuario, data, **extra):
        self.entrar(usuario)
        return self.client.get(reverse('api_calendario'), {'mes': data.strftime('%Y-%m'), **extra}).json()

    def test_ocupacao_traz_todos_mas_detalhes_so_de_quem_pode(self):
        self.criar_agendamento(aula='Minha aula')
        self.criar_agendamento(usuario=self.outro_professor, horario=self.manha_2, aula='Aula do colega',
                               uso=Agendamento.NAO_USOU)
        dados = self.api(self.professor, self.daqui_5)
        do_dia = dados['ocupacao'][self.daqui_5.isoformat()]
        self.assertEqual(len(do_dia), 2)  # a ocupação é de todos, mesmo em "Meus"
        por_horario = {r[1]: r for r in do_dia}
        self.assertEqual(por_horario[self.manha_1.pk][2], 'minha')
        self.assertIn('Minha aula', por_horario[self.manha_1.pk][3])
        colega = por_horario[self.manha_2.pk]
        self.assertEqual(colega[2], 'ocupado')  # "Não usou" do colega não aparece para o professor
        self.assertIn('Reservado', colega[3])
        self.assertNotIn('Aula do colega', colega[3])
        self.assertEqual(colega[4], '')  # a turma do colega não aparece no quadradinho
        self.assertEqual(por_horario[self.manha_1.pk][4], '1A')
        # A lista (escopo Meus) continua só com as próprias
        self.assertEqual(len(dados['dias'][self.daqui_5.isoformat()]), 1)

    def test_coordenacao_ve_detalhes_e_nao_usou(self):
        self.criar_agendamento(usuario=self.outro_professor, aula='Aula do colega', uso=Agendamento.NAO_USOU)
        dados = self.api(self.coordenador, self.daqui_5)
        r = dados['ocupacao'][self.daqui_5.isoformat()][0]
        self.assertEqual(r[2], 'nao-usou')
        self.assertIn('Aula do colega', r[3])

    def test_aula_usada_que_terminou_e_encerrado(self):
        ontem = self.hoje - timedelta(days=1)
        self.criar_agendamento(data=ontem, uso=Agendamento.USOU)
        dados = self.api(self.professor, ontem)
        self.assertEqual(dados['ocupacao'][ontem.isoformat()][0][2], 'encerrado')
        self.assertEqual(dados['dias'][ontem.isoformat()][0]['estado'], 'encerrado')

    def test_pagina_da_semana_traz_a_estrutura_e_a_troca_grade_lista(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'periodo': 'semana'})
        self.assertContains(resposta, 'data-modo-semana')
        self.assertContains(resposta, 'data-modo="lista"')
        self.assertNotContains(resposta, 'Com reservas')
        dados = resposta.context['agendamentos_dados']
        self.assertTrue(dados['grade']['horarios'])
        siglas = {a['sigla'] for a in dados['grade']['ambientes']}
        self.assertIn('LAB', siglas)

    def test_mes_nao_mostra_a_troca(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'periodo': 'mes'})
        self.assertNotContains(resposta, 'data-modo-semana')
        self.assertContains(resposta, 'Com reservas')

    def test_sigla_do_ambiente(self):
        self.assertEqual(sigla('Laboratório de Informática'), 'LAB')
        self.assertEqual(sigla('Anfiteatro'), 'ANF')
        self.assertEqual(sigla('Área externa'), 'ARE')


class DisposicaoDoDiaTests(BaseTestCase):
    def dia(self, usuario):
        self.entrar(usuario)
        return self.client.get(reverse('disponibilidade'), {'visao': 'grade', 'data': self.daqui_5.isoformat()})

    def test_lotacao_livres_por_ambiente_e_turno(self):
        self.criar_agendamento(data=self.daqui_5, horario=self.manha_1, ambiente=self.lab)
        resposta = self.dia(self.professor)
        resumo = resposta.context['resumo_dia']
        self.assertEqual(resumo['ocupados'], 1)
        self.assertGreater(resumo['total'], 1)
        self.assertContains(resposta, f"{resumo['ocupados']}/{resumo['total']} ocupados")
        self.assertNotContains(resposta, 'class="th-livres"')  # o cabeçalho das colunas tem só o nome
        self.assertContains(resposta, 'class="turno-resumo"')
        self.assertContains(resposta, 'Próximo livre:')

    def test_barra_do_topo_e_cards_em_duas_linhas(self):
        self.criar_agendamento(data=self.daqui_5, horario=self.manha_1, ambiente=self.lab, aula='Robótica')
        resposta = self.dia(self.coordenador)
        html = resposta.content.decode()
        self.assertIn('class="barra-agenda"', html)
        self.assertLess(html.index('class="navegacao-data"'), html.index('class="seletor seletor-periodo"'))
        self.assertContains(resposta, '<span class="celula-aula">· Robótica</span>')
        self.assertNotContains(resposta, "content: 'Alterar")

    def test_semana_mantem_o_seletor_de_periodo(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'periodo': 'semana'})
        self.assertContains(resposta, 'class="seletor seletor-periodo"')
        self.assertNotContains(resposta, 'class="barra-agenda"')

    def test_legenda_no_rodape_e_selecao_escondida_no_celular(self):
        from pathlib import Path

        from django.conf import settings
        resposta = self.dia(self.professor)
        html = resposta.content.decode()
        self.assertLess(html.index('class="legenda-agenda"'), html.index('</section>'))  # dentro do quadro
        css = (Path(settings.BASE_DIR) / 'agendamentos/static/agendamentos/css/app.css').read_text(encoding='utf-8')
        celular = css.split('.seletor-visao-agenda[data-visao="grade"] { display: none; }', 1)[1][:3000]
        self.assertIn('.barra-grade [data-modo-selecao]', celular)

    def test_celular_poe_o_periodo_ao_lado_do_titulo(self):
        from pathlib import Path

        from django.conf import settings
        css = (Path(settings.BASE_DIR) / 'agendamentos/static/agendamentos/css/app.css').read_text(encoding='utf-8')
        self.assertIn('.cabecalho-pagina:has(.seletor-periodo) .seletor-periodo { grid-column: 2; grid-row: 1;', css)
        self.assertIn('.cabecalho-pagina:has(.seletor-periodo) h1 { grid-column: 1; grid-row: 1; }', css)
        self.assertIn('.cabecalho-pagina:has(.barra-agenda) > div:first-child > p { display: none; }', css)  # subtítulo do Dia

    def test_sigla_do_dia_da_semana_ao_lado_da_data(self):
        html = self.dia(self.professor).content.decode()
        trecho = html.split('id="data"', 1)[1].split('aria-label="Próximo dia"', 1)[0]
        self.assertIn('class="dia-da-semana"', trecho)
        self.assertIn('class="campo-data"', html.split('id="data"', 1)[0][-300:])  # dentro da caixa da data

    def test_botoes_na_mesma_linha_da_lotacao(self):
        html = self.dia(self.professor).content.decode()
        linha = html.split('class="topo-grade"', 1)[1].split('<div class="tabela-rolagem">', 1)[0]
        self.assertIn('class="lotacao-dia"', linha)
        self.assertIn('data-modo-selecao', linha)


class ConfirmarUsoNoMeioTests(BaseTestCase):
    def test_card_obrigatorio_centralizado(self):
        from pathlib import Path

        from django.conf import settings
        css = (Path(settings.BASE_DIR) / 'agendamentos/static/agendamentos/css/app.css').read_text(encoding='utf-8')
        self.assertIn('.modal-obrigatorio { z-index: 200; align-items: center; }', css)


class BuscaSugestoesTests(BaseTestCase):
    def test_busca_sem_datalist_e_com_lista_propria(self):
        from pathlib import Path

        from django.conf import settings
        self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.get(reverse('reservas'))
        self.assertContains(resposta, 'data-busca-sugestoes')
        self.assertNotContains(resposta, '<datalist')
        self.assertNotContains(resposta, 'Sugestões ao digitar')  # o comentário do template não vaza para a página
        js = (Path(settings.BASE_DIR) / 'agendamentos/static/agendamentos/js/reservas.js').read_text(encoding='utf-8')
        self.assertIn("lista.className = 'sugestoes-busca'", js)
        self.assertIn('getBoundingClientRect', js)
