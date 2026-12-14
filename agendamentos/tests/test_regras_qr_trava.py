"""Confirmação de uso e prazo da lista de espera nas Configurações, não usadas por professor,
QR code da porta e a trava na gravação de equipamentos"""
from datetime import timedelta

from django.urls import reverse

from ..models import Agendamento, Ambiente, Configuracao
from .base import BaseTestCase


def salvar_regras(**campos):
    Configuracao.objects.update_or_create(pk=1, defaults=campos)


class RegrasNasConfiguracoesTests(BaseTestCase):
    def test_tela_salva_a_confirmacao_de_uso(self):
        self.entrar(self.admin)
        self.client.post(reverse('configuracoes'), {
            'reserva_max_dias': 60, 'horario_bloqueia_ao_iniciar': 'on', 'dias_fechados': ['6'],
            'confirmar_uso_no_login': 'on',
        })
        config = Configuracao.objects.get()
        self.assertTrue(config.confirmar_uso_no_login)
        # A lista de espera saiu (0.89.9): o campo do prazo não aparece mais
        self.assertNotContains(self.client.get(reverse('configuracoes')), 'lista de espera')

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
        self.assertContains(resposta, 'Não utilizadas por professor')

    def test_professor_nao_ve_a_tabela(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('relatorios'))
        self.assertIsNone(resposta.context['nao_usadas_por_professor'])
        self.assertNotContains(resposta, 'Não utilizadas por professor')


class QrDaPortaTests(BaseTestCase):
    def test_placa_com_qr_e_endereco_curto(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('qr_ambiente', args=[self.lab.pk]))
        self.assertContains(resposta, '<svg viewBox=')
        self.assertContains(resposta, 'class="qr-porta"')
        # O endereço vai só no QR (a placa não tem mais o rodapé com ele, 11/12/2026)
        self.assertEqual(resposta.context['placas'][0]['endereco'], 'http://testserver/a/LAB_INFO/')
        self.assertNotIn('style=', resposta.content.decode().split('<svg', 1)[1].split('</svg>')[0])
        self.assertContains(self.client.get(reverse('lista_ambientes')), reverse('qr_ambiente', args=[self.lab.pk]))

    def test_usa_o_site_url_quando_existe(self):
        self.entrar(self.admin)
        with self.settings(SITE_URL='https://escola.exemplo.com'):
            resposta = self.client.get(reverse('qr_ambiente', args=[self.lab.pk]))
        self.assertEqual(resposta.context['placas'][0]['endereco'], 'https://escola.exemplo.com/a/LAB_INFO/')

    def test_so_o_administrador_gera_a_placa(self):
        self.entrar(self.coordenador)
        self.assertEqual(self.client.get(reverse('qr_ambiente', args=[self.lab.pk])).status_code, 403)

    def test_placa_estilizada_em_azul_com_icone_sem_passos(self):
        """11/12/2026: placa A4 no modelo da escola, toda em azul (o QR também)"""
        self.entrar(self.admin)
        resposta = self.client.get(reverse('qr_ambiente', args=[self.lab.pk]))
        self.assertContains(resposta, 'class="placa-ambiente" aria-label="Placa de')
        self.assertNotContains(resposta, 'placa-tema-')
        self.assertContains(resposta, '#3d5a9e')  # o QR no azul do modelo
        self.assertContains(resposta, '<span>Consulte pelo</span><strong>QR CODE</strong>')
        self.assertNotContains(resposta, 'class="pa-rodape"')
        self.assertNotContains(resposta, 'class="pa-passos"')
        self.assertNotContains(resposta, 'pa-capacidade')
        self.assertContains(resposta, 'Agende online')
        self.assertContains(resposta, '<p class="pa-rotulo">Ambiente</p>')
        self.assertContains(resposta, f'<h2 class="pa-nome">{self.lab.nome}</h2>', html=False)
        self.assertNotContains(resposta, 'Quer ver os horários')
        self.assertNotContains(resposta, ' pessoas</p>')
        self.assertContains(resposta, 'class="pa-logo" role="img"')
        self.assertContains(resposta, '<rect x="3" y="4" width="18" height="12" rx="1.5"/>')  # ícone do computador

    def test_placas_de_todos_os_ambientes_ativos(self):
        Ambiente.objects.filter(pk=self.sala.pk).update(ativo=False)
        self.entrar(self.admin)
        resposta = self.client.get(reverse('placas_ambientes'))
        self.assertEqual(resposta.content.decode().count('class="placa-ambiente"'), Ambiente.objects.filter(ativo=True).count())
        self.assertNotContains(resposta, f'Placa de {self.sala.nome}"')
        self.assertContains(self.client.get(reverse('lista_ambientes')), reverse('placas_ambientes'))
        self.entrar(self.coordenador)
        self.assertEqual(self.client.get(reverse('placas_ambientes')).status_code, 403)

    def test_endereco_curto_abre_a_agenda_do_ambiente(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('porta_ambiente', args=['LAB_INFO']))
        self.assertRedirects(resposta, f"{reverse('disponibilidade')}?ambiente={self.lab.pk}", fetch_redirect_response=False)
        Ambiente.objects.filter(pk=self.sala.pk).update(ativo=False)
        self.assertEqual(self.client.get(reverse('porta_ambiente', args=[self.sala.codigo])).status_code, 404)

    def test_sem_login_abre_os_horarios_publicos_do_ambiente(self):
        from ..models import Configuracao
        Configuracao.objects.update_or_create(pk=1, defaults={'agenda_publica': True})
        resposta = self.client.get(reverse('porta_ambiente', args=['LAB_INFO']))
        self.assertRedirects(resposta, f"{reverse('agenda_publica')}?ambiente={self.lab.pk}", fetch_redirect_response=False)
        # A página pública abre já no ambiente da porta
        pagina = self.client.get(resposta.url)
        self.assertEqual(pagina.status_code, 200)
        self.assertEqual(pagina.context['ambiente_escolhido'], self.lab)

    def test_com_a_pagina_publica_desligada_pede_para_entrar_e_vai_para_a_agenda(self):
        from urllib.parse import quote
        from ..models import Configuracao
        Configuracao.objects.update_or_create(pk=1, defaults={'agenda_publica': False})
        resposta = self.client.get(reverse('porta_ambiente', args=['LAB_INFO']))
        # Depois de entrar, volta para a porta (que leva à Agenda ou ao check de uso)
        destino = reverse('porta_ambiente', args=['LAB_INFO'])
        self.assertRedirects(resposta, f"{reverse('login')}?next={quote(destino, safe='/')}", fetch_redirect_response=False)
