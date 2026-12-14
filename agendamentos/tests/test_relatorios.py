from datetime import timedelta

from django.urls import reverse

from .base import BaseTestCase


class RelatoriosTest(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.criar_agendamento()
        cls.criar_agendamento(ambiente=cls.sala, horario=cls.tarde_1, turma='2B')
        cls.criar_agendamento(data=cls.hoje - timedelta(days=3), turma='3C')

    def setUp(self):
        self.entrar(self.professor)

    def test_totais_e_rotulos_legiveis(self):
        resposta = self.client.get(reverse('relatorios'))
        self.assertEqual(resposta.context['total'], 3)
        self.assertEqual(resposta.context['total_futuros'], 2)
        self.assertEqual(resposta.context['total_passados'], 1)
        graficos = resposta.context['graficos']
        self.assertIn('Laboratório de Informática', graficos['ambiente']['rotulos'])
        self.assertIn('Vespertino', graficos['turno']['rotulos'])
        self.assertNotIn('LAB_INFO', graficos['ambiente']['rotulos'])

    def test_filtro_por_ambiente_e_periodo(self):
        resposta = self.client.get(reverse('relatorios'), {'ambiente': self.sala.pk})
        self.assertEqual(resposta.context['total'], 1)
        resposta = self.client.get(reverse('relatorios'), {'data_inicio': self.hoje.isoformat()})
        self.assertEqual(resposta.context['total'], 2)

    def test_pdf(self):
        resposta = self.client.get(reverse('exportar_pdf'))
        self.assertEqual(resposta['Content-Type'], 'application/pdf')
        self.assertTrue(resposta.content.startswith(b'%PDF'))
        self.assertIn('attachment', resposta['Content-Disposition'])

    def test_pdf_com_filtro(self):
        resposta = self.client.get(reverse('exportar_pdf'), {'data_inicio': (self.hoje - timedelta(days=10)).isoformat()})
        self.assertTrue(resposta.content.startswith(b'%PDF'))

    def test_pdf_nome_com_marcacao_nao_quebra(self):
        self.professor.first_name = '<b>Ana & Cia</b>'
        self.professor.save()
        self.assertEqual(self.client.get(reverse('exportar_pdf')).status_code, 200)


class AdminTest(BaseTestCase):
    def test_lista_e_exporta_csv(self):
        agendamento = self.criar_agendamento()
        self.entrar(self.admin)
        self.assertEqual(self.client.get(reverse('admin:agendamentos_agendamento_changelist')).status_code, 200)
        resposta = self.client.post(reverse('admin:agendamentos_agendamento_changelist'), {
            'action': 'exportar_csv', '_selected_action': [agendamento.pk],
        })
        self.assertEqual(resposta['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn('Laboratório de Informática', resposta.content.decode('utf-8'))

    def test_comando_criar_usuario_teste(self):
        from io import StringIO
        from django.contrib.auth.models import User
        from django.core.management import call_command

        saida = StringIO()
        call_command('criar_usuario_teste', '--email', 'Demo@Example.com', stdout=saida)
        self.assertIn('Senha gerada', saida.getvalue())
        demo = User.objects.get(email='demo@example.com')
        self.assertEqual(demo.username, 'demo@example.com')
        self.assertFalse(demo.is_staff)
        self.assertTrue(demo.groups.filter(name='Professores').exists())


class FiltroPorSegmentoETurmaTest(BaseTestCase):
    def setUp(self):
        from ..models import Turma
        self.turma_em = Turma.objects.create(nome='ZZ-EM', ano=self.daqui_5.year, segmento=self.em)
        self.criar_agendamento(turma=self.turma_em, aula='Aula do EM')
        self.criar_agendamento(horario=self.manha_2, aula='Aula do EF')
        self.entrar(self.professor)

    def test_agenda_filtra_por_segmento(self):
        resposta = self.client.get(reverse('reservas'), {'segmento_filtro': self.em.pk, 'filtrar': '1'})
        self.assertEqual([a.aula for a in resposta.context['agendamentos']], ['Aula do EM'])

    def test_relatorio_filtra_por_segmento_e_turma_e_tem_grafico(self):
        resposta = self.client.get(reverse('relatorios'), {'segmento': self.em.pk})
        self.assertEqual(resposta.context['total'], 1)
        resposta = self.client.get(reverse('relatorios'), {'turma': self.turma_em.pk})
        self.assertEqual(resposta.context['total'], 1)
        resposta = self.client.get(reverse('relatorios'))
        graficos = resposta.context['graficos']['segmento']
        self.assertEqual(sorted(graficos['rotulos']), ['Ensino Fundamental 1', 'Ensino Médio'])  # por extenso
        self.assertIn('verde', graficos['cores'])
        self.assertContains(resposta, 'grafico-segmento')

    def test_pdf_respeita_o_filtro(self):
        resposta = self.client.get(reverse('exportar_pdf'), {'segmento': self.em.pk})
        self.assertEqual(resposta.status_code, 200)


class HistoricoDentroDeRelatoriosTest(BaseTestCase):
    """docs/REGRAS.md: o Histórico fica dentro de Relatórios (abas Visão geral e Histórico)"""

    def test_menu_sem_historico_e_abas_nas_duas_paginas(self):
        from django.urls import reverse
        self.entrar(self.professor)
        for nome, aba in (('relatorios', 'Visão geral'), ('historico', 'Histórico')):
            html = self.client.get(reverse(nome)).content.decode()
            menu = html.split('id="menu-principal"')[1].split('</nav>')[0]
            self.assertNotIn('>Histórico<', menu, nome)
            # Relatórios fica no menu do usuário (abaixo do nome), marcado nas duas abas
            self.assertNotIn(reverse('relatorios'), menu, nome)
            do_usuario = html.split('id="menu-usuario-lista"')[1]
            self.assertIn(f'href="{reverse("relatorios")}" class="item-com-icone ativo"', do_usuario, nome)
            self.assertIn('aria-label="Relatórios"', html, nome)
            self.assertIn(f'aria-current="page">{aba}</a>', html, nome)

    def test_aba_mantem_o_todos(self):
        from django.urls import reverse
        self.entrar(self.coordenador)
        html = self.client.get(reverse('relatorios'), {'todos': '1'}).content.decode()
        self.assertIn(f'href="{reverse("historico")}?todos=1"', html)

    def test_descricao_virou_interrogacao_ao_lado_do_titulo(self):
        from django.urls import reverse
        self.entrar(self.coordenador)
        for nome, texto in (('relatorios', 'Uso dos ambientes por todos os professores.'),
                            ('historico', 'Histórico: reservas que já aconteceram, de todos os professores.')):
            html = self.client.get(reverse(nome), {'todos': '1'}).content.decode()
            self.assertIn('class="titulo-com-dica"', html, nome)
            self.assertIn(f'role="tooltip" id="dica-relatorios">{texto}</span>', html, nome)
            self.assertNotIn(f'<p class="mt">{texto[:20]}', html, nome)


class SecaoDeGraficosDosRelatoriosTest(BaseTestCase):
    """08/12/2026: Relatórios com a seção "Gráficos" logo abaixo dos números (tempo, uso, horário, ambiente...)"""

    def test_linha_do_tempo_por_dia_e_por_mes(self):
        from datetime import date

        from ..services.graficos import linha_do_tempo
        por_dia = linha_do_tempo([date(2026, 3, 2), date(2026, 3, 2), date(2026, 3, 4)], date(2026, 3, 1), date(2026, 3, 5))
        self.assertEqual(por_dia['por'], 'dia')
        self.assertEqual(por_dia['rotulos'], ['01/03', '02/03', '03/03', '04/03', '05/03'])
        self.assertEqual(por_dia['valores'], [0, 2, 0, 1, 0])
        por_mes = linha_do_tempo([date(2026, 1, 10), date(2026, 3, 5), date(2026, 3, 20)])
        self.assertEqual(por_mes['por'], 'mês')
        self.assertEqual(por_mes['rotulos'], ['jan/26', 'fev/26', 'mar/26'])
        self.assertEqual(por_mes['valores'], [1, 0, 2])
        self.assertEqual(linha_do_tempo([])['valores'], [])

    def test_secao_graficos_com_os_dados(self):
        self.criar_agendamento(data=self.amanha, horario=self.manha_1)
        self.criar_agendamento(data=self.amanha, horario=self.tarde_1, ambiente=self.lab)
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('relatorios') + '?todos=1')
        html = resposta.content.decode()
        self.assertIn('id="titulo-graficos"', html)
        for canvas in ('tempo', 'uso', 'turno', 'horario', 'ambiente', 'segmento', 'dia'):
            self.assertIn(f'id="grafico-{canvas}"', html)
        # A seção vem antes de "Aulas que aconteceram"
        self.assertLess(html.index('id="titulo-graficos"'), html.index('id="titulo-uso"'))
        graficos = resposta.context['graficos']
        self.assertEqual(sum(graficos['tempo']['valores']), 2)
        self.assertEqual(graficos['horario']['rotulos'], ['07:00', '13:00'])
        self.assertEqual(graficos['uso']['rotulos'], ['Com check-in', 'Não utilizadas', 'Sem resposta'])
        # "Download" em cada gráfico desenhado (o "Por turma" é uma lista de barras, sem botão)
        for canvas in ('tempo', 'uso', 'turno', 'horario', 'ambiente', 'segmento', 'dia'):
            self.assertIn(f'data-salvar-grafico="grafico-{canvas}"', html)
        self.assertEqual(html.count('data-salvar-grafico='), 7)
        self.assertIn('js/salvar-grafico.js', html)


class ResumoDoMesTest(BaseTestCase):
    """09/12/2026: Relatórios → Resumo do mês, para a direção (coordenação e administrador)"""

    def test_so_coordenacao_e_administrador(self):
        self.entrar(self.professor)
        self.assertEqual(self.client.get(reverse('resumo_do_mes')).status_code, 403)
        self.entrar(self.coordenador)
        self.assertEqual(self.client.get(reverse('resumo_do_mes')).status_code, 200)

    def test_numeros_do_mes_e_comparacao_com_o_anterior(self):
        from ..models import Agendamento
        from ..services import resumo_mes
        mes = self.hoje.replace(day=1)
        anterior = resumo_mes.mes_anterior(mes)
        dia_anterior = anterior + timedelta(days=9)
        passada = self.criar_agendamento(data=self.hoje - timedelta(days=0), horario=self.manha_1)
        Agendamento.objects.filter(pk=passada.pk).update(uso=Agendamento.USOU)
        self.criar_agendamento(data=self.hoje, horario=self.tarde_1, ambiente=self.sala)
        Agendamento.objects.create(usuario=self.professor, professor='Ana', data=dia_anterior, ambiente=self.lab,
                                   horario=self.manha_2, turma=self.turma_ef2, aula='Robótica')
        dados = resumo_mes.montar(mes)
        self.assertEqual(dados['atual']['reservas'], 2)
        self.assertEqual(dados['anterior']['reservas'], 1)
        self.assertEqual(dados['diferencas']['reservas'], {'valor': '+1', 'numero': 1, 'sentido': 'sobe'})
        self.assertEqual(dados['atual']['professores'], 1)

    def test_pagina_com_o_mes_escolhido_e_aba(self):
        from ..services import resumo_mes
        anterior = resumo_mes.mes_anterior(self.hoje.replace(day=1))
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('resumo_do_mes') + f'?mes={anterior:%Y-%m}')
        self.assertEqual(resposta.context['resumo']['mes'], anterior)
        html = resposta.content.decode()
        self.assertIn('Resumo de ', html)
        self.assertIn('data-imprimir', html)
        self.assertIn(f'href="{reverse("resumo_do_mes")}"', self.client.get(reverse('relatorios')).content.decode())
        # Mês inválido ou futuro volta para o atual
        futuro = self.client.get(reverse('resumo_do_mes') + '?mes=2099-01')
        self.assertEqual(futuro.context['resumo']['mes'], self.hoje.replace(day=1))


class DadosDeApresentacaoTest(BaseTestCase):
    """09/12/2026: popular_demo --apresentacao (site de demonstração): reservas de meses, uso respondido e chamados"""

    def test_cria_reservas_uso_e_chamados_e_o_limpar_apaga(self):
        from io import StringIO

        from django.contrib.auth.models import User
        from django.core.management import call_command

        from ..models import Agendamento, Chamado
        call_command('popular_demo', '--apresentacao', '--semente', '7', stdout=StringIO())
        demo = Agendamento.objects.filter(usuario__username__startswith='demo_')
        self.assertGreater(demo.count(), 100)
        self.assertTrue(demo.filter(uso=Agendamento.USOU).exists())
        self.assertTrue(demo.filter(uso=Agendamento.NAO_USOU).exists())
        chamados = Chamado.objects.filter(rede='demonstracao')
        self.assertTrue(chamados.filter(situacao=Chamado.RESOLVIDO).exclude(responsavel=None).exists())
        self.assertEqual(chamados.filter(situacao__in=Chamado.EM_ABERTO).count(), 3)
        self.assertTrue(User.objects.filter(username__startswith='demo_te_').exists())
        call_command('popular_demo', '--limpar', stdout=StringIO())
        self.assertFalse(Agendamento.objects.filter(usuario__username__startswith='demo_').exists())
        self.assertFalse(Chamado.objects.filter(rede='demonstracao').exists())
        self.assertFalse(User.objects.filter(username__startswith='demo_').exists())


class TrocaDeMesTests(BaseTestCase):
    """11/12/2026: setas ‹ mês › no filtro dos Relatórios, que preenchem De e Até com o mês inteiro"""

    def test_sem_filtro_mostra_o_mes_atual_e_os_vizinhos(self):
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('relatorios'))
        mes = resposta.context['troca_de_mes']
        primeiro = self.hoje.replace(day=1)
        self.assertEqual(mes['atual']['data_inicio'], primeiro.isoformat())
        self.assertFalse(mes['ativo'])
        self.assertEqual(mes['anterior']['data_inicio'], (primeiro - timedelta(days=1)).replace(day=1).isoformat())
        self.assertContains(resposta, 'aria-label="Trocar de mês"')

    def test_mes_escolhido_fica_marcado_e_mantem_os_outros_filtros(self):
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('relatorios'), {'data_inicio': '2026-02-01', 'data_fim': '2026-02-28',
                                                           'ambiente': self.lab.pk})
        mes = resposta.context['troca_de_mes']
        self.assertTrue(mes['ativo'])
        self.assertEqual(mes['atual']['nome'], 'Fevereiro de 2026')
        self.assertEqual((mes['anterior']['data_inicio'], mes['anterior']['data_fim']), ('2026-01-01', '2026-01-31'))
        self.assertEqual((mes['proximo']['data_inicio'], mes['proximo']['data_fim']), ('2026-03-01', '2026-03-31'))
        self.assertContains(resposta, f'data_fim=2026-03-31&amp;ambiente={self.lab.pk}')

    def test_lupa_e_x_no_lugar_de_aplicar_e_limpar(self):
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('relatorios'))
        self.assertContains(resposta, 'aria-label="Aplicar o filtro"')
        self.assertContains(resposta, 'aria-label="Limpar os filtros"')
        self.assertContains(resposta, '<option value="" selected>Todos</option>', count=2)
