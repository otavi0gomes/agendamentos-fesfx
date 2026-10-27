"""Professor ligado a segmentos: na reserva, só as turmas desses segmentos"""
from django.urls import reverse

from ..forms import AgendamentoForm
from ..models import Agendamento, PerfilUsuario
from .base import BaseTestCase


class SegmentosDoProfessorTests(BaseTestCase):
    def setUp(self):
        self.turma_ef1 = self.turma('1A')  # EF I
        # turma_ef2 (2B) é do EF II

    def ligar(self, usuario, *segmentos):
        perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
        perfil.segmentos.set(segmentos)

    def turmas_no_formulario(self, usuario, **kwargs):
        return set(AgendamentoForm(usuario=usuario, **kwargs).fields['turma'].queryset.values_list('pk', flat=True))

    def test_sem_segmento_ve_todas(self):
        turmas = self.turmas_no_formulario(self.professor)
        self.assertTrue({self.turma_ef1.pk, self.turma_ef2.pk} <= turmas)

    def test_ligado_ao_ef2_ve_so_as_turmas_dele(self):
        self.ligar(self.professor, self.ef2)
        turmas = self.turmas_no_formulario(self.professor)
        self.assertIn(self.turma_ef2.pk, turmas)
        self.assertNotIn(self.turma_ef1.pk, turmas)

    def test_varios_segmentos(self):
        self.ligar(self.professor, self.ef1, self.ef2)
        self.assertTrue({self.turma_ef1.pk, self.turma_ef2.pk} <= self.turmas_no_formulario(self.professor))

    def test_nao_grava_turma_de_outro_segmento(self):
        self.ligar(self.professor, self.ef2)
        self.entrar(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario(turma=self.turma_ef1.pk))
        self.assertFalse(Agendamento.objects.exists())
        self.assertContains(resposta, 'não é dos segmentos ligados à sua conta')
        self.client.post(reverse('home'), self.dados_formulario())
        self.assertEqual(Agendamento.objects.get().turma, self.turma_ef2)

    def test_edicao_mantem_a_turma_que_ja_tinha(self):
        reserva = self.criar_agendamento(turma=self.turma_ef1)
        self.ligar(self.professor, self.ef2)
        turmas = self.turmas_no_formulario(self.professor, instance=reserva)
        self.assertIn(self.turma_ef1.pk, turmas)
        self.assertIn(self.turma_ef2.pk, turmas)

    def test_administrador_ve_todas(self):
        self.ligar(self.admin, self.ef2)
        self.assertIn(self.turma_ef1.pk, self.turmas_no_formulario(self.admin))

    def test_coordenacao_tambem_e_filtrada(self):
        self.ligar(self.coordenador, self.ef1)
        self.assertNotIn(self.turma_ef2.pk, self.turmas_no_formulario(self.coordenador))

    def test_tela_usuarios_salva_e_mostra_os_segmentos(self):
        self.entrar(self.admin)
        self.client.post(reverse('editar_usuario', args=[self.professor.pk]), {
            'nome': 'Ana Souza', 'email': self.professor.email, 'papel': 'professor',
            'segmentos': [self.ef1.pk, self.em.pk]})
        perfil = PerfilUsuario.objects.get(usuario=self.professor)
        self.assertEqual(set(perfil.segmentos.all()), {self.ef1, self.em})
        resposta = self.client.get(reverse('editar_usuario', args=[self.professor.pk]))
        self.assertEqual(set(resposta.context['form'].fields['segmentos'].initial), {self.ef1.pk, self.em.pk})
        self.assertContains(self.client.get(reverse('lista_usuarios')), f'na reserva">{self.em.nome}</span>')
        # Desmarcar tudo volta a ver todas as turmas
        self.client.post(reverse('editar_usuario', args=[self.professor.pk]), {
            'nome': 'Ana Souza', 'email': self.professor.email, 'papel': 'professor'})
        self.assertFalse(perfil.segmentos.exists())
