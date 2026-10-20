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


class MenuUsuarioTest(BaseTestCase):
    def partes(self, usuario):
        self.entrar(usuario)
        html = self.client.get(reverse('home')).content.decode()
        menu_principal = html.split('id="menu-principal"')[1].split('</nav>')[0]
        menu_usuario = html.split('id="menu-usuario-lista"')[1].split('</form>')[0]
        return menu_principal, menu_usuario

    def test_administracao_fica_no_menu_do_usuario_do_admin(self):
        principal, do_usuario = self.partes(self.admin)
        self.assertNotIn('Administração', principal)
        for nome in ('admin:index', 'lista_usuarios', 'baixar_backup', 'perfil', 'logout'):
            self.assertIn(reverse(nome), do_usuario)

    def test_coordenacao_nao_ve_administracao(self):
        # No admin a coordenação não tem permissão para nada; quem gerencia contas é o administrador
        principal, do_usuario = self.partes(self.coordenador)
        for nome in ('admin:index', 'lista_usuarios', 'baixar_backup'):
            self.assertNotIn(reverse(nome), principal + do_usuario)
        self.assertIn(reverse('perfil'), do_usuario)

    def test_professor_nao_ve_administracao(self):
        principal, do_usuario = self.partes(self.professor)
        self.assertNotIn(reverse('admin:index'), principal + do_usuario)
        self.assertIn('Professor', do_usuario)
        self.assertIn(reverse('perfil'), do_usuario)

    def test_papel_exibido_no_menu(self):
        self.assertIn('Administrador', self.partes(self.admin)[1])
        self.assertIn('Coordenação', self.partes(self.coordenador)[1])
        self.assertIn('Aguardando liberação', self.partes(self.sem_permissao)[1])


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

    def test_coordenacao_comeca_em_meus_e_pode_ver_todos(self):
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('home'))
        self.assertFalse(resposta.context['ver_todos'])
        self.assertContains(resposta, 'class="seletor"')
        self.assertEqual(self.listar(), [])
        self.assertEqual(set(self.listar(todos='1')), {self.futuro, self.noturno, self.de_outro})

    def test_superusuario_comeca_em_todos(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('home'))
        self.assertTrue(resposta.context['ver_todos'])
        self.assertContains(resposta, 'Agenda da escola')
        self.assertEqual(set(self.listar()), {self.futuro, self.noturno, self.de_outro})
        # "Meus" continua disponível e é mantido ao filtrar e exportar
        resposta = self.client.get(reverse('home'), {'todos': '0'})
        self.assertFalse(resposta.context['ver_todos'])
        self.assertEqual(list(resposta.context['agendamentos']), [])
        self.assertContains(resposta, 'name="todos" value="0"')
        self.assertContains(resposta, '/exportar-pdf/?todos=0')

    def test_superusuario_relatorios_e_historico_comecam_em_todos(self):
        self.entrar(self.admin)
        self.assertEqual(self.client.get(reverse('relatorios')).context['total'], 4)
        self.assertEqual(self.client.get(reverse('relatorios'), {'todos': '0'}).context['total'], 0)
        self.assertTrue(self.client.get(reverse('historico')).context['ver_todos'])

    def test_professor_nao_usa_todos(self):
        self.entrar(self.professor)
        self.assertNotIn(self.de_outro, self.listar(todos='1'))
        self.assertNotContains(self.client.get(reverse('home')), 'class="seletor"')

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
        # Para o professor, a reserva alheia aparece só como "Reservado"
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, 'Reservado')
        self.assertNotContains(resposta, '9Z')
        self.assertContains(resposta, 'novo=1')
        # A coordenação vê a turma e o professor
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, '9Z')
        self.assertContains(resposta, 'Bruno')

    def test_superusuario_altera_reserva_pela_grade(self):
        agendamento = self.criar_agendamento(usuario=self.outro_professor, professor='Bruno', turma='9Z')
        url_editar = reverse('editar_agendamento', args=[agendamento.pk])
        url_grade = reverse('disponibilidade') + f'?data={self.daqui_5.isoformat()}'

        self.entrar(self.admin)
        resposta = self.client.get(url_grade)
        self.assertContains(resposta, f'href="{url_editar}?voltar=')
        self.assertContains(resposta, 'celula-editavel')

        dados = self.dados_formulario(horario=self.manha_1.pk, aula='Alterada pela grade')
        resposta = self.client.post(f'{url_editar}?voltar={url_grade}', dados)
        self.assertRedirects(resposta, url_grade)
        agendamento.refresh_from_db()
        self.assertEqual(agendamento.aula, 'Alterada pela grade')

    def test_voltar_externo_e_ignorado(self):
        agendamento = self.criar_agendamento()
        self.entrar(self.admin)
        resposta = self.client.post(
            reverse('editar_agendamento', args=[agendamento.pk]) + '?voltar=https://exemplo-malicioso.com/',
            self.dados_formulario(horario=self.manha_1.pk),
        )
        self.assertRedirects(resposta, reverse('home'))

    def test_professor_e_coordenacao_nao_veem_link_de_alterar_na_grade(self):
        agendamento = self.criar_agendamento(usuario=self.outro_professor, turma='9Z')
        url_editar = reverse('editar_agendamento', args=[agendamento.pk])
        for usuario in (self.professor, self.outro_professor, self.coordenador):
            self.entrar(usuario)
            resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
            self.assertContains(resposta, 'Reservado' if usuario == self.professor else '9Z')
            self.assertNotContains(resposta, url_editar)

    def test_reserva_encerrada_nao_tem_link_de_alterar(self):
        passado = self.criar_agendamento(data=self.hoje - timedelta(days=1), turma='ANTIGA')
        self.entrar(self.admin)
        resposta = self.client.get(reverse('disponibilidade'), {'data': passado.data.isoformat()})
        self.assertContains(resposta, 'ANTIGA')
        self.assertNotContains(resposta, reverse('editar_agendamento', args=[passado.pk]))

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
