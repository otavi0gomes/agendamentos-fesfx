"""Confirmação de uso e prazo da lista de espera nas Configurações, não usadas por professor,
QR code da porta e a trava na gravação de equipamentos"""
from datetime import timedelta
from unittest import mock

from django.urls import reverse
from django.utils import timezone

from ..models import Agendamento, Ambiente, Configuracao, InteresseHorario, OfertaHorario
from ..services import recorrencia
from .base import BaseTestCase


def salvar_regras(**campos):
    Configuracao.objects.update_or_create(pk=1, defaults=campos)


class RegrasNasConfiguracoesTests(BaseTestCase):
    def test_tela_salva_os_dois_campos(self):
        self.entrar(self.admin)
        self.client.post(reverse('configuracoes'), {
            'reserva_max_dias': 60, 'horario_bloqueia_ao_iniciar': 'on', 'dias_fechados': ['6'],
            'confirmar_uso_no_login': 'on', 'prazo_lista_espera': 30,
        })
        config = Configuracao.objects.get()
        self.assertTrue(config.confirmar_uso_no_login)
        self.assertEqual(config.prazo_lista_espera, 30)
        self.assertContains(self.client.get(reverse('configuracoes')), 'Prazo da lista de espera')

    def test_prazo_fora_dos_limites(self):
        self.entrar(self.admin)
        resposta = self.client.post(reverse('configuracoes'), {
            'reserva_max_dias': 60, 'dias_fechados': ['6'], 'prazo_lista_espera': 5})
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Configuracao.objects.exists())

    def test_confirmacao_desligada_na_tela_nao_cobra(self):
        salvar_regras(confirmar_uso_no_login=False)
        self.criar_agendamento(data=self.hoje - timedelta(days=1))
        self.client.force_login(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), 'data-obrigatorio')

    def test_confirmacao_ligada_na_tela_cobra(self):
        salvar_regras(confirmar_uso_no_login=True)
        self.criar_agendamento(data=self.hoje - timedelta(days=1))
        self.client.force_login(self.professor)
        self.assertContains(self.client.get(reverse('home')), 'data-obrigatorio')

    def test_prazo_da_lista_de_espera_vem_da_tela(self):
        salvar_regras(prazo_lista_espera=30)
        reserva = self.criar_agendamento(usuario=self.admin, horario=self.manha_2)
        InteresseHorario.objects.create(usuario=self.professor, data=self.daqui_5, ambiente=self.lab, turno='MATUTINO')
        self.entrar(self.admin)
        self.client.post(reverse('deletar_agendamento', args=[reserva.pk]))
        oferta = OfertaHorario.objects.get()
        self.assertAlmostEqual((oferta.expira_em - timezone.now()).total_seconds(), 30 * 60, delta=60)


class NaoUsadasPorProfessorTests(BaseTestCase):
    def test_coordenacao_ve_quem_nao_usa_primeiro(self):
        ontem = self.hoje - timedelta(days=1)
        self.criar_agendamento(data=ontem, uso=Agendamento.USOU)
        self.criar_agendamento(data=ontem, horario=self.manha_2, usuario=self.outro_professor, professor='Bruno',
                               uso=Agendamento.NAO_USOU)
        self.criar_agendamento(data=ontem, horario=self.manha_3, usuario=self.outro_professor, professor='Bruno',
                               uso=Agendamento.NAO_USOU)
        self.criar_agendamento(data=ontem, horario=self.tarde_1, usuario=self.outro_professor, professor='Bruno',
                               uso=Agendamento.USOU)
        self.criar_agendamento()  # futura: não conta
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('relatorios'), {'todos': '1'})
        linhas = resposta.context['nao_usadas_por_professor']
        self.assertEqual([(l['professor'], l['total'], l['nao_usadas'], l['taxa_nao_usadas']) for l in linhas],
                         [('Bruno', 3, 2, 67), ('Ana', 1, 0, 0)])
        self.assertContains(resposta, 'Não usadas por professor')

    def test_professor_nao_ve_a_tabela(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('relatorios'))
        self.assertIsNone(resposta.context['nao_usadas_por_professor'])
        self.assertNotContains(resposta, 'Não usadas por professor')


