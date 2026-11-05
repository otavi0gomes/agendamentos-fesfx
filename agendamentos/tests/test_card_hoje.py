"""Card "Hoje no ambiente" da página Reservas: horários livres de hoje por turno"""
from datetime import datetime

from django.urls import reverse
from django.utils import timezone

from ..models import Horario
from ..views.reservas import situacao_do_dia
from .base import BaseTestCase

# Uma segunda-feira (a escola abre) e um domingo (fechado)
SEGUNDA_CEDO = timezone.make_aware(datetime(2026, 10, 19, 6, 0))
DOMINGO = timezone.make_aware(datetime(2026, 10, 18, 9, 0))


class SituacaoDoDiaTests(BaseTestCase):
    def setUp(self):
        self.dia = SEGUNDA_CEDO.date()
        self.manha = list(Horario.objects.filter(ativo=True, turno=Horario.MATUTINO))

    def turno(self, situacao, codigo=Horario.MATUTINO):
        return next(t for t in situacao['turnos'] if t['codigo'] == codigo)

    def reservar(self, horarios, ambiente=None):
        for h in horarios:
            self.criar_agendamento(data=self.dia, horario=h, ambiente=ambiente or self.lab)

    def test_sem_reservas_mostra_todos_os_livres(self):
        manha = self.turno(situacao_do_dia(self.lab, SEGUNDA_CEDO))
        self.assertEqual(manha['situacao'], 'livres')
        self.assertEqual(manha['livres'], self.manha)
        self.assertEqual(manha['mais_livres'], 0)

    def test_ate_dois_ocupados_ainda_mostra_todos_os_livres(self):
        self.reservar(self.manha[:2])
        manha = self.turno(situacao_do_dia(self.lab, SEGUNDA_CEDO))
        self.assertEqual(manha['situacao'], 'livres')
        self.assertEqual(manha['livres'], self.manha[2:])

    def test_mais_de_dois_ocupados_mostra_alguns(self):
        self.reservar(self.manha[:3])
        manha = self.turno(situacao_do_dia(self.lab, SEGUNDA_CEDO))
        self.assertEqual(manha['situacao'], 'alguns')
        self.assertEqual(manha['livres'], self.manha[3:6])
        self.assertEqual(manha['mais_livres'], max(0, len(self.manha) - 6))

    def test_todos_ocupados_fica_sem_horarios(self):
        self.reservar(self.manha)
        manha = self.turno(situacao_do_dia(self.lab, SEGUNDA_CEDO))
        self.assertEqual(manha['situacao'], 'cheio')
        self.assertEqual(manha['livres'], [])

    def test_reservas_de_outro_ambiente_nao_contam(self):
        self.reservar(self.manha, ambiente=self.sala)
        self.assertEqual(self.turno(situacao_do_dia(self.lab, SEGUNDA_CEDO))['situacao'], 'livres')

    def test_horarios_que_ja_passaram_nao_aparecem(self):
        meio_da_manha = timezone.make_aware(datetime(2026, 10, 19, 7, 30))
        manha = self.turno(situacao_do_dia(self.lab, meio_da_manha))
        self.assertNotIn(self.manha_1, manha['livres'])
        self.assertIn(self.manha_2, manha['livres'])

    def test_resto_do_turno_ocupado_fica_sem_horarios(self):
        # O primeiro horário passou vago; os que faltam estão todos reservados
        self.reservar(self.manha[1:])
        meio_da_manha = timezone.make_aware(datetime(2026, 10, 19, 7, 30))
        self.assertEqual(self.turno(situacao_do_dia(self.lab, meio_da_manha))['situacao'], 'cheio')

    def test_turno_que_acabou_fica_encerrado(self):
        tarde = timezone.make_aware(datetime(2026, 10, 19, 14, 0))
        self.assertEqual(self.turno(situacao_do_dia(self.lab, tarde))['situacao'], 'encerrado')

    def test_domingo_fechado(self):
        situacao = situacao_do_dia(self.lab, DOMINGO)
        self.assertTrue(situacao['fechado'])
        self.assertEqual(situacao['turnos'], [])

    def test_noite_desligada_some_do_card(self):
        from ..models import Configuracao
        Configuracao.objects.create(pk=1, noturno_ativo=False)
        codigos = [t['codigo'] for t in situacao_do_dia(self.lab, SEGUNDA_CEDO)['turnos']]
        self.assertNotIn(Horario.NOTURNO, codigos)
        self.assertIn(Horario.MATUTINO, codigos)


