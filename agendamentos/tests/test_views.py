from datetime import timedelta

from django.urls import reverse

from ..models import Agendamento
from .base import BaseTestCase


class AcessoTest(BaseTestCase):
    def test_paginas_exigem_login(self):
        for nome in ('home', 'disponibilidade', 'calendario', 'historico', 'relatorios', 'exportar_pdf', 'perfil'):
            resposta = self.client.get(reverse(nome))
            self.assertEqual(resposta.status_code, 302, nome)
            self.assertTrue(resposta.url.startswith(reverse('login')), nome)

    def test_paginas_abrem_para_professor(self):
        self.criar_agendamento()
        self.entrar(self.professor)
        for nome in ('home', 'disponibilidade', 'calendario', 'historico', 'relatorios', 'perfil'):
            self.assertEqual(self.client.get(reverse(nome)).status_code, 200, nome)


class HomeTest(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.futuro = cls.criar_agendamento()
        cls.noturno = cls.criar_agendamento(
            data=cls.hoje + timedelta(days=6), ambiente=cls.anfiteatro, horario=cls.noite_1, turma='2B', aula='História',
        )
        cls.passado = cls.criar_agendamento(data=cls.hoje - timedelta(days=2), turma='HIST', aula='Aula Passada')
        cls.de_outro = cls.criar_agendamento(
            usuario=cls.outro_professor, ambiente=cls.sala, turma='9Z', aula='Outro Professor', professor='Bruno',
        )

    def listar(self, **params):
        return list(self.client.get(reverse('home'), params).context['agendamentos'])

    def test_mostra_so_os_proprios_futuros(self):
        self.entrar(self.professor)
        self.assertEqual(set(self.listar()), {self.futuro, self.noturno})

    def test_filtros_combinados(self):
        self.entrar(self.professor)
        resultado = self.listar(busca='Python', data_filtro=self.daqui_5.isoformat(),
                                turno_filtro='MATUTINO', ambiente_filtro='LAB_INFO')
        self.assertEqual(resultado, [self.futuro])

    def test_busca_por_ambiente_sem_acento(self):
        self.entrar(self.professor)
        # Com filtro ativo a busca inclui o histórico; os dois ficam no Laboratório
        self.assertEqual(set(self.listar(busca='informatica')), {self.futuro, self.passado})

    def test_filtro_inclui_passados(self):
        self.entrar(self.professor)
        self.assertEqual(self.listar(busca='Passada'), [self.passado])

    def test_busca_por_turno(self):
        self.entrar(self.professor)
        self.assertEqual(self.listar(busca='noturno'), [self.noturno])

    def test_coordenacao_ve_todos(self):
        self.entrar(self.coordenador)
        self.assertContains(self.client.get(reverse('home')), '>Ver todos</a>')
        self.assertContains(self.client.get(reverse('home'), {'todos': '1'}), '>Ver só os meus</a>')
        self.assertEqual(set(self.listar(todos='1')), {self.futuro, self.noturno, self.de_outro})
        self.assertEqual(self.listar(), [])

    def test_professor_nao_usa_todos(self):
        self.entrar(self.professor)
        self.assertNotIn(self.de_outro, self.listar(todos='1'))

    def test_atalho_da_disponibilidade_preenche_formulario(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'), {
            'novo': '1', 'data': self.amanha.isoformat(), 'ambiente': self.sala.pk, 'horario': self.tarde_1.pk,
        })
        form = resposta.context['form']
        self.assertTrue(resposta.context['abrir_modal'])
        self.assertEqual(form.initial['ambiente'], self.sala)
        self.assertEqual(form.initial['turno'], 'VESPERTINO')


class CriarAgendamentoTest(BaseTestCase):
    def test_professor_cria(self):
        self.entrar(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario())
        self.assertRedirects(resposta, reverse('home'))
        agendamento = Agendamento.objects.get(aula='Robótica')
        self.assertEqual(agendamento.usuario, self.professor)
        self.assertEqual(agendamento.professor, 'Ana')

    def test_usuario_sem_grupo_nao_cria(self):
        self.entrar(self.sem_permissao)
        self.client.post(reverse('home'), self.dados_formulario())
        self.assertFalse(Agendamento.objects.exists())

    def test_conflito_reabre_formulario(self):
        self.criar_agendamento(horario=self.manha_2, usuario=self.outro_professor)
        self.entrar(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario())
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.context['abrir_modal'])
        self.assertEqual(Agendamento.objects.count(), 1)


