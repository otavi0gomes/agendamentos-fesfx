import re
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
        for nome in ('home', 'disponibilidade', 'historico', 'relatorios', 'perfil'):
            self.assertEqual(self.client.get(reverse(nome)).status_code, 200, nome)
        self.assertEqual(self.client.get(reverse('disponibilidade'), {'periodo': 'mes'}).status_code, 200)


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
        for nome in ('lista_usuarios', 'configuracoes', 'perfil', 'logout'):
            self.assertIn(reverse(nome), do_usuario)
        # Backup e a administração do Django ficam em Configurações
        for nome in ('admin:index', 'baixar_backup'):
            self.assertNotIn(reverse(nome), do_usuario)
        aba = self.client.get(reverse('manutencao'))
        self.assertContains(aba, reverse('baixar_backup'))
        self.assertContains(aba, reverse('admin:index'))
        # ... e não ficam mais no fim da aba Regras
        self.assertNotContains(self.client.get(reverse('configuracoes')), f'href="{reverse("baixar_backup")}"')

    def test_sem_nome_o_email_nao_se_repete_no_menu(self):
        """14/12/2026: sem nome cadastrado, o e-mail aparece uma vez só (e quebra dentro da caixa)"""
        from django.contrib.auth.models import User
        sem_nome = User.objects.create_user('admin.longo@exemplo.invalid', 'admin.longo@exemplo.invalid', 'x', is_superuser=True, is_staff=True)
        _, do_usuario = self.partes(sem_nome)
        cabecalho = do_usuario.split('class="menu-usuario-cabecalho')[1].split('</a>')[0]
        self.assertEqual(cabecalho.count('admin.longo@exemplo.invalid'), 1)
        self.assertIn('<span>Tecnologia Educacional</span>', cabecalho)

    def test_nome_no_menu_leva_ao_perfil_sem_item_meu_perfil(self):
        _, do_usuario = self.partes(self.professor)
        # O cabeçalho com a inicial e o nome é o link para Meu perfil
        cabecalho = re.search(r'<a href="([^"]+)" class="menu-usuario-cabecalho[^"]*"[^>]*>(.*?)</a>', do_usuario, re.S)
        self.assertIsNotNone(cabecalho)
        self.assertEqual(cabecalho.group(1), reverse('perfil'))
        self.assertIn('Ana', cabecalho.group(2))
        self.assertIn('Meu perfil: ', cabecalho.group(2))  # nome do link para leitor de tela
        # Não há mais o item "Meu perfil" separado
        self.assertEqual(do_usuario.count(f'href="{reverse("perfil")}"'), 1)
        self.assertNotIn('>Meu perfil</a>', do_usuario)
        # Em Meu perfil, o nome fica marcado
        html = self.client.get(reverse('perfil')).content.decode()
        self.assertRegex(html, r'class="menu-usuario-cabecalho ativo"[^>]*aria-current="page"')

    def test_relatorios_no_topo_para_coordenacao_e_abaixo_do_nome_para_professor(self):
        # Professor: Relatórios é o primeiro item depois do nome, no menu do usuário
        principal, do_usuario = self.partes(self.professor)
        self.assertNotIn(reverse('relatorios'), principal)
        depois_do_nome = do_usuario.split('</a>', 1)[1]
        self.assertEqual(re.search(r'<a href="([^"]+)"', depois_do_nome).group(1), reverse('relatorios'))
        # Coordenação e administrador usam todo dia: fica no menu do topo (e não repete no do nome)
        for usuario in (self.coordenador, self.admin):
            principal, do_usuario = self.partes(usuario)
            self.assertIn(reverse('relatorios'), principal, usuario)
            self.assertNotIn(reverse('relatorios'), do_usuario, usuario)
        # Em Relatórios e no Histórico, o item do professor fica marcado
        self.entrar(self.professor)
        for nome in ('relatorios', 'historico'):
            html = self.client.get(reverse(nome)).content.decode()
            menu = html.split('id="menu-usuario-lista"')[1]
            self.assertRegex(menu, r'class="item-com-icone ativo" aria-current="page"><svg[^>]*>.*?</svg>Relatórios</a>')

    def test_engrenagem_no_menu_e_modo_escuro_no_botao_de_acessibilidade(self):
        self.entrar(self.admin)
        html = self.client.get(reverse('home')).content.decode()
        topo, menu = html.split('id="menu-usuario-lista"')
        menu = menu.split('</form>')[0]
        # O modo escuro não fica no topo nem no menu: fica no botão de acessibilidade (canto inferior direito)
        self.assertNotIn('data-alternar-tema', topo)
        self.assertNotIn('data-alternar-tema', menu)
        acessibilidade = html.split('data-acessibilidade-flutuante', 1)[1]
        self.assertIn('data-alternar-tema', acessibilidade)
        self.assertIn('Modo escuro', acessibilidade)
        # Configurações aparece com a engrenagem
        self.assertRegex(menu, r'class="item-com-icone[^"]*"><svg[^>]*>.*?</svg>Configurações</a>')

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
        self.assertIn('Tecnologia Educacional', self.partes(self.admin)[1])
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
            usuario=cls.outro_professor, ambiente=cls.sala, turma='TURMA-9Z', aula='Outro Professor', professor='Bruno',
        )

    def listar(self, **params):
        return list(self.client.get(reverse('reservas'), params).context['agendamentos'])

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

    def test_coordenacao_ve_todos_sem_o_seletor_meus_todos(self):
        """11/12/2026: sem o seletor "Meus / Todos"; quem pode ver todos vê sempre todos"""
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('home'))
        self.assertTrue(resposta.context['ver_todos'])
        self.assertNotContains(resposta, 'aria-label="Agendamentos exibidos"')
        self.assertEqual(set(self.listar()), {self.futuro, self.noturno, self.de_outro})
        self.assertEqual(self.listar(todos='0'), [])
        for nome in ('reservas', 'historico', 'relatorios', 'disponibilidade'):
            self.assertNotContains(self.client.get(reverse(nome), follow=True), 'aria-label="Agendamentos exibidos"', msg_prefix=nome)

    def test_professor_continua_vendo_so_as_suas(self):
        self.entrar(self.professor)
        self.assertFalse(self.client.get(reverse('home')).context['ver_todos'])

    def test_superusuario_comeca_em_todos(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('reservas'))
        self.assertTrue(resposta.context['ver_todos'])
        self.assertContains(resposta, 'Próximas reservas <span class="cabecalho-contexto">da escola</span>')
        self.assertEqual(set(self.listar()), {self.futuro, self.noturno, self.de_outro})
        # "Meus" continua disponível e é mantido ao filtrar e exportar
        resposta = self.client.get(reverse('reservas'), {'todos': '0'})
        self.assertFalse(resposta.context['ver_todos'])
        self.assertEqual(list(resposta.context['agendamentos']), [])
        self.assertContains(resposta, '/exportar-pdf/?todos=0')
        # Sem reservas próprias a busca some; buscando, ela aparece e mantém o "Meus"
        resposta = self.client.get(reverse('reservas'), {'todos': '0', 'busca': 'x'})
        self.assertContains(resposta, 'name="todos" value="0"')

    def test_superusuario_relatorios_e_historico_comecam_em_todos(self):
        self.entrar(self.admin)
        self.assertEqual(self.client.get(reverse('relatorios')).context['total'], 4)
        self.assertEqual(self.client.get(reverse('relatorios'), {'todos': '0'}).context['total'], 0)
        self.assertTrue(self.client.get(reverse('historico')).context['ver_todos'])

    def test_professor_nao_usa_todos(self):
        self.entrar(self.professor)
        self.assertNotIn(self.de_outro, self.listar(todos='1'))
        self.assertNotContains(self.client.get(reverse('home')), 'aria-label="Agendamentos exibidos"')

    def test_atalho_da_disponibilidade_preenche_formulario(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'), {
            'novo': '1', 'data': self.amanha.isoformat(), 'ambiente': self.sala.pk, 'horario': self.tarde_1.pk,
        })
        form = resposta.context['form']
        self.assertTrue(resposta.context['abrir_modal'])
        self.assertEqual(form.initial['ambiente'], self.sala)
        self.assertEqual(form.initial['horario'], self.tarde_1)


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
            reverse('editar_agendamento', args=[self.agendamento.pk]), self.dados_formulario(turma='999999'),
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('turma', resposta.context['form'].errors)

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
        self.assertContains(resposta, 'Cancelar horário')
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
        resposta = self.client.get(reverse('disponibilidade'), {'periodo': 'mes'})
        self.assertNotContains(resposta, '</script><script>alert(1)')

    def test_calendario_traz_so_o_mes_exibido(self):
        este_mes = self.hoje.replace(day=1)
        mes_passado = (este_mes - timedelta(days=1)).replace(day=1)
        self.criar_agendamento(data=este_mes, turma='DESTE-MES')
        self.criar_agendamento(data=mes_passado, turma='MES-PASSADO')
        self.criar_agendamento(data=self.hoje, horario=self.noite_1, turma='DE-HOJE')
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'periodo': 'mes'})
        dados = resposta.context['agendamentos_dados']
        self.assertEqual(dados['mes'], este_mes.strftime('%Y-%m'))
        turmas = [item['turma'] for itens in dados['dias'].values() for item in itens]
        self.assertIn('DESTE-MES', turmas)
        self.assertNotIn('MES-PASSADO', turmas)
        self.assertIn('DE-HOJE', turmas)

        resposta = self.client.get(reverse('disponibilidade'), {'periodo': 'mes', 'mes': mes_passado.strftime('%Y-%m')})
        self.assertEqual(resposta.context['agendamentos_dados']['mes'], mes_passado.strftime('%Y-%m'))

    def test_api_do_calendario(self):
        mes_passado = (self.hoje.replace(day=1) - timedelta(days=1)).replace(day=1)
        self.criar_agendamento(data=mes_passado, turma='MES-PASSADO')
        self.criar_agendamento(usuario=self.outro_professor, data=mes_passado, horario=self.tarde_1, turma='DO-BRUNO')
        url = reverse('api_calendario')
        mes = mes_passado.strftime('%Y-%m')

        self.entrar(self.professor)
        json = self.client.get(url, {'mes': mes}).json()
        self.assertEqual(json['mes'], mes)
        self.assertEqual([i['turma'] for i in json['dias'][mes_passado.isoformat()]], ['MES-PASSADO'])
        self.assertEqual(self.client.get(url, {'mes': '2026-13'}).status_code, 400)
        self.assertEqual(self.client.get(url).status_code, 400)

        # Coordenação com ?todos=1 vê as reservas de todos
        self.entrar(self.coordenador)
        json = self.client.get(url, {'mes': mes, 'todos': '1'}).json()
        self.assertEqual(len(json['dias'][mes_passado.isoformat()]), 2)

    def test_api_do_calendario_exige_login(self):
        resposta = self.client.get(reverse('api_calendario'), {'mes': '2026-01'})
        self.assertEqual(resposta.status_code, 302)


