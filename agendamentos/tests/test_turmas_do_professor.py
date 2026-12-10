"""Professor ligado às turmas dele: na reserva, só essas turmas (liga pela tela Usuários ou pela tela da turma)"""
from django.urls import reverse

from ..forms import AgendamentoForm
from ..models import Agendamento, PerfilUsuario, Turma
from .base import BaseTestCase


class TurmasDoProfessorTests(BaseTestCase):
    def setUp(self):
        self.turma_1a = self.turma('1A')          # EF I
        self.turma_1b = self.turma('1B')          # EF I
        # turma_ef2 (2B) é do EF II

    def ligar(self, usuario, *turmas):
        perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
        perfil.turmas.set(turmas)
        return perfil

    def turmas_no_formulario(self, usuario, **kwargs):
        return set(AgendamentoForm(usuario=usuario, **kwargs).fields['turma'].queryset.values_list('pk', flat=True))

    def test_sem_turma_ligada_ve_todas(self):
        self.assertTrue({self.turma_1a.pk, self.turma_ef2.pk} <= self.turmas_no_formulario(self.professor))

    def test_ve_so_as_turmas_ligadas(self):
        self.ligar(self.professor, self.turma_1a, self.turma_ef2)
        self.assertEqual(self.turmas_no_formulario(self.professor), {self.turma_1a.pk, self.turma_ef2.pk})

    def test_nao_grava_turma_que_nao_e_dele(self):
        self.ligar(self.professor, self.turma_ef2)
        self.entrar(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario(turma=self.turma_1a.pk))
        self.assertFalse(Agendamento.objects.exists())
        self.assertContains(resposta, 'não está ligada à sua conta')
        self.client.post(reverse('home'), self.dados_formulario())
        self.assertEqual(Agendamento.objects.get().turma, self.turma_ef2)

    def test_edicao_mantem_a_turma_que_ja_tinha(self):
        reserva = self.criar_agendamento(turma=self.turma_1b)
        self.ligar(self.professor, self.turma_ef2)
        self.assertEqual(self.turmas_no_formulario(self.professor, instance=reserva), {self.turma_1b.pk, self.turma_ef2.pk})

    def test_administrador_ve_todas(self):
        self.ligar(self.admin, self.turma_ef2)
        self.assertIn(self.turma_1a.pk, self.turmas_no_formulario(self.admin))

    def test_coordenacao_tambem_e_filtrada(self):
        self.ligar(self.coordenador, self.turma_1a)
        self.assertEqual(self.turmas_no_formulario(self.coordenador), {self.turma_1a.pk})

    def test_turmas_ligadas_desativadas_ou_de_ano_passado_nao_trancam(self):
        antiga = Turma.objects.create(nome='9Z', segmento=self.ef2, ano=self.hoje.year - 1)
        self.ligar(self.professor, antiga)
        self.assertIn(self.turma_1a.pk, self.turmas_no_formulario(self.professor))

    def test_tela_usuarios_liga_as_turmas(self):
        self.entrar(self.admin)
        endereco = reverse('editar_usuario', args=[self.professor.pk])
        self.assertContains(self.client.get(endereco), 'data-marcar-grupo')
        self.client.post(endereco, {'nome': 'Ana Souza', 'email': self.professor.email, 'papel': 'professor',
                                    'turmas': [self.turma_1a.pk, self.turma_ef2.pk]})
        perfil = PerfilUsuario.objects.get(usuario=self.professor)
        self.assertEqual(set(perfil.turmas.all()), {self.turma_1a, self.turma_ef2})
        resposta = self.client.get(endereco)
        self.assertContains(resposta, f'name="turmas" value="{self.turma_1a.pk}" checked')
        self.assertContains(self.client.get(reverse('lista_usuarios')), '2 turmas</span>')
        # Desmarcar tudo volta a ver todas
        self.client.post(endereco, {'nome': 'Ana Souza', 'email': self.professor.email, 'papel': 'professor'})
        self.assertFalse(perfil.turmas.exists())

    def test_tela_da_turma_liga_os_professores(self):
        self.entrar(self.admin)
        endereco = reverse('editar_turma', args=[self.turma_1a.pk])
        resposta = self.client.get(endereco)
        self.assertContains(resposta, 'Professores da turma')
        self.assertNotContains(resposta, f'value="{self.admin.pk}"')  # administrador não entra na lista
        self.client.post(endereco, {'nome': '1A', 'segmento': self.ef1.pk, 'ano': self.turma_1a.ano, 'ativo': 'on',
                                    'professores': [self.professor.pk, self.outro_professor.pk]})
        self.assertEqual(set(self.turma_1a.perfis.values_list('usuario_id', flat=True)),
                         {self.professor.pk, self.outro_professor.pk})
        self.assertEqual(self.turmas_no_formulario(self.outro_professor), {self.turma_1a.pk})
        # O mesmo vínculo aparece na tela Usuários
        resposta = self.client.get(reverse('editar_usuario', args=[self.professor.pk]))
        self.assertContains(resposta, f'name="turmas" value="{self.turma_1a.pk}" checked')

    def test_copiar_turmas_leva_os_professores(self):
        self.ligar(self.professor, self.turma_1a)
        self.entrar(self.admin)
        self.client.post(reverse('copiar_turmas'), {'ano': self.turma_1a.ano})
        nova = Turma.objects.get(nome='1A', ano=self.turma_1a.ano + 1)
        self.assertEqual(list(nova.perfis.values_list('usuario_id', flat=True)), [self.professor.pk])