class CardNaPaginaTests(BaseTestCase):
    def colunas(self, resposta):
        return {c['ambiente']: c for c in resposta.context['card_hoje']['colunas']}

    def test_ambientes_lado_a_lado_com_o_padrao_primeiro(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        card = resposta.context['card_hoje']
        self.assertEqual(card['colunas'][0]['ambiente'], self.lab)
        self.assertEqual(set(self.colunas(resposta)), {self.lab, self.sala, self.anfiteatro})
        self.assertContains(resposta, 'class="card-hoje-colunas"')

    def test_horario_livre_leva_para_a_nova_reserva(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        for coluna in resposta.context['card_hoje']['colunas']:
            livres = [h for t in coluna['turnos'] for h in t['livres']]
            if livres:  # hoje pode já estar no fim do dia
                self.assertContains(resposta, f'horario={livres[0].pk}&amp;ambiente={coluna["ambiente"].pk}')

    def test_proximo_livre_e_o_mais_cedo_entre_os_ambientes(self):
        from ..models import Horario
        primeiro = Horario.objects.filter(ativo=True).order_by('inicio').first()
        self.criar_agendamento(data=self.hoje, horario=primeiro, ambiente=self.lab)
        self.client.force_login(self.professor)
        proximo = self.client.get(reverse('home')).context['card_hoje']['proximo_livre']
        # O relógio dos testes está às 06:30: o primeiro horário ainda está livre na sala e no anfiteatro
        self.assertEqual(proximo['horario'], primeiro)
        self.assertNotEqual(proximo['ambiente'], self.lab)

    def test_sem_permissao_ve_horarios_sem_link(self):
        self.client.force_login(self.sem_permissao)
        resposta = self.client.get(reverse('home'))
        self.assertNotContains(resposta, '?novo=1&amp;data=')



class CartaoDeReservaTests(BaseTestCase):
    def test_lista_separada_por_dia_com_o_horario(self):
        self.criar_agendamento(data=self.daqui_5, horario=self.manha_2)
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, f'data-dia="{self.daqui_5:%Y-%m-%d}"')
        self.assertContains(resposta, '<span class="agendamento-hora">07:50 – 08:40</span>')
        self.assertNotContains(resposta, '<dt>Horário</dt>')

    def test_hoje_e_amanha_aparecem_no_titulo_do_dia(self):
        self.criar_agendamento(data=self.hoje, horario=self.tarde_1)
        self.client.force_login(self.professor)
        self.assertContains(self.client.get(reverse('home')), '<span class="dia-destaque">Hoje</span>')

    def test_cor_do_turno_e_do_segmento(self):
        self.criar_agendamento(horario=self.tarde_1, turma=self.turma_ef2)
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, 'class="agendamento agendamento-VESPERTINO"')
        self.assertContains(resposta, f'etiqueta-cor-{self.ef2.cor}')


class InterfaceReservasTests(BaseTestCase):
    def test_total_de_hoje_fica_no_card(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, 'card-hoje-total')
        self.assertNotContains(resposta, 'ainda por acontecer')

    def test_dica_do_primeiro_acesso_so_para_quem_nunca_reservou(self):
        self.client.force_login(self.professor)
        self.assertContains(self.client.get(reverse('home')), 'data-dica-unica="como-reservar"')
        self.criar_agendamento()
        self.assertNotContains(self.client.get(reverse('home')), 'data-dica-unica="como-reservar"')

    def test_manifesto_do_app(self):
        resposta = self.client.get(reverse('manifesto'))
        self.assertEqual(resposta['Content-Type'], 'application/manifest+json')
        dados = resposta.json()
        self.assertEqual(dados['start_url'], '/')
        self.assertEqual(len(dados['icons']), 2)
        self.client.force_login(self.professor)
        self.assertContains(self.client.get(reverse('home')), 'rel="manifest"')


