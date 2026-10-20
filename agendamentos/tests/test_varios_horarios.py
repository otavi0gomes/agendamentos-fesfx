from datetime import timedelta

from django.urls import reverse

from ..forms import AgendamentoForm
from ..models import Agendamento
from .base import BaseTestCase


class VariosHorariosTest(BaseTestCase):
    """Botão "+ Adicionar horário": várias reservas no mesmo dia e ambiente de uma vez"""

    def setUp(self):
        self.entrar(self.professor)

    def payload(self, extras, **campos):
        dados = self.dados_formulario(**campos)
        dados['horarios_extras'] = [h.pk for h in extras]
        return dados

    def criadas(self):
        return Agendamento.objects.filter(aula='Robótica').order_by('horario__inicio')

    def test_professor_cria_varios_horarios(self):
        resposta = self.client.post(reverse('home'), self.payload([self.manha_3, self.manha_1]))
        self.assertRedirects(resposta, reverse('home'))
        self.assertEqual([a.horario for a in self.criadas()], [self.manha_1, self.manha_2, self.manha_3])
        series = set(self.criadas().values_list('serie', flat=True))
        self.assertEqual(len(series), 1)
        self.assertIsNotNone(series.pop())
        self.assertTrue(all(a.recorrencia == 'NENHUMA' for a in self.criadas()))

    def test_horario_repetido_e_ignorado(self):
        self.client.post(reverse('home'), self.payload([self.manha_2, self.manha_3, self.manha_3]))
        self.assertEqual(self.criadas().count(), 2)

    def test_horarios_de_turnos_diferentes_no_mesmo_dia(self):
        # Manhã e tarde na mesma reserva: cada uma fica no turno do seu horário
        self.client.post(reverse('home'), self.payload([self.tarde_1]))
        self.assertEqual(sorted(a.turno for a in self.criadas()), ['MATUTINO', 'VESPERTINO'])

    def test_conflito_lista_horario_e_permite_pular(self):
        self.criar_agendamento(horario=self.manha_3, usuario=self.outro_professor)
        resposta = self.client.post(reverse('home'), self.payload([self.manha_3]))
        self.assertEqual(resposta.context['conflitos'], [(self.daqui_5, self.manha_3)])
        self.assertTrue(resposta.context['pode_pular_conflitos'])
        self.assertContains(resposta, 'às 08:40')
        self.assertFalse(self.criadas().exists())
        # O formulário reabre lembrando o horário adicional escolhido
        self.assertEqual(resposta.context['form'].extras_enviados(), [self.manha_3.pk])

        self.client.post(reverse('home'), self.payload([self.manha_3], ignorar_conflitos='on'))
        self.assertEqual([a.horario for a in self.criadas()], [self.manha_2])

    def test_superusuario_combina_varios_horarios_com_recorrencia(self):
        self.entrar(self.admin)
        self.client.post(reverse('home'), self.payload([self.manha_3], recorrencia='SEMANAL', quantidade='2'))
        pares = list(self.criadas().order_by('data', 'horario__inicio').values_list('data', 'horario'))
        segunda = self.daqui_5 + timedelta(days=7)
        self.assertEqual(pares, [
            (self.daqui_5, self.manha_2.pk), (self.daqui_5, self.manha_3.pk),
            (segunda, self.manha_2.pk), (segunda, self.manha_3.pk),
        ])

    def test_edicao_nao_tem_horarios_extras(self):
        agendamento = self.criar_agendamento()
        self.assertNotIn('horarios_extras', AgendamentoForm(instance=agendamento, usuario=self.professor).fields)
        resposta = self.client.get(reverse('editar_agendamento', args=[agendamento.pk]))
        self.assertNotContains(resposta, 'data-adicionar-horario')

    def test_modal_tem_botao_adicionar(self):
        self.assertContains(self.client.get(reverse('home')), 'data-adicionar-horario')

    def test_excluir_grupo_de_horarios(self):
        self.client.post(reverse('home'), self.payload([self.manha_3]))
        primeira = self.criadas().first()
        self.client.post(reverse('deletar_agendamento', args=[primeira.pk]), {'serie': '1'})
        self.assertFalse(self.criadas().exists())