class EditarExcluirTest(BaseTestCase):
    def setUp(self):
        self.agendamento = self.criar_agendamento()

    def test_dono_edita(self):
        self.entrar(self.professor)
        url = reverse('editar_agendamento', args=[self.agendamento.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        dados = self.dados_formulario(horario=self.manha_1.pk, aula='Aula Nova')
        self.assertRedirects(self.client.post(url, dados), reverse('home'))
        self.agendamento.refresh_from_db()
        self.assertEqual(self.agendamento.aula, 'Aula Nova')

    def test_editar_com_conflito_mantem_resumo_original(self):
        self.criar_agendamento(data=self.amanha, usuario=self.outro_professor)
        self.entrar(self.professor)
        resposta = self.client.post(
            reverse('editar_agendamento', args=[self.agendamento.pk]),
            self.dados_formulario(data=self.amanha.isoformat(), horario=self.manha_1.pk),
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.context['resumo']['data'], self.daqui_5)
        self.assertNotContains(resposta, 'já existe')
        self.agendamento.refresh_from_db()
        self.assertEqual(self.agendamento.data, self.daqui_5)

    def test_editar_invalido_mostra_erros(self):
        self.entrar(self.professor)
        resposta = self.client.post(
            reverse('editar_agendamento', args=[self.agendamento.pk]), self.dados_formulario(segmento='INVALIDO'),
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('segmento', resposta.context['form'].errors)

    def test_outro_professor_nao_edita_nem_exclui(self):
        self.entrar(self.outro_professor)
        self.assertEqual(self.client.get(reverse('editar_agendamento', args=[self.agendamento.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('deletar_agendamento', args=[self.agendamento.pk])).status_code, 403)

    def test_coordenacao_exclui_de_qualquer_um(self):
        self.entrar(self.coordenador)
        self.client.post(reverse('deletar_agendamento', args=[self.agendamento.pk]))
        self.assertFalse(Agendamento.objects.exists())

    def test_nao_edita_o_que_ja_passou(self):
        passado = self.criar_agendamento(data=self.hoje - timedelta(days=3))
        self.entrar(self.professor)
        resposta = self.client.get(reverse('editar_agendamento', args=[passado.pk]))
        self.assertRedirects(resposta, reverse('historico'))

    def test_exclusao_ajax(self):
        self.entrar(self.professor)
        resposta = self.client.post(
            reverse('deletar_agendamento', args=[self.agendamento.pk]), HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resposta.json()['status'], 'success')

    def test_pagina_de_confirmacao(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('deletar_agendamento', args=[self.agendamento.pk]))
        self.assertContains(resposta, 'Excluir reserva')
        self.assertTrue(Agendamento.objects.exists())


class HistoricoCalendarioTest(BaseTestCase):
    def test_historico_mostra_passados(self):
        passado = self.criar_agendamento(data=self.hoje - timedelta(days=1))
        self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.get(reverse('historico'))
        self.assertEqual(list(resposta.context['agendamentos']), [passado])
        self.assertNotContains(resposta, 'Nenhuma reserva no histórico')

    def test_historico_vazio(self):
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('historico')), 'Nenhuma reserva no histórico')

    def test_calendario_escapa_html(self):
        self.criar_agendamento(turma='</script><script>alert(1)</script>')
        self.entrar(self.professor)
        resposta = self.client.get(reverse('calendario'))
        self.assertNotContains(resposta, '</script><script>alert(1)')


class DisponibilidadeTest(BaseTestCase):
    def test_grade_mostra_ocupado_e_livre(self):
        self.criar_agendamento(usuario=self.outro_professor, professor='Bruno', turma='9Z')
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, '9Z')
        self.assertContains(resposta, 'Bruno')
        self.assertContains(resposta, 'novo=1')

    def test_sem_permissao_nao_ve_link_de_reserva(self):
        self.entrar(self.sem_permissao)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertNotContains(resposta, 'novo=1')

    def test_api_horarios_ocupados(self):
        agendamento = self.criar_agendamento()
        self.entrar(self.professor)
        url = reverse('api_horarios_ocupados')
        params = {'data': self.daqui_5.isoformat(), 'ambiente': self.lab.pk}
        self.assertEqual(self.client.get(url, params).json(), {'ocupados': [self.manha_1.pk]})
        self.assertEqual(self.client.get(url, {**params, 'ignorar': agendamento.pk}).json(), {'ocupados': []})
        self.assertEqual(self.client.get(url, {'data': 'x'}).json(), {'ocupados': []})