class EmNomeDoProfessorTests(BaseTestCase):
    """10/12/2026: o administrador reservando em nome de um professor ligado a turmas só usa as turmas dele"""

    def setUp(self):
        self.turma_1a = self.turma('1A')
        perfil, _ = PerfilUsuario.objects.get_or_create(usuario=self.professor)
        perfil.turmas.set([self.turma_ef2])

    def test_formulario_leva_as_turmas_de_cada_professor(self):
        form = AgendamentoForm(usuario=self.admin)
        mapa = form.turmas_dos_professores()
        self.assertEqual(mapa[str(self.professor.pk)], [self.turma_ef2.pk])
        self.assertNotIn(str(self.outro_professor.pk), mapa)  # sem turma ligada: vê todas
        self.assertEqual(AgendamentoForm(usuario=self.professor).turmas_dos_professores(), {})
        self.entrar(self.admin)
        self.assertContains(self.client.get(reverse('home')), 'id="prof-turmas-dados"')

    def test_nao_grava_turma_de_fora_em_nome_do_professor(self):
        self.entrar(self.admin)
        resposta = self.client.post(reverse('home'), self.dados_formulario(turma=self.turma_1a.pk, para=self.professor.pk))
        self.assertFalse(Agendamento.objects.exists())
        self.assertContains(resposta, 'não está entre as turmas de')
        self.client.post(reverse('home'), self.dados_formulario(turma=self.turma_ef2.pk, para=self.professor.pk))
        self.assertEqual(Agendamento.objects.get().usuario, self.professor)

    def test_professor_sem_turma_ligada_e_o_proprio_administrador_usam_todas(self):
        self.entrar(self.admin)
        self.client.post(reverse('home'), self.dados_formulario(turma=self.turma_1a.pk, para=self.outro_professor.pk))
        self.client.post(reverse('home'), self.dados_formulario(turma=self.turma_1a.pk, para=self.admin.pk,
                                                                horario=self.manha_1.pk))
        self.assertEqual(Agendamento.objects.count(), 2)

    def test_na_agenda_classica_tambem(self):
        self.entrar(self.admin)
        dados = {'data': self.daqui_5.isoformat(), 'ambiente': self.lab.pk, 'horario': self.manha_2.pk,
                 'turma': self.turma_1a.pk, 'aula': 'Robótica', 'para': self.professor.pk}
        resposta = self.client.post(reverse('reserva_rapida'), dados, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('não está entre as turmas de', resposta.json()['erro'])
        classica = self.client.get(reverse('disponibilidade'), {'visao': 'classica', 'ambiente': self.lab.pk,
                                                                'data': self.daqui_5.isoformat()})
        professor = [p for p in classica.context['professores_classica'] if p['id'] == self.professor.pk][0]
        self.assertEqual(professor['turmas'], [self.turma_ef2.pk])

    def test_alteracao_sem_trocar_turma_nem_dono_continua_valendo(self):
        reserva = self.criar_agendamento(turma=self.turma_1a, data=self.daqui_5)
        self.entrar(self.admin)
        resposta = self.client.post(reverse('edicao_rapida', args=[reserva.pk]),
                                    {'turma': self.turma_1a.pk, 'aula': 'Outra'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertTrue(resposta.json()['ok'])
        resposta = self.client.post(reverse('edicao_rapida', args=[reserva.pk]),
                                    {'turma': self.turma('1B').pk, 'aula': 'Outra'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resposta.status_code, 400)
