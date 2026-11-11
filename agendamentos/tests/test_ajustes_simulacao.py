"""Ajustes achados na simulação da professora em produção: "Sáb" com acento,
rótulos que acionam os interruptores da Aparência"""
from datetime import date

from django.template import Context, Template
from django.urls import reverse

from ..templatetags.datas import dia_curto
from .base import BaseTestCase


class AjustesDaSimulacaoTests(BaseTestCase):
    def test_dia_curto_com_acento(self):
        self.assertEqual(dia_curto(date(2026, 10, 31)), 'Sáb')
        self.assertEqual(dia_curto(date(2026, 11, 2)), 'Seg')
        self.assertEqual(dia_curto(None), '')
        html = Template('{% load datas %}{{ d|dia_curto }}').render(Context({'d': date(2026, 11, 1)}))
        self.assertEqual(html, 'Dom')

    def test_rotulo_aciona_o_interruptor(self):
        self.client.force_login(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        for nome in ('tema', 'contraste', 'compacto'):
            self.assertIn(f'<label id="rotulo-{nome}-menu" for="interruptor-{nome}-menu">', html)
            self.assertIn(f'id="interruptor-{nome}-menu"', html)

    def test_filtros_do_relatorio_com_largura_minima(self):
        self.client.force_login(self.professor)
        self.assertContains(self.client.get(reverse('relatorios')), 'class="filtros filtros-5 filtros-relatorio"')


class AjustesDaSimulacaoDoAdminTests(BaseTestCase):
    """Achados na simulação do administrador: plurais sem "(s)", mensagem de bloqueio sem gênero,
    link da agenda pública só quando ela está ligada"""

    def test_plural(self):
        from ..utils import plural
        self.assertEqual(plural(1, 'reserva'), '1 reserva')
        self.assertEqual(plural(2, 'reserva'), '2 reservas')
        self.assertEqual(plural(0, 'turma'), '0 turmas')
        self.assertEqual(plural(3, 'horário já ocupado foi pulado', 'horários já ocupados foram pulados'),
                         '3 horários já ocupados foram pulados')

    def test_bloqueio_de_ambiente_sem_genero(self):
        from datetime import timedelta
        self.entrar(self.admin)
        dia = self.hoje + timedelta(days=30)
        resposta = self.client.post(reverse('lista_dias_sem_aula'),
                                    {'inicio': dia.isoformat(), 'descricao': 'Manutenção', 'ambiente': self.sala.pk},
                                    follow=True)
        self.assertContains(resposta, f'Bloqueio salvo: {self.sala.nome} em {dia:%d/%m/%Y}.')

    def test_link_da_agenda_publica_so_quando_ligada(self):
        from ..models import Configuracao
        Configuracao.objects.update_or_create(pk=1, defaults={'agenda_publica': False})
        self.entrar(self.admin)
        html = self.client.get(reverse('configuracoes')).content.decode()
        self.assertNotIn('href="/agenda-publica/"', html)
        self.assertIn('passa a funcionar quando você marcar e salvar', html)
        Configuracao.objects.filter(pk=1).update(agenda_publica=True)
        self.assertIn('href="/agenda-publica/"', self.client.get(reverse('configuracoes')).content.decode())


class TabelasDoAdminETurmaNovaTests(BaseTestCase):
    """Tabelas do admin sem rolagem dupla e mais largas; turma salva aparece destacada na lista"""

    def test_turma_salva_volta_destacada_na_pagina_certa(self):
        from ..models import Turma
        self.entrar(self.admin)
        ano = self.hoje.year
        for i in range(60):  # mais que uma página (50) no mesmo segmento
            Turma.objects.create(nome=f'A{i:02d}', segmento=self.em, ano=ano)
        resposta = self.client.post(reverse('nova_turma'), {'nome': 'ZZ1', 'segmento': self.em.pk, 'ano': ano, 'ativo': 'on'})
        nova = Turma.objects.get(nome='ZZ1', ano=ano)
        destino = f"{reverse('lista_turmas')}?ano={ano}&segmento={self.em.pk}&destaque={nova.pk}#turma-{nova.pk}"
        self.assertRedirects(resposta, destino, fetch_redirect_response=False)
        lista = self.client.get(destino)
        self.assertEqual(lista.context['pagina'].number, 2)
        self.assertContains(lista, f'<tr id="turma-{nova.pk}" class="linha-destaque">')

    def test_turma_inativa_salva_tambem_aparece(self):
        from ..models import Turma
        self.entrar(self.admin)
        self.client.post(reverse('nova_turma'), {'nome': 'ZZ2', 'segmento': self.em.pk, 'ano': self.hoje.year})
        nova = Turma.objects.get(nome='ZZ2')
        self.assertFalse(nova.ativo)
        lista = self.client.get(f"{reverse('lista_turmas')}?ano={self.hoje.year}&segmento={self.em.pk}&situacao=todas&destaque={nova.pk}")
        self.assertContains(lista, 'class="linha-destaque"')

    def test_paginas_de_tabela_mais_largas(self):
        self.entrar(self.admin)
        for nome in ('historico_alteracoes', 'registro_seguranca'):
            self.assertContains(self.client.get(reverse(nome)), 'pagina-estreita pagina-tabela')


class AjustesDaSimulacaoDaCoordenacaoTests(BaseTestCase):
    """Achados simulando a coordenação e o visitante"""

    def test_outro_professor_continua_vendo_so_reservado(self):
        from django.contrib.auth.models import Group, User
        reserva = self.criar_agendamento()
        outro = User.objects.create_user('outro@exemplo.invalid', 'outro@exemplo.invalid', 'x')
        outro.groups.add(Group.objects.get(name='Professores'))
        self.entrar(outro)
        html = self.client.get(reverse('disponibilidade'), {'data': reserva.data.isoformat()}).content.decode()
        self.assertNotIn(f'/agendamento/{reserva.pk}/editar/', html)
        self.assertIn('celula-reservada">Reservado', html)

    def test_recuperar_senha_diz_e_mail(self):
        html = self.client.get('/senha/recuperar/').content.decode()
        self.assertRegex(html, r'<label[^>]*>\s*E-mail')
