"""Prazos dos chamados (SLA) no horário escolar, "Aguardando", atrasados e relatório (docs/REGRAS.md)"""

from datetime import datetime, time, timedelta

from django.conf import settings
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from ..models import Chamado, Configuracao, DiaSemAula, SalaDeAula
from ..services import sla
from .base import BaseTestCase


def local(dia, hora, minuto=0):
    return timezone.make_aware(datetime.combine(dia, time(hora, minuto)))


class SlaBase(BaseTestCase):
    """O relógio dos testes começa numa quarta-feira às 06:30, antes da primeira aula"""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.tecnico = cls.criar_usuario('tec', first_name='Tiago')
        cls.tecnico.groups.add(Group.objects.get(name=settings.GRUPO_TECNOLOGIA))
        cls.sala = SalaDeAula.objects.create(nome='Sala 5')

    def setUp(self):
        self.calendario = sla.Calendario(timezone.now())
        # Turnos de hoje: [(início, fim), ...] do matutino ao noturno
        self.turnos = self.calendario.periodos_do_dia(self.hoje)

    def chamado(self, **campos):
        dados = {'sala': self.sala, 'tipo': 'projetor', 'descricao': 'Não liga', 'professor': 'Paula Teste'}
        dados.update(campos)
        return Chamado.objects.create(**dados)

    def ultimo_fim(self, dia):
        return self.calendario.periodos_do_dia(dia)[-1][1]


class CalendarioEscolarTest(SlaBase):
    def test_hoje_e_quarta_e_os_turnos_vem_dos_horarios(self):
        self.assertEqual(self.hoje.weekday(), 2)
        self.assertEqual(self.turnos[0][0], local(self.hoje, 7))
        self.assertGreaterEqual(len(self.turnos), 2)

    def test_antes_da_aula_comeca_a_contar_no_primeiro_horario(self):
        self.assertEqual(sla.somar_minutos(local(self.hoje, 6, 30), 15), local(self.hoje, 7, 15))

    def test_entre_turnos_o_tempo_fica_parado(self):
        fim_manha, (inicio_tarde, _) = self.turnos[0][1], self.turnos[1]
        self.assertEqual(sla.somar_minutos(fim_manha - timedelta(minutes=10), 20), inicio_tarde + timedelta(minutes=10))
        self.assertEqual(sla.minutos_entre(fim_manha - timedelta(minutes=10), inicio_tarde + timedelta(minutes=10)), 20)

    def test_domingo_e_dia_sem_aula_nao_contam(self):
        quinta = self.hoje + timedelta(days=1)
        DiaSemAula.objects.create(data=quinta, descricao='Feriado de teste')
        calendario = sla.Calendario(timezone.now())
        self.assertEqual(calendario.periodos_do_dia(quinta), [])
        # 1 dia de aula depois de quarta: quinta é feriado, então sexta
        self.assertEqual(sla.fim_do_dia_de_aula(local(self.hoje, 8), 1, calendario), self.ultimo_fim(self.hoje + timedelta(days=2)))
        # Do sábado, o próximo dia de aula é segunda (domingo fecha)
        sabado = self.hoje + timedelta(days=3)
        self.assertEqual(sla.fim_do_dia_de_aula(local(sabado, 8), 1, calendario), self.ultimo_fim(sabado + timedelta(days=2)))

    def test_fim_do_turno(self):
        self.assertEqual(sla.fim_do_turno(local(self.hoje, 6, 30)), self.turnos[0][1])
        self.assertEqual(sla.fim_do_turno(self.turnos[0][1] - timedelta(minutes=1)), self.turnos[0][1])