class DisponibilidadeTest(BaseTestCase):
    def test_grade_mostra_ocupado_e_livre(self):
        self.criar_agendamento(usuario=self.outro_professor, professor='Bruno', turma='TURMA-9Z')
        # Para o professor, a reserva alheia aparece só como "Reservado"
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, 'Reservado')
        self.assertNotIn('TURMA-9Z', self.html_sem_cadastro_de_turmas(resposta))
        self.assertContains(resposta, 'novo=1')
        # A coordenação vê a turma e o professor
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, 'TURMA-9Z')
        self.assertContains(resposta, 'Bruno')

    def test_superusuario_altera_reserva_pela_grade(self):
        agendamento = self.criar_agendamento(usuario=self.outro_professor, professor='Bruno', turma='TURMA-9Z')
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

    def test_quem_ve_o_link_de_alterar_na_grade(self):
        agendamento = self.criar_agendamento(usuario=self.outro_professor, turma='TURMA-9Z')
        url_editar = reverse('editar_agendamento', args=[agendamento.pk])
        # Outro professor não altera (vê só "Reservado")
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, 'Reservado')
        self.assertNotContains(resposta, url_editar)
        # A coordenação clica para alterar, mas não arrasta a reserva de outra pessoa
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, f'href="{url_editar}?voltar=')
        self.assertNotContains(resposta, 'data-mover=')
        # O administrador clica e arrasta
        self.entrar(self.admin)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, f'data-mover="{url_editar}?parcial=1"')
        # O dono clica na própria reserva para alterar
        self.entrar(self.outro_professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, f'href="{url_editar}?voltar=')
        self.assertContains(resposta, 'celula-editavel celula-minha')
        self.assertContains(resposta, 'Você')

    def test_professor_troca_o_horario_pela_grade_e_volta_para_ela(self):
        agendamento = self.criar_agendamento(horario=self.manha_1)
        url_grade = reverse('disponibilidade') + f'?data={self.daqui_5.isoformat()}'
        url_editar = reverse('editar_agendamento', args=[agendamento.pk])
        self.entrar(self.professor)
        resposta = self.client.post(f'{url_editar}?voltar={url_grade}',
                                    self.dados_formulario(horario=self.tarde_1.pk, turma=agendamento.turma.pk))
        self.assertRedirects(resposta, url_grade)
        agendamento.refresh_from_db()
        self.assertEqual(agendamento.horario, self.tarde_1)

    def test_reserva_encerrada_nao_tem_link_de_alterar(self):
        passado = self.criar_agendamento(data=self.hoje - timedelta(days=1), turma='ANTIGA')
        self.entrar(self.admin)
        resposta = self.client.get(reverse('disponibilidade'), {'data': passado.data.isoformat()})
        self.assertContains(resposta, 'ANTIGA')
        self.assertNotContains(resposta, reverse('editar_agendamento', args=[passado.pk]))

    def test_filtro_por_ambiente_mostra_uma_coluna(self):
        self.criar_agendamento(ambiente=self.sala, turma='TURMA-SALA9')
        self.criar_agendamento(ambiente=self.lab, turma='TURMA-LAB9')
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('disponibilidade'),
                                   {'data': self.daqui_5.isoformat(), 'ambiente': self.sala.pk})
        self.assertEqual(resposta.context['ambientes'], [self.sala])
        grade = resposta.content.decode().split('<table')[1].split('</table>')[0]
        self.assertIn('TURMA-SALA9', grade)
        self.assertNotIn('TURMA-LAB9', grade)  # fora da grade (a lista de turmas da nova reserva pode ter o nome)
        self.assertContains(resposta, 'disponibilidade-um')
        # As setas de dia mantêm o ambiente escolhido
        self.assertContains(resposta, f'ambiente={self.sala.pk}')

    def test_filtro_de_ambiente_invalido_mostra_todos(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'ambiente': 'xyz'})
        self.assertGreater(len(resposta.context['ambientes']), 1)
        self.assertIsNone(resposta.context['ambiente_escolhido'])

    def test_data_invalida_cai_para_hoje(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': '2026-13-45'})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.context['data'], self.hoje)

    def test_sem_permissao_nao_ve_link_de_reserva(self):
        self.entrar(self.sem_permissao)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertNotContains(resposta, 'novo=1')

    def test_api_horarios_ocupados(self):
        agendamento = self.criar_agendamento()
        self.entrar(self.professor)
        url = reverse('api_horarios_ocupados')
        params = {'data': self.daqui_5.isoformat(), 'ambiente': self.lab.pk}
        self.assertEqual(self.client.get(url, params).json(),
                         {'ocupados': [self.manha_1.pk], 'motivos': {str(self.manha_1.pk): 'sua reserva'}})
        self.assertEqual(self.client.get(url, {**params, 'ignorar': agendamento.pk}).json(), {'ocupados': [], 'motivos': {}})
        self.assertEqual(self.client.get(url, {'data': 'x'}).json(), {'ocupados': []})


class ModalNovaReservaTest(BaseTestCase):
    def test_nova_reserva_comeca_no_dia_de_hoje(self):
        from ..dias import proximo_dia_aberto
        inicio = proximo_dia_aberto(self.hoje)  # hoje, ou segunda se hoje for domingo
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertEqual(resposta.context['form']['data'].value(), inicio)
        self.assertContains(resposta, f'value="{inicio.isoformat()}"')


    def test_setas_de_dia_ao_lado_da_data(self):
        """14/12/2026: ‹ › dos dois lados da data (o JavaScript mostra; sem ele fica só o campo)"""
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, 'data-dia-seta="-1" aria-label="Dia anterior"')
        self.assertContains(resposta, 'data-dia-seta="1" aria-label="Próximo dia"')

    def test_professor_nao_ve_o_campo_professor_na_nova_reserva(self):
        """14/12/2026: a reserva nova é sempre de quem marca; o campo "Professor" só aparece editando a de outra pessoa"""
        self.entrar(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), 'aria-label="Professor"')
        propria = self.criar_agendamento()
        self.assertNotContains(self.client.get(reverse('editar_agendamento', args=[propria.pk])), 'aria-label="Professor"')
        self.entrar(self.coordenador)
        self.assertNotContains(self.client.get(reverse('home')), 'aria-label="Professor"')
        resposta = self.client.get(reverse('editar_agendamento', args=[propria.pk]))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'aria-label="Professor"')

    def test_observacao_recolhida_na_nova_e_aberta_quando_ja_tem_texto(self):
        """14/12/2026: a observação vem recolhida em "+ Adicionar observação"; com texto, já aberta"""
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('home')), '<details class="observacao-recolhida campo-largo" data-observacao-recolhida>')
        com_texto = self.criar_agendamento(observacao='Preciso do projetor')
        self.assertContains(self.client.get(reverse('editar_agendamento', args=[com_texto.pk])),
                            '<details class="observacao-recolhida campo-largo" data-observacao-recolhida open>')

    def test_data_do_endereco_fora_do_limite_abre_no_dia_permitido(self):
        """16/12/2026: ?data= além do limite (ou no passado) não abre a janela calada numa data que vai dar erro"""
        from datetime import timedelta
        from ..dias import data_sugerida_para_reservar
        self.entrar(self.professor)
        longe = self.hoje + timedelta(days=200)
        resposta = self.client.get(reverse('home'), {'novo': '1', 'data': longe.isoformat()})
        form = resposta.context['form']
        from ..dias import esta_fechado
        aberta = form['data'].value()
        self.assertLessEqual(aberta, form.limite_data)
        self.assertGreater(aberta, form.limite_data - timedelta(days=7))
        self.assertFalse(esta_fechado(aberta))  # nunca num domingo ou feriado
        self.assertContains(resposta, 'o último dia de aula permitido')
        passado = self.hoje - timedelta(days=3)
        resposta = self.client.get(reverse('home'), {'novo': '1', 'data': passado.isoformat()})
        self.assertEqual(resposta.context['form']['data'].value(), data_sugerida_para_reservar())
        self.assertContains(resposta, 'já passou')
        # Dentro do limite, a data do endereço continua valendo, sem aviso
        perto = self.hoje + timedelta(days=5)
        resposta = self.client.get(reverse('home'), {'novo': '1', 'data': perto.isoformat()})
        self.assertEqual(resposta.context['form']['data'].value(), perto)
        self.assertNotContains(resposta, 'o último dia de aula permitido')

