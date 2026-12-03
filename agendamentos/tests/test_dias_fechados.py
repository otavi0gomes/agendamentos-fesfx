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
        self.assertContains(resposta, 'A escola está fechada aos domingos.')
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
        resposta = self.client.get(reverse('disponibilidade'), {'periodo': 'mes'})
        self.assertEqual(resposta.context['agendamentos_dados']['fechados'], [0])

    @override_settings(DIAS_FECHADOS=[5, 6])
    def test_sabado_tambem_pode_ser_fechado(self):
        sabado = self.domingo - timedelta(days=1)
        form = AgendamentoForm(data=self.dados_formulario(data=sabado.isoformat()), usuario=self.professor)
        self.assertIn('sábados', form.errors['data'][0])
        self.assertEqual(dias_fechados_js(), [0, 6])


class DiasSemAulaTest(BaseTestCase):
    """Feriados e recessos cadastrados pelo administrador"""

    def setUp(self):
        from ..models import DiaSemAula
        self.feriado = proximo_dia_aberto(self.hoje + timedelta(days=10))
        DiaSemAula.objects.create(data=self.feriado, descricao='Feriado municipal')

    def test_reserva_em_feriado_e_recusada_com_o_motivo(self):
        form = AgendamentoForm(data=self.dados_formulario(data=self.feriado.isoformat()), usuario=self.professor)
        self.assertFalse(form.is_valid())
        self.assertIn('Feriado municipal', form.errors['data'][0])

    def test_disponibilidade_e_calendario_mostram_o_feriado(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.feriado.isoformat()})
        self.assertContains(resposta, 'Feriado municipal')
        self.assertNotContains(resposta, 'data-reservar')
        api = self.client.get(reverse('api_calendario'), {'mes': self.feriado.strftime('%Y-%m')}).json()
        self.assertEqual(api['sem_aula'][self.feriado.isoformat()], 'Feriado municipal')

    def test_series_pulam_o_feriado_sem_contar(self):
        semanal = gerar_datas(self.feriado - timedelta(days=7), Agendamento.SEMANAL, 3)
        self.assertNotIn(self.feriado, semanal)
        self.assertEqual(len(semanal), 3)
        self.assertEqual(semanal[1], self.feriado + timedelta(days=7))
        diaria = gerar_datas(self.feriado - timedelta(days=1), Agendamento.DIARIA, 3)
        self.assertNotIn(self.feriado, diaria)

    def test_proximo_dia_aberto_pula_feriado(self):
        self.assertNotEqual(proximo_dia_aberto(self.feriado), self.feriado)


class TelaDiasSemAulaTest(BaseTestCase):
    def setUp(self):
        self.entrar(self.admin)

    def test_so_o_administrador_entra(self):
        self.assertEqual(self.client.get(reverse('lista_dias_sem_aula')).status_code, 200)
        self.entrar(self.coordenador)
        self.assertEqual(self.client.get(reverse('lista_dias_sem_aula')).status_code, 403)

    def test_marca_periodo_sem_os_domingos_e_avisa_das_reservas(self):
        from ..models import DiaSemAula
        segunda = proximo_domingo(self.hoje) + timedelta(days=1)
        self.criar_agendamento(data=segunda + timedelta(days=2))
        resposta = self.client.post(reverse('lista_dias_sem_aula'), {
            'inicio': segunda.isoformat(), 'fim': (segunda + timedelta(days=7)).isoformat(), 'descricao': 'Recesso',
        }, follow=True)
        datas = list(DiaSemAula.objects.values_list('data', flat=True))
        self.assertEqual(len(datas), 7)  # 8 dias, menos o domingo
        self.assertNotIn(segunda + timedelta(days=6), datas)
        # Decisão da coordenação: as reservas do período são canceladas e o professor recebe um e-mail
        from django.core import mail
        from ..models import HistoricoReserva
        self.assertContains(resposta, '1 reserva foi cancelada')
        self.assertFalse(Agendamento.objects.exists())
        self.assertIn('dia sem aula', mail.outbox[0].subject)
        self.assertIn('Recesso', mail.outbox[0].body)
        self.assertTrue(HistoricoReserva.objects.filter(acao=HistoricoReserva.EXCLUIDA, detalhes__icontains='Recesso').exists())

    def test_periodo_invertido_e_recusado(self):
        resposta = self.client.post(reverse('lista_dias_sem_aula'), {
            'inicio': self.daqui_5.isoformat(), 'fim': self.amanha.isoformat(), 'descricao': 'X',
        })
        self.assertIn('fim', resposta.context['form'].errors)

    def test_voltar_a_ter_aula(self):
        from ..models import DiaSemAula
        dia = DiaSemAula.objects.create(data=self.daqui_5, descricao='Engano')
        self.client.post(reverse('excluir_dia_sem_aula', args=[dia.pk]))
        self.assertFalse(DiaSemAula.objects.exists())
        self.assertTrue(AgendamentoForm(data=self.dados_formulario(), usuario=self.professor).is_valid())


class DiasSemAulaEmConfiguracoesTests(BaseTestCase):
    def test_fica_nas_abas_de_configuracoes_e_sai_do_menu(self):
        from django.urls import reverse
        self.client.force_login(self.admin)
        menu = self.client.get(reverse('home')).content.decode().split('id="menu-usuario-lista"')[1].split('</form>')[0]
        self.assertNotIn(reverse('lista_dias_sem_aula'), menu)
        for nome in ('configuracoes', 'lista_dias_sem_aula'):
            resposta = self.client.get(reverse(nome))
            self.assertContains(resposta, 'aria-label="Configurações"')
            self.assertContains(resposta, f'href="{reverse("lista_dias_sem_aula")}"')

    def test_aba_backup_so_para_o_administrador(self):
        from django.urls import reverse
        self.client.force_login(self.coordenador)
        self.assertEqual(self.client.get(reverse('manutencao')).status_code, 403)
        self.client.force_login(self.admin)
        resposta = self.client.get(reverse('manutencao'))
        self.assertContains(resposta, 'aria-current="page" title="Backup e administração">Backup</a>')
