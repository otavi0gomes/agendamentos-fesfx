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
        return list(self.client.get(reverse('home'), parametros).context['agendamentos'])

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
        primeira = self.client.get(reverse('home'))
        self.assertContains(primeira, 'data-carregar-mais')
        resposta = self.client.get(reverse('home'), {'page': 2, 'parcial': 'lista'})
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
        resposta = self.client.get(reverse('home'))
        rapidos = {r['rotulo']: r for r in resposta.context['filtros_rapidos']}
        self.assertIn('Laboratório de Informática', rapidos)
        self.assertIn('periodo=semana', rapidos['Esta semana']['url'])
        ligado = self.client.get(reverse('home'), {'periodo': 'semana'})
        semana = next(r for r in ligado.context['filtros_rapidos'] if r['rotulo'] == 'Esta semana')
        self.assertTrue(semana['ativo'])
        self.assertNotIn('periodo=', semana['url'])

    def test_busca_sempre_visivel_e_atalhos(self):
        resposta = self.client.get(reverse('home'))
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
            self.assertContains(resposta, '1 no Laboratório de Informática')

    def test_coordenacao_ve_o_total_da_escola(self):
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
        self.assertContains(self.client.get(reverse('home')), 'data-lote-caixa')
        self.client.post(reverse('acoes_em_lote'), {'acao': 'excluir', 'ids': [f'{self.a.pk},{self.b.pk}']})
        self.assertEqual(list(Agendamento.objects.all()), [self.c])
        self.assertEqual(HistoricoReserva.objects.filter(acao=HistoricoReserva.EXCLUIDA).count(), 2)
        self.assertIn('desfazer_exclusao', self.client.session)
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