class ResumoDaAgendaTest(BaseTestCase):
    def test_totais_do_resumo_em_uma_consulta(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.criar_agendamento(data=self.hoje, horario=self.noite_1)
        self.criar_agendamento(data=self.amanha)
        self.criar_agendamento(data=self.hoje + timedelta(days=20))
        self.criar_agendamento(data=self.hoje - timedelta(days=3))  # passado não conta
        self.entrar(self.professor)
        with CaptureQueriesContext(connection) as consultas:
            resposta = self.client.get(reverse('home'))
        # A reserva de hoje à noite só conta enquanto não terminou
        hoje_conta = 1 if Agendamento.objects.futuros().filter(data=self.hoje).exists() else 0
        self.assertEqual(resposta.context['total_futuros'], 2 + hoje_conta)
        self.assertEqual(resposta.context['total_hoje'], hoje_conta)
        self.assertEqual(resposta.context['total_semana'], 1 + hoje_conta)
        # Uma contagem para os números do resumo e uma para o uso do mês (a lista já vem pronta);
        # a das turmas mais usadas, da janela de nova reserva, é outra coisa
        contagens = [c['sql'] for c in consultas.captured_queries
                     if 'COUNT(' in c['sql'].upper() and 'turma_id' not in c['sql']]
        self.assertEqual(len(contagens), 2)


class ReservaPelaDisponibilidadeTest(BaseTestCase):
    def url(self):
        return reverse('disponibilidade') + f'?data={self.daqui_5.isoformat()}&ambiente={self.sala.pk}'

    def test_grade_traz_a_janela_de_reserva_e_os_dados_do_livre(self):
        self.entrar(self.professor)
        resposta = self.client.get(self.url())
        self.assertContains(resposta, 'id="modal-novo"')
        self.assertContains(resposta, f'action="{self.url().replace("&", "&amp;")}"')
        self.assertContains(resposta, f'data-reservar data-data="{self.daqui_5.isoformat()}" data-ambiente="{self.sala.pk}"')
        self.assertFalse(resposta.context['abrir_modal'])

    def test_salvar_volta_para_a_mesma_grade(self):
        self.entrar(self.professor)
        resposta = self.client.post(self.url(), self.dados_formulario(ambiente=self.sala.pk), follow=True)
        self.assertRedirects(resposta, self.url())
        self.assertContains(resposta, 'Reserva criada com sucesso')
        self.assertTrue(Agendamento.objects.filter(aula='Robótica', ambiente=self.sala).exists())

    def test_erro_reabre_a_janela_na_propria_grade(self):
        self.criar_agendamento(ambiente=self.sala, horario=self.manha_2, usuario=self.outro_professor)
        self.entrar(self.professor)
        resposta = self.client.post(self.url(), self.dados_formulario(ambiente=self.sala.pk))
        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, 'agendamentos/disponibilidade.html')
        self.assertTrue(resposta.context['abrir_modal'])
        self.assertContains(resposta, 'modal aberto')

    def test_sem_permissao_nao_tem_janela_nem_cria(self):
        self.entrar(self.sem_permissao)
        self.assertNotContains(self.client.get(self.url()), 'id="modal-novo"')
        self.client.post(self.url(), self.dados_formulario(ambiente=self.sala.pk))
        self.assertFalse(Agendamento.objects.filter(aula='Robótica').exists())


