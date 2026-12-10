"""Páginas Início (/) e Reservas (/reservas/): docs/REGRAS.md, "Página Início" e "Página Reservas" """
import re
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
        self.entrar(self.coordenador)  # o administrador vê estes números no carrossel do topo
        html = self.client.get(reverse('home') + '?todos=1').content.decode()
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


class ListaDoInicioComecaNoProximoHorarioTest(BaseTestCase):
    """08/12/2026: "Próximas reservas" do Início não mostra a aula que já está acontecendo, só as próximas"""

    def test_aula_em_andamento_fica_fora_da_lista(self):
        from datetime import datetime, time
        from unittest import mock

        from django.utils import timezone
        agora = self.criar_agendamento(data=self.hoje, horario=self.manha_1, aula='Aula de agora')
        depois = self.criar_agendamento(data=self.hoje, horario=self.manha_3, aula='Aula de depois')
        self.entrar(self.coordenador)
        momento = timezone.make_aware(datetime.combine(self.hoje, time(7, 20)))
        with mock.patch('django.utils.timezone.now', return_value=momento):
            resposta = self.client.get(reverse('home') + '?todos=1')
        lista = [a.pk for a in resposta.context['agendamentos']]
        self.assertNotIn(agora.pk, lista)
        self.assertIn(depois.pk, lista)
        # A de agora continua em "Próxima aula" (com "Agora") e no aviso do topo
        self.assertEqual(resposta.context['proxima'].pk, agora.pk)



class SugestoesParaAulaTest(BaseTestCase):
    """09/12/2026: na nova reserva, sugestões abaixo do campo Aula (Atividade, Edify Play, Avaliar)"""

    def test_sugestoes_na_janela_de_nova_reserva(self):
        from ..forms import AgendamentoForm
        self.assertEqual(AgendamentoForm.SUGESTOES_AULA, ('Atividade', 'Edify Play', 'Avaliar'))
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        # 10/12/2026: no placeholder do campo Aula e, ao digitar, completadas em cinza no próprio campo (Tab aceita,
        # agendamento_form.js); saíram os botões
        campo = re.search(r'<input[^>]*name="aula"[^>]*>', html).group(0)
        self.assertIn('placeholder="Ex.: Atividade, Edify Play, Avaliar"', campo)
        self.assertIn('data-completar="Atividade|Edify Play|Avaliar"', campo)
        self.assertIn('autocomplete="off"', campo)
        self.assertNotIn('data-sugestao-aula', html)

    def test_reserva_com_a_sugestao_continua_texto_livre(self):
        self.entrar(self.professor)
        reserva = self.criar_agendamento(data=self.amanha, aula='Edify Play')
        self.assertEqual(reserva.aula, 'Edify Play')


class DataSugeridaDepoisDas1830Test(BaseTestCase):
    """09/12/2026: a partir das 18h30, a nova reserva já sugere o próximo dia de aula"""

    def momento(self, data, hora, minuto):
        from datetime import datetime, time

        from django.utils import timezone
        return timezone.make_aware(datetime.combine(data, time(hora, minuto)))

    def test_ate_18h29_hoje_e_a_partir_das_18h30_o_proximo_dia_de_aula(self):
        from datetime import date

        from ..dias import data_sugerida_para_reservar
        quarta = date(2026, 12, 9)
        self.assertEqual(data_sugerida_para_reservar(self.momento(quarta, 18, 29)), quarta)
        self.assertEqual(data_sugerida_para_reservar(self.momento(quarta, 18, 30)), date(2026, 12, 10))
        # Sexta à noite: pula o fim de semana (sábado só se a escola abrir aos sábados)
        sexta = date(2026, 12, 11)
        depois = data_sugerida_para_reservar(self.momento(sexta, 19, 0))
        self.assertGreater(depois, sexta)
        self.assertNotEqual(depois.weekday(), 6)

    def test_janela_de_nova_reserva_ja_vem_com_a_data_sugerida(self):
        from unittest import mock

        from ..dias import data_sugerida_para_reservar
        # Só a hora da sugestão vai para as 19h (adiantar o relógio todo expiraria a sessão do teste)
        esperada = data_sugerida_para_reservar(self.momento(self.hoje, 19, 0))
        self.assertGreater(esperada, self.hoje)
        self.entrar(self.coordenador)
        with mock.patch('agendamentos.views.reservas.data_sugerida_para_reservar', return_value=esperada):
            resposta = self.client.get(reverse('home'))
            atalho = self.client.get(reverse('home') + '?novo=1')
        self.assertEqual(resposta.context['form'].initial['data'], esperada)
        self.assertEqual(atalho.context['form'].initial['data'], esperada)


class SoOTurnoDoHorarioEscolhidoTest(BaseTestCase):
    """09/12/2026: a reserva aberta a partir de um horário (card Hoje, Agenda) mostra só o turno dele;
    pelo "Nova reserva" (sem horário), todos os turnos"""

    def test_com_horario_escolhido_marca_o_turno(self):
        self.entrar(self.professor)
        url = reverse('home') + f'?novo=1&data={self.amanha:%Y-%m-%d}&horario={self.tarde_1.pk}&ambiente={self.lab.pk}'
        html = self.client.get(url).content.decode()
        self.assertIn(f'data-so-turno="{self.tarde_1.turno}"', html)

    def test_nova_reserva_sem_horario_mostra_todos(self):
        self.entrar(self.professor)
        for url in (reverse('home'), reverse('home') + '?novo=1'):
            self.assertNotIn('data-so-turno', self.client.get(url).content.decode())