class EmAndamentoTests(BaseTestCase):
    """Com o bloqueio no início desligado, o horário que já começou continua livre, marcado "em andamento" """

    def setUp(self):
        from ..models import Configuracao
        Configuracao.objects.create(pk=1, horario_bloqueia_ao_iniciar=False)
        self.as_7_30 = timezone.make_aware(datetime(2026, 10, 19, 7, 30))  # segunda, aula das 07:00 em andamento

    def test_card_marca_o_horario_que_ja_comecou(self):
        manha = next(t for t in situacao_do_dia(self.lab, self.as_7_30)['turnos'] if t['codigo'] == Horario.MATUTINO)
        self.assertIn(self.manha_1, manha['livres'])
        self.assertEqual(manha['em_andamento'], {self.manha_1.pk})

    def test_com_bloqueio_no_inicio_ele_some(self):
        from ..models import Configuracao
        Configuracao.objects.filter(pk=1).update(horario_bloqueia_ao_iniciar=True)
        manha = next(t for t in situacao_do_dia(self.lab, self.as_7_30)['turnos'] if t['codigo'] == Horario.MATUTINO)
        self.assertNotIn(self.manha_1, manha['livres'])
        self.assertEqual(manha['em_andamento'], set())

    def test_agenda_mostra_em_andamento(self):
        from unittest import mock
        hoje_7_30 = timezone.make_aware(datetime.combine(timezone.localdate(), self.manha_1.inicio)) + timezone.timedelta(minutes=30)
        self.client.force_login(self.professor)
        with mock.patch('django.utils.timezone.now', return_value=hoje_7_30):
            resposta = self.client.get(reverse('disponibilidade'))
        self.assertContains(resposta, 'celula-andamento">em andamento</small>', count=3)  # uma por ambiente
        self.assertContains(resposta, 'linha-andamento')


class VoltaDoAviseMeTests(BaseTestCase):
    def test_avise_me_volta_sem_reabrir_a_nova_reserva(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'), {'novo': '1', 'data': self.hoje.isoformat(),
                                                     'horario': self.manha_1.pk, 'ambiente': self.lab.pk, 'busca': 'x'})
        endereco = resposta.context['card_hoje']['endereco']
        self.assertNotIn('novo=1', endereco)
        self.assertIn('busca=x', endereco)


class CardEnxutoTests(BaseTestCase):
    """Card Hoje enxuto: uma linha por turno, "Agenda →" no topo de cada ambiente e "Avise-me" na linha do turno cheio"""

    def test_turno_cheio_tem_o_aviso_na_propria_linha(self):
        from ..models import Horario
        for h in Horario.objects.filter(ativo=True, turno=Horario.MATUTINO):
            self.criar_agendamento(data=self.hoje, horario=h)
        self.client.force_login(self.outro_professor)
        html = self.client.get(reverse('home')).content.decode()
        linha = html.split('data-situacao="cheio"')[1].split('</li>')[0]
        self.assertIn('Sem horários disponíveis', linha)
        self.assertIn('no turno (Matutino)', linha)  # para leitores de tela
        self.assertIn('Avise-me', linha)

    def test_links_para_a_agenda(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, f'class="link-pilula card-hoje-ver-agenda" href="{reverse("disponibilidade")}?ambiente={self.lab.pk}"')
        # O "Agenda completa" saiu: cada ambiente já tem o seu link
        self.assertNotContains(resposta, 'Agenda completa')
        self.assertNotContains(resposta, 'Horários disponíveis hoje:</span><span')  # rótulo só para leitores de tela


class EstiloEmAndamentoTests(BaseTestCase):
    def test_estilo_do_em_andamento_existe(self):
        """O "em andamento" da Agenda depende desta regra do CSS para ficar embaixo de "Livre" """
        from pathlib import Path
        from django.conf import settings
        css = (Path(settings.BASE_DIR) / 'agendamentos' / 'static' / 'agendamentos' / 'css' / 'app.css').read_text(encoding='utf-8')
        self.assertIn('.celula-andamento { display: block;', css)
