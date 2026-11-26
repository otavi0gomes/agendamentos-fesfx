from django.db.models import ProtectedError
from django.urls import reverse

from ..forms import AgendamentoForm
from ..models import Agendamento, Segmento, Turma
from .base import BaseTestCase


class TurmaESegmentoTest(BaseTestCase):
    def test_migracao_cria_segmentos_e_a_lista_de_turmas(self):
        self.assertEqual(list(Segmento.objects.values_list('nome', flat=True)), ['EF I', 'EF II', 'EM', 'Outros'])
        ativas = Turma.objects.filter(ativo=True)
        self.assertEqual(ativas.exclude(nome='2B').count(), 56)  # 2B é criada pelos testes
        self.assertEqual(Turma.objects.get(nome='10').segmento, self.ef1)
        self.assertEqual(Turma.objects.get(nome='54').segmento, self.ef1)
        self.assertEqual(Turma.objects.get(nome='60').segmento, self.ef2)
        self.assertEqual(Turma.objects.get(nome='94').segmento, self.ef2)
        self.assertEqual(Turma.objects.get(nome='100').segmento, self.em)
        self.assertEqual(Turma.objects.get(nome='303').segmento, self.em)
        for nome in ('INTEGRAL', 'OUTROS', 'INFANTIL', 'SINTESE'):
            self.assertEqual(Turma.objects.get(nome=nome).segmento.codigo, 'OUTROS')
        # As da lista inicial da 0015 ficam desativadas (as reservas delas continuam)
        self.assertFalse(Turma.objects.get(nome='7º A').ativo)

    def test_segmento_da_reserva_vem_da_turma(self):
        self.entrar(self.professor)
        self.client.post(reverse('home'), self.dados_formulario())
        reserva = Agendamento.objects.get(aula='Robótica')
        self.assertEqual(reserva.turma, self.turma_ef2)
        self.assertEqual(reserva.segmento, self.ef2)
        self.assertEqual(reserva.get_segmento_display(), 'EF II')

    def test_formulario_sem_campo_segmento_e_com_turma_obrigatoria(self):
        form = AgendamentoForm(data=self.dados_formulario(turma=''), usuario=self.professor)
        self.assertNotIn('segmento', form.fields)
        self.assertFalse(form.is_valid())
        self.assertIn('turma', form.errors)

    def test_turmas_agrupadas_por_segmento(self):
        grupos = AgendamentoForm(usuario=self.professor).turmas_por_segmento()
        self.assertEqual([g['nome'] for g in grupos], ['EF I', 'EF II', 'EM', 'Outros'])
        self.assertIn({'id': self.turma_ef2.pk, 'rotulo': '2B'}, grupos[1]['turmas'])

    def test_turma_inativa_some_da_nova_reserva_mas_fica_na_edicao(self):
        antiga = Turma.objects.create(nome='Turma 2019', segmento=self.ef1, ativo=False)
        reserva = self.criar_agendamento(turma=antiga)
        nova = AgendamentoForm(usuario=self.professor)
        self.assertNotIn(antiga, nova.fields['turma'].queryset)
        self.assertFalse(AgendamentoForm(data=self.dados_formulario(turma=antiga.pk), usuario=self.professor).is_valid())
        edicao = AgendamentoForm(instance=reserva, usuario=self.professor)
        self.assertIn(antiga, edicao.fields['turma'].queryset)

    def test_turma_com_reservas_nao_pode_ser_excluida(self):
        turma = Turma.objects.create(nome='9º Z', segmento=self.ef2)
        self.criar_agendamento(turma=turma)
        with self.assertRaises(ProtectedError):
            turma.delete()

    def test_busca_pelo_segmento(self):
        self.criar_agendamento(turma=self.turma('1º EM A'), aula='Química')
        self.criar_agendamento(horario=self.manha_2, aula='Leitura')
        self.entrar(self.professor)
        resposta = self.client.get(reverse('reservas'), {'busca': 'EM', 'filtrar': '1'})
        aulas = [a.aula for a in resposta.context['agendamentos']]
        self.assertIn('Química', aulas)
        self.assertNotIn('Leitura', aulas)

    def test_relatorio_por_turma_usa_o_nome(self):
        self.criar_agendamento(turma=self.turma_ef2)
        self.entrar(self.professor)
        resposta = self.client.get(reverse('relatorios'))
        self.assertEqual(resposta.context['por_turma'][0]['turma__nome'], '2B')
        self.assertContains(resposta, '<span>2B</span>')