class ConsultasDoFormularioTest(BaseTestCase):
    def test_cada_lista_do_formulario_e_buscada_uma_vez(self):
        import collections
        import re
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        self.entrar(self.professor)
        for url in (reverse('home'), reverse('disponibilidade')):
            with CaptureQueriesContext(connection) as consultas:
                self.client.get(url)
            tabelas = collections.Counter(
                m.group(1) for c in consultas.captured_queries
                if (m := re.search(r'FROM "(agendamentos_horario|agendamentos_turma)"', c['sql']))
            )
            self.assertLessEqual(tabelas['agendamentos_turma'], 1, url)
            self.assertLessEqual(tabelas['agendamentos_horario'], 2, url)  # a grade da disponibilidade usa a sua


class NomesDasPaginasTest(BaseTestCase):
    def test_reservas_e_agenda_no_menu_e_nos_titulos(self):
        self.entrar(self.professor)
        reservas = self.client.get(reverse('home'))
        self.assertContains(reservas, '<title>Início · Agenda FESFX</title>', html=False)
        self.assertContains(reservas, f'<h1>Olá, {self.professor.first_name or self.professor.email.split("@")[0]}! Bom dia.</h1>')
        self.assertContains(reservas, 'Minhas próximas reservas')
        self.assertContains(reservas, '>Início</a>')
        self.assertContains(reservas, '>Reservas</a>')
        lista = self.client.get(reverse('reservas'))
        self.assertContains(lista, '<title>Reservas · Agenda FESFX</title>', html=False)
        self.assertContains(lista, '<h1>Reservas</h1>')
        self.assertContains(reservas, '>Agenda</a>')
        self.assertNotContains(reservas, '>Disponibilidade</a>')
        agenda = self.client.get(reverse('disponibilidade'))
        self.assertContains(agenda, '<h1>Agenda</h1>')