class PrazosDoChamadoTest(SlaBase):
    def test_impede_a_aula_assumir_em_15_minutos_e_resolver_no_fim_do_turno(self):
        chamado = self.chamado(impede_aula=True)
        self.assertEqual(chamado.prazo_assumir, local(self.hoje, 7, 15))
        self.assertEqual(chamado.prazo_resolver, self.turnos[0][1])

    def test_impede_a_aula_perto_do_fim_do_turno_vai_para_o_turno_seguinte(self):
        perto_do_fim = self.turnos[0][1] - timedelta(minutes=10)
        self.assertEqual(sla.prazo_resolver(perto_do_fim, urgente=True), self.turnos[1][1])

    def test_demais_assumir_em_2_horas_e_resolver_no_terceiro_dia_de_aula(self):
        chamado = self.chamado()
        self.assertEqual(chamado.prazo_assumir, sla.somar_minutos(local(self.hoje, 7), 120))
        # Quarta + 3 dias de aula: quinta, sexta e sábado
        self.assertEqual(chamado.prazo_resolver, self.ultimo_fim(self.hoje + timedelta(days=3)))

    def test_prazos_vem_das_configuracoes(self):
        Configuracao.objects.update_or_create(pk=1, defaults={
            'chamado_assumir_normal': 30, 'chamado_assumir_urgente': 5, 'chamado_resolver_dias': 1})
        self.assertEqual(self.chamado().prazo_assumir, local(self.hoje, 7, 30))
        self.assertEqual(self.chamado(impede_aula=True).prazo_assumir, local(self.hoje, 7, 5))
        self.assertEqual(self.chamado().prazo_resolver, self.ultimo_fim(self.hoje + timedelta(days=1)))

    def test_tela_de_regras_salva_os_prazos(self):
        from ..forms_config import ConfiguracaoForm
        form = ConfiguracaoForm()
        for campo in ('chamado_assumir_urgente', 'chamado_assumir_normal', 'chamado_resolver_dias'):
            self.assertIn(campo, form.fields)
        self.entrar(self.admin)
        self.assertContains(self.client.get(reverse('configuracoes')), 'Prazos dos chamados')

    def test_pausa_empurra_os_prazos_pelo_tempo_de_aula_parado(self):
        chamado = self.chamado()
        original = chamado.prazo_resolver
        chamado.pausado_em = local(self.hoje, 7)
        sla.descontar_pausa(chamado, agora=local(self.hoje, 7, 30))
        self.assertEqual(chamado.prazo_resolver, sla.somar_minutos(original, 30))
        self.assertIsNone(chamado.pausado_em)


class AtrasoEPainelTest(SlaBase):
    def test_atrasado_aparece_no_resumo_na_api_e_no_painel(self):
        atrasado = self.chamado(prazo_assumir=timezone.now() - timedelta(minutes=12), prazo_resolver=timezone.now() + timedelta(days=1))
        self.chamado()  # no prazo
        self.assertEqual(list(Chamado.objects.filter(sla.filtro_atrasados()).values_list('pk', flat=True)), [atrasado.pk])
        self.assertEqual(atrasado.prazo_atual()['estado'], 'atrasado')
        self.entrar(self.tecnico)
        resposta = self.client.get(reverse('painel_controle'))
        self.assertEqual(resposta.context['resumo']['atrasados'], 1)
        self.assertContains(resposta, 'Assumir: atrasado há 12')
        self.assertContains(resposta, 'Assumir até 09:00')
        dados = self.client.get(reverse('api_chamados_novos')).json()
        self.assertEqual([a['numero'] for a in dados['atrasados']], [atrasado.pk])

    def test_aguardando_nao_atrasa_e_vai_para_o_fim_da_lista(self):
        pausado = self.chamado(descricao='Esperando peça', situacao=Chamado.AGUARDANDO,
                               prazo_assumir=timezone.now() - timedelta(hours=1))
        outro = self.chamado(descricao='Normal')
        self.assertFalse(Chamado.objects.filter(sla.filtro_atrasados(), pk=pausado.pk).exists())
        self.assertEqual(pausado.prazo_atual()['estado'], 'pausado')
        self.entrar(self.tecnico)
        html = self.client.get(reverse('painel_controle')).content.decode()
        self.assertLess(html.index(f'data-chamado="{outro.pk}"'), html.index(f'data-chamado="{pausado.pk}"'))

    def test_lista_em_aberto_vem_pelo_prazo_que_vence_primeiro(self):
        tarde = self.chamado(descricao='Vence tarde')
        cedo = self.chamado(descricao='Vence cedo', impede_aula=True)
        self.entrar(self.tecnico)
        html = self.client.get(reverse('painel_controle')).content.decode()
        self.assertLess(html.index(f'data-chamado="{cedo.pk}"'), html.index(f'data-chamado="{tarde.pk}"'))


