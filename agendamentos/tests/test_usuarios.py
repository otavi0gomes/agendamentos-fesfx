import json
import re
from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core import mail
from django.urls import reverse

from ..forms_usuarios import ADMINISTRADOR, COORDENACAO, PENDENTE, PROFESSOR, papel_de
from ..models import Agendamento
from .base import SENHA, BaseTestCase


class AcessoTelaUsuariosTest(BaseTestCase):
    URLS = ('lista_usuarios', 'novo_usuario', 'lista_grupos', 'novo_grupo', 'baixar_backup')

    def test_so_superusuario(self):
        for usuario in (self.professor, self.coordenador, self.sem_permissao):
            self.entrar(usuario)
            for nome in self.URLS:
                self.assertEqual(self.client.get(reverse(nome)).status_code, 403, (usuario, nome))
        self.entrar(self.admin)
        for nome in self.URLS:
            # O backup não baixa por link: volta para a aba, onde o administrador confirma a senha
            esperado = 302 if nome == 'baixar_backup' else 200
            self.assertEqual(self.client.get(reverse(nome)).status_code, esperado, nome)

    def test_pagina_403_tem_o_visual_do_sistema(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('lista_usuarios'))
        self.assertContains(resposta, 'Só a Tecnologia Educacional pode gerenciar usuários', status_code=403)
        self.assertContains(resposta, 'css/01-base.css', status_code=403)


