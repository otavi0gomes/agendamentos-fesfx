"""Página Reservas: dias, séries agrupadas, visão compacta, carregar mais, filtros rápidos, lote e números"""
import uuid
from datetime import timedelta

from django.core import mail
from django.urls import reverse

from ..models import Agendamento, HistoricoReserva
from .base import BaseTestCase


class ListaTests(BaseTestCase):
    def setUp(self):
        self.client.force_login(self.professor)

    def itens(self, **parametros):
        return list(self.client.get(reverse('reservas'), parametros).context['agendamentos'])

    def test_serie_semanal_aparece_uma_vez_com_as_datas(self):
        serie = uuid.uuid4()
        datas = [self.amanha + timedelta(weeks=n) for n in range(3)]
        for data in datas:
            self.criar_agendamento(data=data, serie=serie, recorrencia=Agendamento.SEMANAL)
        itens = self.itens()
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0].serie_datas, datas)
        self.assertContains(self.client.get(reverse('home')), '3 vezes')

    def test_varios_horarios_no_mesmo_dia_nao_se_juntam(self):
        serie = uuid.uuid4()
        self.criar_agendamento(horario=self.manha_1, serie=serie)
        self.criar_agendamento(horario=self.manha_2, serie=serie)
        self.assertEqual(len(self.itens()), 2)

    def test_visao_lista_fica_guardada(self):
        self.criar_agendamento()
        resposta = self.client.get(reverse('home'), {'visao': 'lista'})
        self.assertContains(resposta, 'class="tabela tabela-reservas"')
        self.assertContains(self.client.get(reverse('home')), 'class="tabela tabela-reservas"')
        self.assertNotContains(self.client.get(reverse('home'), {'visao': 'cards'}), 'tabela-reservas')

    def test_carregar_mais_devolve_so_a_proxima_pagina(self):
        for n in range(14):
            self.criar_agendamento(data=self.amanha + timedelta(days=n // 6 * 7), horario=self.manha_1 if n % 2 else self.manha_2,
                                   ambiente=[self.lab, self.sala, self.anfiteatro][n % 3], usuario=self.professor)
        primeira = self.client.get(reverse('reservas'))
        self.assertContains(primeira, 'data-carregar-mais')
        resposta = self.client.get(reverse('reservas'), {'page': 2, 'parcial': 'lista'})
        self.assertEqual(resposta['X-Lista-Parcial'], '1')
        self.assertNotContains(resposta, '<html')
        self.assertContains(resposta, 'class="dia-reservas"')

    def test_periodo_semana_e_mes(self):
        dentro = self.criar_agendamento(data=self.amanha)
        fora = self.criar_agendamento(data=self.hoje + timedelta(days=20), horario=self.manha_2)
        semana = self.itens(periodo='semana')
        self.assertIn(dentro, semana)
        self.assertNotIn(fora, semana)
        mes = self.itens(periodo='mes')
        self.assertEqual(all(a.data.month == self.hoje.month for a in mes), True)

    def test_filtros_rapidos_ligam_e_desligam(self):
        resposta = self.client.get(reverse('reservas'))
        rapidos = {r['rotulo']: r for r in resposta.context['filtros_rapidos']}
        self.assertIn('Laboratório de Informática', rapidos)
        self.assertIn('periodo=semana', rapidos['Esta semana']['url'])
        ligado = self.client.get(reverse('reservas'), {'periodo': 'semana'})
        semana = next(r for r in ligado.context['filtros_rapidos'] if r['rotulo'] == 'Esta semana')
        self.assertTrue(semana['ativo'])
        self.assertNotIn('periodo=', semana['url'])

    def test_busca_sempre_visivel_e_atalhos(self):
        self.criar_agendamento()  # a busca só aparece para quem tem alguma reserva
        resposta = self.client.get(reverse('reservas'))
        self.assertContains(resposta, 'id="busca"')
        self.assertContains(resposta, 'atalho: /')
        self.assertContains(resposta, 'js/reservas.js')


class TopoTests(BaseTestCase):
    def test_professor_ve_o_uso_do_mes(self):
        self.criar_agendamento(data=self.amanha)
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, 'Este mês')
        if self.amanha.month == self.hoje.month:
            self.assertEqual(resposta.context['total_mes'], 1)
            self.assertContains(resposta, '1 · Laboratório de Informática')

    def test_coordenacao_ve_o_total_da_escola(self):
        self.criar_agendamento()  # sem nenhuma reserva os números não aparecem
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('home')), 'Futuras')

    def test_proxima_aula_abre_a_reserva(self):
        reserva = self.criar_agendamento(data=self.amanha)
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, f'href="{reverse("editar_agendamento", args=[reserva.pk])}"\n      data-editar-na-pagina')

    def test_exportar_e_repetir_ficam_no_menu_mais(self):
        self.criar_agendamento()
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        html = resposta.content.decode()
        menu = html.split('class="menu-mais-lista"')[1].split('</details>')[0]
        self.assertIn('Exportar PDF', menu)
        self.assertIn('Repetir a última reserva', menu)

    def test_no_celular_o_menu_de_tres_pontos_some(self):
        import re
        from .base import css_completo
        # A última regra do menu nas telas de celular é a que vale (os arquivos carregam em ordem)
        celular = '\n'.join(re.findall(r'@media \(max-width: 640px\) \{(.*?)\n\}', css_completo(), re.S))
        regras = re.findall(r'\.acoes-reservas \.menu-mais \{ display: (\w+); \}', celular)
        self.assertEqual(regras[-1:], ['none'])
        # O ☰ do topo também some no celular (a barra de baixo faz o papel dele)
        self.assertIn('.topo .botao-menu, .topo .menu { display: none; }', celular)
        # No computador, continua lá
        self.client.force_login(self.professor)
        self.assertContains(self.client.get(reverse('reservas')), 'data-menu-mais')


