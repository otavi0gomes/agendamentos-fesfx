from datetime import date, timedelta

from django.test import override_settings
from django.urls import reverse

from ..dias import dias_fechados_js, esta_fechado, proximo_dia_aberto
from ..forms import AgendamentoForm
from ..models import Agendamento
from ..services.recorrencia import gerar_datas
from .base import BaseTestCase


def proximo_domingo(a_partir):
    return a_partir + timedelta(days=(6 - a_partir.weekday()) % 7 or 7)


class DomingoFechadoTest(BaseTestCase):
    def setUp(self):
        self.domingo = proximo_domingo(self.hoje)

    def test_domingo_fechado_por_padrao(self):
        self.assertTrue(esta_fechado(date(2026, 10, 25)))  # domingo
        self.assertFalse(esta_fechado(date(2026, 10, 24)))  # sábado
        self.assertEqual(dias_fechados_js(), [0])
        self.assertEqual(proximo_dia_aberto(date(2026, 10, 25)), date(2026, 10, 26))
        self.assertEqual(proximo_dia_aberto(date(2026, 10, 24)), date(2026, 10, 24))

    def test_formulario_recusa_domingo(self):
        dados = self.dados_formulario(data=self.domingo.isoformat())
        form = AgendamentoForm(data=dados, usuario=self.professor)
        self.assertFalse(form.is_valid())
        self.assertIn('fechada aos domingos', form.errors['data'][0])

    def test_serie_diaria_pula_domingo_sem_contar(self):
        sabado = self.domingo - timedelta(days=1)
        datas = gerar_datas(sabado, Agendamento.DIARIA, 3)
        self.assertEqual(datas, [sabado, self.domingo + timedelta(days=1), self.domingo + timedelta(days=2)])

    def test_disponibilidade_mostra_fechado_sem_livre(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.domingo.isoformat()})
        self.assertTrue(resposta.context['fechado'])
        self.assertContains(resposta, 'A escola não abre neste dia')
        self.assertContains(resposta, 'celula-fechada')
        self.assertNotContains(resposta, 'data-reservar')
        segunda = self.domingo + timedelta(days=1)
        resposta = self.client.get(reverse('disponibilidade'), {'data': segunda.isoformat()})
        self.assertFalse(resposta.context['fechado'])
        self.assertContains(resposta, 'data-reservar')

    def test_reserva_antiga_de_domingo_continua_aparecendo(self):
        Agendamento.objects.create(
            usuario=self.professor, data=self.domingo, ambiente=self.lab, horario=self.manha_1,
            professor='Ana', turma=self.turma_ef2, aula='Evento especial',
        )
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.domingo.isoformat()})
        self.assertContains(resposta, '2B')

    def test_calendario_recebe_os_dias_fechados(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('calendario'))
        self.assertEqual(resposta.context['agendamentos_dados']['fechados'], [0])

    @override_settings(DIAS_FECHADOS=[5, 6])
    def test_sabado_tambem_pode_ser_fechado(self):
        sabado = self.domingo - timedelta(days=1)
        form = AgendamentoForm(data=self.dados_formulario(data=sabado.isoformat()), usuario=self.professor)
        self.assertIn('sábados', form.errors['data'][0])
        self.assertEqual(dias_fechados_js(), [0, 6])
