from datetime import date, timedelta

from django.core import mail
from django.urls import reverse

from ..models import Agendamento
from ..services.recorrencia import gerar_datas
from .base import BaseTestCase


class GerarDatasTest(BaseTestCase):
    def test_diaria(self):
        datas = gerar_datas(date(2026, 10, 16), 'DIARIA', 3)  # sexta; domingo é fechado e fica de fora
        self.assertEqual(datas, [date(2026, 10, 16), date(2026, 10, 17), date(2026, 10, 19)])

    def test_diaria_pulando_fim_de_semana(self):
        datas = gerar_datas(date(2026, 10, 16), 'DIARIA', 3, pular_fim_de_semana=True)
        self.assertEqual(datas, [date(2026, 10, 16), date(2026, 10, 19), date(2026, 10, 20)])

    def test_semanal(self):
        datas = gerar_datas(date(2026, 10, 20), 'SEMANAL', 3)
        self.assertEqual(datas, [date(2026, 10, 20), date(2026, 10, 27), date(2026, 11, 3)])

    def test_sem_recorrencia(self):
        self.assertEqual(gerar_datas(date(2026, 10, 20), 'NENHUMA', 5), [date(2026, 10, 20)])


class CriacaoSerieTest(BaseTestCase):
    def setUp(self):
        self.entrar(self.admin)

    def payload(self, **campos):
        return self.dados_formulario(recorrencia='SEMANAL', quantidade='3', **campos)

    def test_cria_serie_completa(self):
        self.client.post(reverse('home'), self.payload())
        serie = Agendamento.objects.filter(aula='Robótica')
        self.assertEqual(serie.count(), 3)
        self.assertEqual(len(set(serie.values_list('serie', flat=True))), 1)
        self.assertIsNotNone(serie.first().serie)

    def test_conflito_bloqueia_e_lista_datas(self):
        segunda_semana = self.daqui_5 + timedelta(days=7)
        self.criar_agendamento(data=segunda_semana, horario=self.manha_2, usuario=self.outro_professor)

        resposta = self.client.post(reverse('home'), self.payload())
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.context['conflitos'], [(segunda_semana, self.manha_2)])
        self.assertTrue(resposta.context['pode_pular_conflitos'])
        self.assertFalse(Agendamento.objects.filter(aula='Robótica').exists())

    def test_confirmar_cria_so_datas_livres(self):
        segunda_semana = self.daqui_5 + timedelta(days=7)
        self.criar_agendamento(data=segunda_semana, horario=self.manha_2, usuario=self.outro_professor)

        self.client.post(reverse('home'), self.payload(ignorar_conflitos='on'))
        datas = list(Agendamento.objects.filter(aula='Robótica').values_list('data', flat=True))
        self.assertEqual(len(datas), 2)
        self.assertNotIn(segunda_semana, datas)

    def test_avisa_por_email(self):
        self.client.post(reverse('home'), self.payload())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('3 agendamentos', mail.outbox[0].body)

    def test_professor_nao_cria_recorrencia(self):
        self.entrar(self.professor)
        self.client.post(reverse('home'), self.payload())
        # O campo de recorrência nem existe para professor: cria só um agendamento simples
        self.assertEqual(Agendamento.objects.filter(aula='Robótica').count(), 1)
        self.assertEqual(Agendamento.objects.get(aula='Robótica').recorrencia, 'NENHUMA')

    def test_excluir_serie(self):
        self.client.post(reverse('home'), self.payload())
        primeiro = Agendamento.objects.filter(aula='Robótica').order_by('data').first()
        self.client.post(reverse('deletar_agendamento', args=[primeiro.pk]), {'serie': '1'})
        self.assertFalse(Agendamento.objects.filter(aula='Robótica').exists())