class LoteTests(BaseTestCase):
    def setUp(self):
        self.a = self.criar_agendamento(horario=self.manha_1)
        self.b = self.criar_agendamento(horario=self.manha_2)
        self.c = self.criar_agendamento(horario=self.manha_3, usuario=self.outro_professor)

    def test_so_administrador_ve_e_usa(self):
        self.client.force_login(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), 'data-lote-caixa')
        resposta = self.client.post(reverse('acoes_em_lote'), {'acao': 'excluir', 'ids': [self.a.pk]})
        self.assertEqual(resposta.status_code, 403)
        self.assertTrue(Agendamento.objects.filter(pk=self.a.pk).exists())

    def test_excluir_em_lote_registra_e_permite_desfazer(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('reservas')), 'data-lote-caixa')
        self.client.post(reverse('acoes_em_lote'), {'acao': 'excluir', 'ids': [f'{self.a.pk},{self.b.pk}']})
        self.assertEqual(list(Agendamento.objects.all()), [self.c])
        self.assertEqual(HistoricoReserva.objects.filter(acao=HistoricoReserva.EXCLUIDA).count(), 2)
        from django.core.cache import cache
        self.assertIsNotNone(cache.get(f'desfazer-exclusao:{self.admin.pk}'))
        self.assertEqual(len(mail.outbox), 1)  # um e-mail para o dono, com as duas

    def test_passar_em_lote_para_outro_professor(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('acoes_em_lote'), {'acao': 'transferir', 'para': self.outro_professor.pk,
                                                    'ids': [self.a.pk, self.b.pk, self.c.pk]})
        self.assertEqual(Agendamento.objects.filter(usuario=self.outro_professor).count(), 3)
        self.a.refresh_from_db()
        self.assertEqual(self.a.professor, 'Bruno')
        self.assertEqual(HistoricoReserva.objects.filter(acao=HistoricoReserva.TRANSFERIDA).count(), 2)
        destinos = sorted(m.to[0] for m in mail.outbox)
        self.assertEqual(destinos, sorted([self.outro_professor.email, self.professor.email]))

    def test_passar_sem_professor_valido(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('acoes_em_lote'), {'acao': 'transferir', 'para': self.sem_permissao.pk, 'ids': [self.a.pk]})
        self.a.refresh_from_db()
        self.assertEqual(self.a.usuario, self.professor)


class MelhoriasDaTelaReservasTest(BaseTestCase):
    """Tela Reservas mais enxuta: ajuda antes do card Hoje, nada de zeros nem busca vazia,
    card Hoje só com o turno atual, "já começou" e exemplo de busca por papel"""

    def html(self, usuario, pagina='home', **params):
        self.entrar(usuario)
        return self.client.get(reverse(pagina), params).content.decode()

    def test_quem_ainda_nao_reservou_ve_o_card_hoje_sem_zeros(self):
        html = self.html(self.professor)
        self.assertNotIn('id="titulo-como-reservar"', html)  # o tutorial explica como reservar
        self.assertIn('id="card-hoje-titulo"', html)
        self.assertNotIn('aria-label="Resumo"', html)
        self.assertNotIn('id="busca"', html)
        self.assertIn('Minhas próximas reservas', html)

    def test_com_reservas_aparecem_numeros_e_busca(self):
        self.criar_agendamento()
        html = self.html(self.professor)
        self.assertIn('aria-label="Resumo"', html)
        self.assertNotIn('id="titulo-como-reservar"', html)
        # A busca fica na página Reservas
        self.assertNotIn('id="busca"', html)
        self.assertIn('id="busca"', self.html(self.professor, pagina='reservas'))

    def test_reserva_so_no_passado_mantem_a_busca(self):
        from datetime import timedelta
        self.criar_agendamento(data=self.hoje - timedelta(days=7))
        html = self.html(self.professor, pagina='reservas')
        self.assertIn('id="busca"', html)

    def test_card_hoje_mostra_so_o_turno_atual(self):
        html = self.html(self.professor)  # relógio dos testes: quarta, 06:30 (manhã)
        card = html.split('id="card-hoje-titulo"')[1].split('</section>')[0]
        self.assertIn('data-alternar-turnos', card)
        self.assertIn('Ver todos os turnos', card)
        self.assertRegex(card, r'data-situacao="\w+">\s*<span class="card-hoje-turno-nome turno-MATUTINO')
        self.assertRegex(card, r'data-outro-turno>\s*<span class="card-hoje-turno-nome turno-VESPERTINO')
        self.assertNotIn('Agenda completa', card)

    def test_turno_atual_e_o_primeiro_que_nao_acabou(self):
        from datetime import datetime
        from unittest import mock
        from django.utils import timezone
        tarde = timezone.make_aware(datetime.combine(timezone.localdate(), self.tarde_1.inicio)) - timezone.timedelta(minutes=30)
        self.entrar(self.professor)
        with mock.patch('django.utils.timezone.now', return_value=tarde):
            card = self.client.get(reverse('home')).context['card_hoje']
        self.assertEqual(card['turno_atual'], 'VESPERTINO')

    def test_exemplo_da_busca_por_papel(self):
        self.criar_agendamento()
        self.assertNotIn('Buscar turma, aula, professor', self.html(self.professor, pagina='reservas'))
        self.assertIn('Buscar turma, aula, professor ou ambiente', self.html(self.coordenador, pagina='reservas', todos='1'))