class GestaoUsuariosTest(BaseTestCase):
    def setUp(self):
        self.entrar(self.admin)

    def test_lista_filtra_pendentes(self):
        resposta = self.client.get(reverse('lista_usuarios'), {'filtro': 'pendentes'})
        emails = [linha['usuario'].email for linha in resposta.context['linhas']]
        self.assertEqual(emails, ['aluno@example.com'])
        self.assertEqual(resposta.context['total_pendentes'], 1)

    def test_busca_sem_acento(self):
        self.professor.first_name = 'Ângela'
        self.professor.save()
        resposta = self.client.get(reverse('lista_usuarios'), {'busca': 'angela'})
        self.assertEqual([linha['usuario'] for linha in resposta.context['linhas']], [self.professor])

    def test_criar_usuario_envia_link_de_senha(self):
        resposta = self.client.post(reverse('novo_usuario'), {
            'nome': 'Joana Lima', 'email': 'Joana@Escola.com', 'papel': COORDENACAO,
        })
        self.assertRedirects(resposta, reverse('lista_usuarios'))
        joana = User.objects.get(email='joana@escola.com')
        self.assertEqual(joana.username, 'joana@escola.com')
        self.assertEqual(papel_de(joana), COORDENACAO)
        self.assertTrue(joana.groups.filter(name='Professores').exists())
        self.assertFalse(joana.has_usable_password())
        self.assertEqual(mail.outbox[-1].to, ['joana@escola.com'])

        # O link permite definir a senha e depois entrar
        link = re.search(r'http://testserver(/senha/nova/\S+)', mail.outbox[-1].body).group(1)
        self.client.post(reverse('logout'))
        url_form = self.client.get(link, follow=True).redirect_chain[-1][0]
        self.client.post(url_form, {'new_password1': 'SenhaDaJoana#26', 'new_password2': 'SenhaDaJoana#26'})
        joana.refresh_from_db()
        self.assertTrue(joana.check_password('SenhaDaJoana#26'))

    def test_email_duplicado_recusado(self):
        resposta = self.client.post(reverse('novo_usuario'), {
            'nome': 'Outra', 'email': 'PROF_A@example.com', 'papel': PROFESSOR,
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('email', resposta.context['form'].errors)

    def test_mudar_papel(self):
        url = reverse('editar_usuario', args=[self.professor.pk])
        for papel in (COORDENACAO, PENDENTE, ADMINISTRADOR, PROFESSOR):
            self.client.post(url, {'nome': 'Ana', 'email': 'prof_a@example.com', 'papel': papel})
            self.professor.refresh_from_db()
            self.assertEqual(papel_de(self.professor), papel)

    def test_outros_grupos(self):
        segmento = Group.objects.create(name='Ensino Médio')
        self.client.post(reverse('editar_usuario', args=[self.professor.pk]), {
            'nome': 'Ana', 'email': 'prof_a@example.com', 'papel': PROFESSOR, 'outros_grupos': [segmento.pk],
        })
        nomes = set(self.professor.groups.values_list('name', flat=True))
        self.assertEqual(nomes, {'Professores', 'Ensino Médio'})

    def test_admin_nao_tira_o_proprio_acesso(self):
        resposta = self.client.post(reverse('editar_usuario', args=[self.admin.pk]), {
            'nome': 'Admin', 'email': 'admin@example.com', 'papel': PROFESSOR,
        })
        self.assertIn('papel', resposta.context['form'].errors)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_superuser)

    def test_liberar_pendente(self):
        self.client.post(reverse('liberar_usuario', args=[self.sem_permissao.pk]))
        self.assertEqual(papel_de(self.sem_permissao), PROFESSOR)

    def test_desativar_mantem_historico_e_pode_liberar_futuras(self):
        passada = self.criar_agendamento(data=self.hoje - timedelta(days=3))
        futura = self.criar_agendamento()
        url = reverse('desativar_usuario', args=[self.professor.pk])
        self.assertContains(self.client.get(url), '1 reserva futura')
        self.client.post(url, {'liberar': '1'})
        self.professor.refresh_from_db()
        self.assertFalse(self.professor.is_active)
        self.assertTrue(Agendamento.objects.filter(pk=passada.pk).exists())
        self.assertFalse(Agendamento.objects.filter(pk=futura.pk).exists())

        self.client.post(reverse('reativar_usuario', args=[self.professor.pk]))
        self.professor.refresh_from_db()
        self.assertTrue(self.professor.is_active)

    def test_nao_desativa_a_si_mesmo(self):
        self.client.post(reverse('desativar_usuario', args=[self.admin.pk]))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_enviar_link_de_senha(self):
        self.client.post(reverse('enviar_link_senha', args=[self.professor.pk]))
        self.assertEqual(mail.outbox[-1].to, ['prof_a@example.com'])
        self.assertIn('/senha/nova/', mail.outbox[-1].body)


class GestaoGruposTest(BaseTestCase):
    def setUp(self):
        self.entrar(self.admin)

    def test_criar_editar_excluir_grupo(self):
        self.client.post(reverse('novo_grupo'), {'name': 'Laboratório', 'membros': [self.professor.pk]})
        grupo = Group.objects.get(name='Laboratório')
        self.assertEqual(list(grupo.user_set.all()), [self.professor])

        self.client.post(reverse('editar_grupo', args=[grupo.pk]), {
            'name': 'Laboratórios', 'membros': [self.professor.pk, self.outro_professor.pk],
        })
        grupo.refresh_from_db()
        self.assertEqual(grupo.name, 'Laboratórios')
        self.assertEqual(grupo.user_set.count(), 2)

        self.client.post(reverse('excluir_grupo', args=[grupo.pk]))
        self.assertFalse(Group.objects.filter(pk=grupo.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.professor.pk).exists())

    def test_grupo_professores_protegido(self):
        url = reverse('editar_grupo', args=[self.grupo_professores.pk])
        self.client.post(url, {'name': 'Outro nome', 'membros': [self.professor.pk]})
        self.grupo_professores.refresh_from_db()
        self.assertEqual(self.grupo_professores.name, 'Professores')
        self.client.post(reverse('excluir_grupo', args=[self.grupo_professores.pk]))
        self.assertTrue(Group.objects.filter(name='Professores').exists())


class BackupTest(BaseTestCase):
    def test_baixar_backup(self):
        self.criar_agendamento()
        self.entrar(self.admin)
        resposta = self.client.post(reverse('baixar_backup'), {'senha': SENHA})
        self.assertIn('attachment', resposta['Content-Disposition'])
        dados = json.loads(resposta.content)
        modelos = {item['model'] for item in dados}
        self.assertTrue({'auth.user', 'agendamentos.agendamento', 'agendamentos.ambiente'} <= modelos)

    def test_backup_leva_as_salas_e_os_chamados(self):
        """16/12/2026: o arquivo baixado deixava de fora as salas de aula e os chamados"""
        from ..models import Chamado, HistoricoChamado, SalaDeAula
        sala = SalaDeAula.objects.create(nome='Sala QA', codigo='qa123456')
        chamado = Chamado.objects.create(sala=sala, tipo='projetor', descricao='Não liga', professor='Paula')
        HistoricoChamado.objects.create(chamado=chamado, texto='Aberto')
        self.entrar(self.admin)
        dados = json.loads(self.client.post(reverse('baixar_backup'), {'senha': SENHA}).content)
        modelos = [item['model'] for item in dados]
        for modelo in ('agendamentos.saladeaula', 'agendamentos.chamado', 'agendamentos.historicochamado'):
            self.assertIn(modelo, modelos)
        # Na ordem em que o loaddata precisa gravar
        self.assertLess(modelos.index('agendamentos.saladeaula'), modelos.index('agendamentos.chamado'))
        self.assertLess(modelos.index('agendamentos.chamado'), modelos.index('agendamentos.historicochamado'))
        # E restaura: apagados a sala e o chamado, o loaddata do arquivo traz os dois de volta
        import os
        import tempfile
        from django.core.management import call_command
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as arquivo:
            json.dump(dados, arquivo)
        try:
            Chamado.objects.all().delete()
            SalaDeAula.objects.all().delete()
            call_command('loaddata', arquivo.name, verbosity=0)
        finally:
            os.remove(arquivo.name)
        self.assertTrue(Chamado.objects.filter(pk=chamado.pk, sala__codigo='qa123456').exists())
        self.assertEqual(HistoricoChamado.objects.filter(chamado_id=chamado.pk).count(), 1)


class HistoricoPreservadoTest(BaseTestCase):
    def test_excluir_conta_mantem_reservas(self):
        reserva = self.criar_agendamento(data=self.hoje - timedelta(days=2))
        self.professor.delete()
        reserva.refresh_from_db()
        self.assertIsNone(reserva.usuario)
        self.assertEqual(reserva.professor, 'Ana')


class FormularioDePapelTest(BaseTestCase):
    def test_papel_aparece_como_opcoes_de_marcar(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('novo_usuario'))
        self.assertContains(resposta, 'type="radio"', count=4)
        self.assertNotContains(resposta, '<option value="pendente"')


class PermissoesEmPortuguesTest(BaseTestCase):
    def test_nomes_das_permissoes_em_portugues(self):
        from django.contrib.auth.models import Permission
        nomes = set(Permission.objects.filter(content_type__app_label='agendamentos').values_list('name', flat=True))
        for nome in ('Pode adicionar agendamento', 'Pode alterar horário', 'Pode excluir turma', 'Pode ver segmento'):
            self.assertIn(nome, nomes)
        self.assertFalse([n for n in nomes if n.startswith('Can ')])
        # As do Django também: "Pode adicionar usuário", "Pode ver grupo"
        self.assertTrue(Permission.objects.filter(codename='add_user', name='Pode adicionar usuário').exists())
        self.assertTrue(Permission.objects.filter(codename='view_group', name='Pode ver grupo').exists())

    def test_tela_de_grupo_mostra_as_permissoes_em_portugues(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('novo_grupo'))
        self.assertContains(resposta, 'Pode alterar agendamento')
        self.assertNotContains(resposta, 'Can add')


class SecaoTurmasDoAdministradorTests(BaseTestCase):
    """Editar usuário: a seção Turmas fica escondida com o papel Administrador"""

    def html(self, usuario):
        self.entrar(self.admin)
        return self.client.get(reverse('editar_usuario', args=[usuario.pk])).content.decode()

    def test_escondida_para_administrador(self):
        self.assertRegex(self.html(self.admin), r'data-secao-turmas\s+hidden')

    def test_visivel_para_professor_e_coordenacao(self):
        for usuario in (self.professor, self.coordenador):
            html = self.html(usuario)
            self.assertIn('data-secao-turmas', html)
            self.assertNotRegex(html, r'data-secao-turmas\s+hidden')

    def test_a_tela_carrega_o_script_que_mostra_ao_trocar_o_papel(self):
        self.assertIn('js/usuarios.js', self.html(self.professor))