class PaginaDePrivacidadeTest(BaseTestCase):
    """09/12/2026: página de privacidade (LGPD), sem login, com os números da configuração"""

    def test_sem_login_e_com_o_que_e_guardado(self):
        from ..models import EventoSeguranca
        resposta = self.client.get(reverse('privacidade'))
        self.assertEqual(resposta.status_code, 200)
        html = resposta.content.decode()
        self.assertIn('Privacidade e uso dos dados', html)
        self.assertIn('LGPD', html)
        self.assertIn('Fundação Educacional São Francisco Xavier', html)
        self.assertIn(f'{EventoSeguranca.DIAS_GUARDADOS} dias', html)
        self.assertIn('Seus direitos', html)

    def test_link_embaixo_do_cartao_no_login_e_no_cadastro(self):
        for nome in ('login', 'registrar'):
            html = self.client.get(reverse(nome)).content.decode()
            embaixo = html.split('<div class="acesso-links">', 1)[1].split('</div>', 1)[0]
            self.assertIn(f'href="{reverse("privacidade")}"', embaixo)

    def test_pagina_em_texto_simples_sem_cartoes(self):
        html = self.client.get(reverse('privacidade')).content.decode()
        conteudo = html.split('id="conteudo"', 1)[1].split('</main>', 1)[0]
        self.assertNotIn('cartao', conteudo)

    def test_links_no_login_no_cadastro_e_no_rodape(self):
        link = f'href="{reverse("privacidade")}"'
        self.assertIn(link, self.client.get(reverse('login')).content.decode())
        self.assertIn(link, self.client.get(reverse('registrar')).content.decode())
        self.entrar(self.professor)
        self.assertIn(link, self.client.get(reverse('home')).content.decode())
