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