class AguardandoTest(SlaBase):
    def acao(self, chamado, acao, texto=''):
        return self.client.post(reverse('detalhe_chamado', args=[chamado.pk]), {'acao': acao, 'texto': texto})

    def test_aguardar_pede_motivo_conta_como_assumir_e_retomar_tira_a_pausa(self):
        chamado = self.chamado()
        self.entrar(self.tecnico)
        self.acao(chamado, 'aguardar')
        chamado.refresh_from_db()
        self.assertEqual(chamado.situacao, Chamado.ABERTO)
        self.acao(chamado, 'aguardar', 'Peça encomendada')
        chamado.refresh_from_db()
        self.assertEqual(chamado.situacao, Chamado.AGUARDANDO)
        self.assertIsNotNone(chamado.pausado_em)
        self.assertIsNotNone(chamado.assumido_em)
        self.assertEqual(chamado.responsavel, self.tecnico)
        self.assertEqual(chamado.historico.last().texto, 'Peça encomendada')
        self.acao(chamado, 'retomar')
        chamado.refresh_from_db()
        self.assertEqual((chamado.situacao, chamado.pausado_em), (Chamado.EM_ATENDIMENTO, None))

    def test_resolver_direto_do_aguardando(self):
        chamado = self.chamado()
        self.entrar(self.tecnico)
        self.acao(chamado, 'aguardar', 'Peça encomendada')
        self.acao(chamado, 'resolver', 'Peça trocada.')
        chamado.refresh_from_db()
        self.assertEqual((chamado.situacao, chamado.pausado_em), (Chamado.RESOLVIDO, None))
        self.assertTrue(chamado.no_prazo_resolver)

    def test_reabrir_da_novo_prazo_para_resolver(self):
        chamado = self.chamado(situacao=Chamado.RESOLVIDO, concluido_em=timezone.now(),
                               prazo_resolver=timezone.now() - timedelta(days=5))
        self.entrar(self.tecnico)
        self.acao(chamado, 'reabrir')
        chamado.refresh_from_db()
        self.assertEqual(chamado.prazo_resolver, self.ultimo_fim(self.hoje + timedelta(days=3)))

    def test_detalhe_mostra_os_prazos_e_os_botoes(self):
        chamado = self.chamado()
        self.entrar(self.tecnico)
        resposta = self.client.get(reverse('detalhe_chamado', args=[chamado.pk]))
        self.assertContains(resposta, 'Prazo para assumir')
        self.assertContains(resposta, 'Prazo para resolver')
        self.assertContains(resposta, 'value="aguardar"')


class RelatorioTest(SlaBase):
    def test_numeros_do_periodo(self):
        agora = timezone.now()
        no_prazo = self.chamado()
        Chamado.objects.filter(pk=no_prazo.pk).update(
            situacao=Chamado.RESOLVIDO, assumido_em=agora, concluido_em=agora)
        fora = self.chamado(sala=SalaDeAula.objects.create(nome='Sala 10'), tipo='internet')
        Chamado.objects.filter(pk=fora.pk).update(
            situacao=Chamado.RESOLVIDO, assumido_em=fora.prazo_assumir + timedelta(minutes=5),
            concluido_em=fora.prazo_resolver + timedelta(minutes=5))
        self.chamado()  # ainda em aberto
        dados = sla.relatorio(self.hoje.replace(day=1), self.hoje)
        self.assertEqual((dados['total'], dados['resolvidos'], dados['em_aberto']), (3, 2, 1))
        self.assertEqual((dados['assumidos_no_prazo'], dados['assumidos_com_prazo'], dados['pct_assumir']), (1, 2, 50))
        self.assertEqual((dados['resolvidos_no_prazo'], dados['pct_resolver']), (1, 50))
        self.assertEqual(dados['por_sala'][0], {'nome': 'Sala 5', 'total': 2, 'resolvidos': 1, 'fora_do_prazo': 0})
        self.assertEqual(dados['por_sala'][1]['fora_do_prazo'], 1)

    def test_secao_em_relatorios_so_para_quem_acompanha(self):
        self.chamado()
        for usuario, ve in ((self.tecnico, True), (self.coordenador, True), (self.admin, True), (self.professor, False)):
            self.entrar(usuario)
            resposta = self.client.get(reverse('relatorios'))
            self.assertEqual(resposta.status_code, 200, usuario)
            self.assertEqual('Chamados das salas' in resposta.content.decode(), ve, usuario)