class QrDaPortaTests(BaseTestCase):
    def test_placa_com_qr_e_endereco_curto(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('qr_ambiente', args=[self.lab.pk]))
        self.assertContains(resposta, '<svg viewBox=')
        self.assertContains(resposta, 'class="qr-porta"')
        self.assertContains(resposta, 'http://testserver/a/LAB_INFO/')
        self.assertNotIn('style=', resposta.content.decode().split('<svg', 1)[1].split('</svg>')[0])
        self.assertContains(self.client.get(reverse('lista_ambientes')), reverse('qr_ambiente', args=[self.lab.pk]))

    def test_usa_o_site_url_quando_existe(self):
        self.entrar(self.admin)
        with self.settings(SITE_URL='https://escola.exemplo.com'):
            resposta = self.client.get(reverse('qr_ambiente', args=[self.lab.pk]))
        self.assertContains(resposta, 'https://escola.exemplo.com/a/LAB_INFO/')

    def test_so_o_administrador_gera_a_placa(self):
        self.entrar(self.coordenador)
        self.assertEqual(self.client.get(reverse('qr_ambiente', args=[self.lab.pk])).status_code, 403)

    def test_endereco_curto_abre_a_agenda_do_ambiente(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('porta_ambiente', args=['LAB_INFO']))
        self.assertRedirects(resposta, f"{reverse('disponibilidade')}?ambiente={self.lab.pk}", fetch_redirect_response=False)
        Ambiente.objects.filter(pk=self.sala.pk).update(ativo=False)
        self.assertEqual(self.client.get(reverse('porta_ambiente', args=[self.sala.codigo])).status_code, 404)

    def test_sem_login_pede_para_entrar_e_volta(self):
        resposta = self.client.get(reverse('porta_ambiente', args=['LAB_INFO']))
        self.assertEqual(resposta.status_code, 302)
        self.assertIn('/login/?next=/a/LAB_INFO/', resposta.url)


class TravaDoEquipamentoTests(BaseTestCase):
    def setUp(self):
        self.notebooks = Ambiente.objects.create(codigo='NOTES', nome='Notebooks', unidades=30)

    def test_quem_reservou_no_mesmo_instante_nao_passa_do_total(self):
        # A primeira conferência não vê nada; bem nessa hora outra pessoa reserva 20 unidades.
        # Com o equipamento travado, a conferência de novo vê que 20 + 15 passaria de 30.
        real = recorrencia.em_conflito
        chamadas = []

        def checagem(*args, **kwargs):
            chamadas.append(args)
            if len(chamadas) == 1:
                self.criar_agendamento(ambiente=self.notebooks, horario=self.manha_2, usuario=self.outro_professor,
                                       unidades=20)
                return []
            return real(*args, **kwargs)

        self.entrar(self.professor)
        with mock.patch.object(recorrencia, 'em_conflito', side_effect=checagem):
            resposta = self.client.post(reverse('home'), self.dados_formulario(
                ambiente=self.notebooks.pk, unidades=15, confirmar_simultaneo='on'))
        self.assertGreaterEqual(len(chamadas), 2)
        self.assertTrue(resposta.context['abrir_modal'])
        self.assertEqual(sum(Agendamento.objects.filter(ambiente=self.notebooks).values_list('unidades', flat=True)), 20)

    def test_edicao_confere_de_novo_com_a_trava(self):
        minha = self.criar_agendamento(ambiente=self.notebooks, horario=self.manha_2, unidades=10)
        self.entrar(self.professor)
        dados = self.dados_formulario(ambiente=self.notebooks.pk, unidades=20, confirmar_simultaneo='on')

        # Entre a validação e a gravação, outra pessoa reserva 15 unidades
        from .. import forms
        original = forms.AgendamentoForm.save

        def salvar(form, commit=True):
            self.criar_agendamento(ambiente=self.notebooks, horario=self.manha_2, usuario=self.outro_professor,
                                   unidades=15, vaga=2)
            return original(form, commit)

        with mock.patch.object(forms.AgendamentoForm, 'save', salvar):
            resposta = self.client.post(reverse('editar_agendamento', args=[minha.pk]), dados)
        self.assertContains(resposta, 'só 15 de 30')
        minha.refresh_from_db()
        self.assertEqual(minha.unidades, 10)