class ReservasNoCelularTest(BaseTestCase):
    """Página Reservas no celular: card Hoje compacto, próximo livre destacado na linha,
    sem botão "+ Nova reserva" repetido e sem a troca Cards / Lista quando a lista está vazia"""

    def html(self, usuario, pagina='home'):
        self.entrar(usuario)
        return self.client.get(reverse(pagina)).content.decode()

    def test_titulo_do_card_mostra_o_turno_atual(self):
        html = self.html(self.professor)  # relógio dos testes: quarta, 06:30 (manhã)
        self.assertIn('<span class="card-hoje-titulo-turno"> · Matutino</span>', html)

    def test_proximo_livre_fica_so_no_computador_e_ganha_destaque_na_linha(self):
        html = self.html(self.professor)
        self.assertIn('card-hoje-proximo so-computador', html)
        card = html.split('id="card-hoje-colunas"')[1].split('</section>')[0]
        self.assertEqual(card.count('card-hoje-o-proximo'), 1)
        # "próximo" no primeiro horário livre de cada ambiente (às 06:30 nenhum começou)
        self.assertEqual(card.count('<small class="card-hoje-tag-proximo">próximo</small>'), 3)

    def test_botao_do_topo_pode_sumir_no_celular(self):
        self.assertIn('botao-nova-topo', self.html(self.professor))

    def test_troca_cards_lista_so_com_reservas(self):
        self.assertNotIn('seletor-visao', self.html(self.professor, pagina='reservas'))
        self.criar_agendamento()
        self.assertIn('class="seletor seletor-visao" data-visao="cards"', self.html(self.professor, pagina='reservas'))


class ListaVaziaTest(BaseTestCase):
    """docs/REGRAS.md, Página Reservas: a mensagem da lista vazia acompanha o que se está vendo"""

    def test_professor_ve_que_nao_tem_reservas_e_o_atalho_da_agenda(self):
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        self.assertIn('Você não tem reservas futuras', html)
        self.assertIn('Ver horários livres na Agenda', html)
        # O "+ Nova reserva" fica só no topo (e na barra do celular), sem repetir na lista
        lista = html[html.index('id="titulo-lista"'):]
        self.assertNotIn('+ Nova reserva', lista[:lista.index('</section>')])

    def test_administrador_vendo_a_escola(self):
        self.entrar(self.admin)
        html = self.client.get(reverse('home')).content.decode()
        self.assertIn('Nenhuma reserva futura na escola', html)
        self.assertNotIn('Você não tem reservas futuras', html)
        self.assertIn('Você não tem reservas futuras', self.client.get(reverse('home'), {'todos': '0'}).content.decode())

    def test_com_filtro_oferece_limpar(self):
        self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.get(reverse('reservas'), {'busca': 'nada-assim'})
        self.assertContains(resposta, 'Nada corresponde aos filtros')
        self.assertContains(resposta, 'Limpar filtros')


class BuscaNoCelularTest(BaseTestCase):
    """No celular a busca some com a lista vazia e sem filtro (a classe busca-sem-lista, escondida pelo CSS)"""

    def test_so_reservas_passadas_marca_a_busca(self):
        self.criar_agendamento(data=self.hoje - timedelta(days=3))
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('reservas')), 'busca-reservas busca-sem-lista')

    def test_com_reserva_futura_ou_filtro_a_busca_fica(self):
        self.criar_agendamento()
        self.entrar(self.professor)
        self.assertNotContains(self.client.get(reverse('reservas')), 'busca-sem-lista')
        self.assertNotContains(self.client.get(reverse('reservas'), {'busca': 'nada-assim'}), 'busca-sem-lista')
