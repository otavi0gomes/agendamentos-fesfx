"""Páginas Início (/) e Reservas (/reservas/): docs/REGRAS.md, "Página Início" e "Página Reservas" """
from datetime import timedelta

from django.urls import reverse

from ..dias import proximo_dia_aberto
from ..models import Agendamento
from .base import BaseTestCase


class InicioTest(BaseTestCase):
    def test_mostra_so_as_proximas_cinco_e_leva_para_reservas(self):
        dia = self.amanha
        for i in range(7):
            dia = proximo_dia_aberto(dia + timedelta(days=1))
            self.criar_agendamento(data=dia)
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertEqual(len(resposta.context['agendamentos'].object_list), 5)
        self.assertContains(resposta, f'href="{reverse("reservas")}">Ver todas as reservas</a>', html=False)
        # A busca, os filtros e o lote ficam só em Reservas
        self.assertNotContains(resposta, 'id="busca"')
        self.assertNotContains(resposta, 'data-barra-lote')

    def test_numeros_abrem_reservas_filtrada(self):
        self.criar_agendamento()
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        self.assertIn(f'href="{reverse("reservas")}?periodo=semana"', html)
        self.assertIn(f'href="{reverse("reservas")}?periodo=mes"', html)

    def test_administrador_sem_caixas_do_lote_no_inicio(self):
        self.criar_agendamento()
        self.entrar(self.admin)
        self.assertNotContains(self.client.get(reverse('home')), 'data-lote-caixa')
        self.assertContains(self.client.get(reverse('reservas')), 'data-lote-caixa')

    def test_menu_e_barra_do_celular(self):
        self.entrar(self.professor)
        html = self.client.get(reverse('reservas')).content.decode()
        self.assertIn(f'<a href="{reverse("home")}" class="">Início</a>', html)
        self.assertIn(f'<a href="{reverse("reservas")}" class="ativo" aria-current="page">Reservas</a>', html)
        barra = html[html.index('class="barra-inferior"'):]
        barra = barra[:barra.index('</nav>')]
        self.assertEqual([t.split('</span>')[0] for t in barra.split('<span>')[1:]], ['Início', 'Reservas', 'Agenda', 'Relatórios'])


class PaginaReservasTest(BaseTestCase):
    def test_tem_busca_lista_e_nova_reserva(self):
        self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.get(reverse('reservas'))
        self.assertContains(resposta, '<h1>Reservas</h1>')
        self.assertContains(resposta, 'id="busca"')
        self.assertContains(resposta, 'id="modal-novo"')
        self.assertNotContains(resposta, 'card-hoje')

    def test_nova_reserva_criada_aqui_volta_para_reservas(self):
        self.entrar(self.professor)
        resposta = self.client.post(reverse('reservas'), self.dados_formulario())
        self.assertRedirects(resposta, reverse('reservas'), fetch_redirect_response=False)
        self.assertEqual(Agendamento.objects.count(), 1)
        # E a reserva nova aparece em destaque
        self.assertEqual(len(self.client.get(reverse('reservas')).context['reservas_novas']), 1)

    def test_repetir_abre_a_nova_reserva_na_propria_pagina(self):
        original = self.criar_agendamento()
        self.entrar(self.professor)
        html = self.client.get(reverse('reservas')).content.decode()
        self.assertIn(f'href="{reverse("reservas")}?repetir={original.pk}"', html)
        resposta = self.client.get(reverse('reservas'), {'repetir': original.pk})
        self.assertTrue(resposta.context['abrir_modal'])


class EstruturaDoTopoTest(BaseTestCase):
    """O topo comum (acoes_reservas.html) fecha as próprias <div>: a busca e a lista não podem
    ficar dentro do cabeçalho (ficavam espremidas ao lado do título)"""

    def dentro_do_cabecalho(self, html, marca):
        from html.parser import HTMLParser

        class Leitor(HTMLParser):
            pilha, achou = [], None

            def handle_starttag(self, tag, attrs):
                classes = dict(attrs).get('class') or ''
                if self.achou is None and marca in classes:
                    self.achou = any('cabecalho-pagina' in c for c in self.pilha)
                if tag not in ('input', 'img', 'br', 'hr', 'meta', 'link', 'source', 'path', 'circle', 'rect'):
                    self.pilha.append(classes)

            def handle_endtag(self, tag):
                if tag not in ('input', 'img', 'br', 'hr', 'meta', 'link', 'source', 'path', 'circle', 'rect') and self.pilha:
                    self.pilha.pop()

        leitor = Leitor()
        leitor.feed(html)
        return leitor.achou

    def test_busca_lista_e_card_fora_do_cabecalho(self):
        self.criar_agendamento()
        self.entrar(self.professor)
        reservas = self.client.get(reverse('reservas')).content.decode()
        self.assertIs(self.dentro_do_cabecalho(reservas, 'busca-reservas'), False)
        inicio = self.client.get(reverse('home')).content.decode()
        self.assertIs(self.dentro_do_cabecalho(inicio, 'card-hoje'), False)


class CartoesDoInicioNoCelularTest(BaseTestCase):
    """No celular, os cartões "Futuras" e "Próxima aula" do Início somem (classe so-computador)"""

    def test_futuras_e_proxima_aula_marcados_so_para_computador(self):
        self.criar_agendamento(data=self.amanha)
        self.entrar(self.admin)
        html = self.client.get(reverse('home')).content.decode()
        self.assertRegex(html, r'class="cartao indicador indicador-link so-computador"[^>]*title="Ver todas as próximas reservas"')
        self.assertIn('indicador-link so-computador" href="', html)
        resumo = html.split('aria-label="Resumo"', 1)[1].split('</section>', 1)[0]
        self.assertEqual(resumo.count('so-computador'), 3)  # Próximos 7 dias, Futuras e Próxima aula
        # Os três somem no celular, então a faixa do resumo inteira some
        self.assertIn('<section class="grade grade-4 mt so-computador" aria-label="Resumo">', html)

    def test_professor_fica_so_com_este_mes_no_celular(self):
        self.criar_agendamento(data=self.amanha)
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        self.assertIn('<section class="grade grade-4 mt" aria-label="Resumo">', html)
        self.assertRegex(html, r'class="cartao indicador indicador-link" href="[^"]*" title="Ver as suas reservas deste mês"')
