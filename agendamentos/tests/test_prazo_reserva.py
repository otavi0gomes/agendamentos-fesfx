"""Prazo para o professor reservar (docs/REGRAS.md, "Prazo para reservar"): de manhã, um horário de antecedência
e a primeira aula até as 18h da véspera; à tarde, até as 9h30 do dia. Depois disso, a reserva vira pedido para a
Tecnologia Educacional."""
from datetime import datetime, time, timedelta
from unittest import mock

from django.conf import settings
from django.contrib.auth.models import Group
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from ..models import Agendamento, HistoricoReserva, Horario
from ..prazo_reserva import limite_sem_aprovacao, precisa_aprovacao
from .base import BaseTestCase


def momento(data, hora, minuto=0):
    return timezone.make_aware(datetime.combine(data, time(hora, minuto)))


class LimiteTest(BaseTestCase):
    def test_um_horario_de_antecedencia_e_a_primeira_aula_ate_as_18h_da_vespera(self):
        dia = self.daqui_5
        # 07:50: até 5 minutos depois de a aula das 07:00 começar
        self.assertEqual(limite_sem_aprovacao(dia, self.manha_2), momento(dia, 7, 5))
        self.assertEqual(limite_sem_aprovacao(dia, self.manha_3), momento(dia, 7, 55))
        # 07:00 (a primeira do dia): até as 18:00 da véspera
        self.assertEqual(limite_sem_aprovacao(dia, self.manha_1), momento(dia - timedelta(days=1), 18))

    def test_tarde_todas_as_aulas_ate_as_9h30_do_dia(self):
        dia = self.daqui_5
        tarde = list(Horario.objects.filter(ativo=True, turno=Horario.VESPERTINO).order_by('inicio'))
        self.assertGreater(len(tarde), 1)
        for horario in tarde:
            self.assertEqual(limite_sem_aprovacao(dia, horario), momento(dia, 9, 30))
        ultima = tarde[-1]
        self.assertFalse(precisa_aprovacao(self.professor, dia, ultima, momento(dia, 9, 30)))
        self.assertTrue(precisa_aprovacao(self.professor, dia, ultima, momento(dia, 9, 31)))
        # Na véspera (ou antes), a tarde é reservada a qualquer hora
        self.assertFalse(precisa_aprovacao(self.professor, dia, self.tarde_1, momento(dia - timedelta(days=1), 22)))

    def test_noite_segue_a_conta_de_um_horario_de_antecedencia(self):
        dia = self.daqui_5
        ultima_da_tarde = Horario.objects.filter(ativo=True, turno=Horario.VESPERTINO).order_by('inicio').last()
        esperado = momento(dia, ultima_da_tarde.inicio.hour, ultima_da_tarde.inicio.minute) + timedelta(minutes=5)
        self.assertEqual(limite_sem_aprovacao(dia, self.noite_1, Horario.objects.filter(ativo=True)), esperado)

    def test_so_o_professor_passa_pelo_prazo(self):
        dia = self.daqui_5
        depois = momento(dia, 7, 6)
        self.assertTrue(precisa_aprovacao(self.professor, dia, self.manha_2, depois))
        self.assertFalse(precisa_aprovacao(self.professor, dia, self.manha_2, momento(dia, 7, 4)))
        self.assertFalse(precisa_aprovacao(self.coordenador, dia, self.manha_2, depois))
        self.assertFalse(precisa_aprovacao(self.admin, dia, self.manha_2, depois))


class PedidoTest(BaseTestCase):
    def setUp(self):
        self.tecnico = self.criar_usuario('tec', first_name='Tina')
        grupo, _ = Group.objects.get_or_create(name=settings.GRUPO_TECNOLOGIA)
        self.tecnico.groups.add(grupo)

    def reservar(self, quando, horario, usuario=None):
        # Entra já no momento simulado (a sessão de 8 horas não pode vencer pela mudança de relógio)
        with mock.patch('django.utils.timezone.now', return_value=quando):
            self.entrar(usuario or self.professor)
            return self.client.post(reverse('home'), self.dados_formulario(data=self.daqui_5.isoformat(),
                                                                          horario=horario.pk), follow=True)

    def test_depois_do_prazo_vira_pedido_e_a_equipe_e_avisada(self):
        resposta = self.reservar(momento(self.daqui_5, 7, 10), self.manha_2)
        reserva = Agendamento.objects.get()
        self.assertTrue(reserva.aguardando_aprovacao)
        self.assertContains(resposta, 'Pedido enviado')
        self.assertTrue(any(self.tecnico.email in m.to and 'Pedido de reserva' in m.subject for m in mail.outbox))

    def test_dentro_do_prazo_e_reserva_normal(self):
        self.reservar(momento(self.daqui_5, 7, 0), self.manha_2)
        self.assertFalse(Agendamento.objects.get().aguardando_aprovacao)

    def test_primeira_aula_do_dia_depois_das_18h_da_vespera(self):
        vespera = self.daqui_5 - timedelta(days=1)
        self.reservar(momento(vespera, 17, 59), self.manha_1)
        self.assertFalse(Agendamento.objects.get().aguardando_aprovacao)
        Agendamento.objects.all().delete()
        self.reservar(momento(vespera, 18, 1), self.manha_1)
        self.assertTrue(Agendamento.objects.get().aguardando_aprovacao)

    def test_tarde_depois_das_9h30_vira_pedido(self):
        self.reservar(momento(self.daqui_5, 9, 29), self.tarde_1)
        self.assertFalse(Agendamento.objects.get().aguardando_aprovacao)
        Agendamento.objects.all().delete()
        resposta = self.reservar(momento(self.daqui_5, 9, 45), self.tarde_1)
        self.assertTrue(Agendamento.objects.get().aguardando_aprovacao)
        self.assertContains(resposta, 'à tarde, até as 9h30 do dia')

    def test_coordenacao_nao_precisa_de_aprovacao(self):
        self.reservar(momento(self.daqui_5, 7, 30), self.manha_2, self.coordenador)
        self.assertFalse(Agendamento.objects.get().aguardando_aprovacao)

    def test_painel_avisa_e_leva_a_pagina_reservas_para_aprovacao(self):
        self.criar_agendamento(horario=self.manha_2, aguardando_aprovacao=True)
        self.criar_agendamento(horario=self.manha_3, aguardando_aprovacao=True)
        self.entrar(self.tecnico)
        painel = self.client.get(reverse('painel_controle')).content.decode()
        self.assertIn('2 reservas para aprovação', painel)
        self.assertIn(reverse('reservas_para_aprovacao'), painel)
        # Os botões de responder ficam só na página própria
        self.assertNotIn('name="acao" value="aprovar"', painel)
        # O card fica acima dos chamados (fora da parte que se atualiza) e vem também na resposta parcial
        self.assertLess(painel.index('data-bloco-pedidos'), painel.index('titulo-chamados-painel'))
        self.assertEqual(painel.count('data-bloco-pedidos'), 1)
        parcial = self.client.get(reverse('painel_controle'), headers={'X-Painel-Parcial': '1'}).content.decode()
        self.assertEqual(parcial.count('data-bloco-pedidos'), 1)
        self.assertIn('2 reservas para aprovação', parcial)
        self.assertIn('Ver e responder', parcial)

    def test_numero_do_botao_painel_soma_os_pedidos_para_quem_aprova(self):
        from ..models import Chamado, SalaDeAula
        sala = SalaDeAula.objects.create(nome='Sala 9')
        Chamado.objects.create(sala=sala, tipo='projetor', descricao='Não liga')
        self.criar_agendamento(horario=self.manha_2, aguardando_aprovacao=True)
        self.entrar(self.tecnico)
        html = self.client.get(reverse('reservas')).content.decode()
        self.assertIn('aria-label="1 chamado em aberto e 1 reserva para aprovação"', html)
        self.assertIn('data-contador-chamados aria-label="1 chamado em aberto e 1 reserva para aprovação">2</span>', html)
        # A coordenação não responde: o número é só dos chamados
        self.entrar(self.coordenador)
        html = self.client.get(reverse('reservas')).content.decode()
        self.assertIn('data-contador-chamados aria-label="1 chamado em aberto">1</span>', html)

    def test_sino_mostra_reservas_para_aprovacao_e_chamados(self):
        from ..models import Chamado, SalaDeAula
        sala = SalaDeAula.objects.create(nome='Sala 9')
        Chamado.objects.create(sala=sala, tipo='projetor', descricao='Não liga')
        Chamado.objects.create(sala=sala, tipo='internet', descricao='Sem rede')
        self.criar_agendamento(horario=self.manha_2, aguardando_aprovacao=True)
        self.entrar(self.tecnico)
        self.assertContains(self.client.get(reverse('reservas')), 'data-sino')
        dados = self.client.get(reverse('api_pendencias')).json()
        self.assertEqual(dados['total'], 2)
        self.assertEqual([(i['tipo'], i['texto'], i['url']) for i in dados['itens']], [
            ('pedido', '1 reserva para aprovação', reverse('reservas_para_aprovacao')),
            ('chamado', '2 chamados em aberto', reverse('painel_controle')),
        ])
        # A coordenação vê os chamados, mas não responde os pedidos
        self.entrar(self.coordenador)
        tipos = [i['tipo'] for i in self.client.get(reverse('api_pendencias')).json()['itens']]
        self.assertIn('chamado', tipos)
        self.assertNotIn('pedido', tipos)
        # O professor não vê nenhum dos dois
        self.entrar(self.professor)
        tipos = [i['tipo'] for i in self.client.get(reverse('api_pendencias')).json()['itens']]
        self.assertFalse({'pedido', 'chamado'} & set(tipos))

    def test_pagina_tem_mostrar_na_agenda(self):
        pedido = self.criar_agendamento(data=self.daqui_5, horario=self.manha_2, aguardando_aprovacao=True)
        self.entrar(self.tecnico)
        pagina = self.client.get(reverse('reservas_para_aprovacao')).content.decode()
        self.assertIn('Mostrar na agenda', pagina)
        self.assertIn(f'?data={self.daqui_5:%Y-%m-%d}&amp;ambiente={pedido.ambiente_id}#pedido-{pedido.pk}', pagina)

    def test_aprovar_e_recusar_na_agenda_grade_e_classica(self):
        pedido = self.criar_agendamento(data=self.daqui_5, horario=self.manha_2, aguardando_aprovacao=True)
        self.entrar(self.tecnico)
        acao = reverse('responder_pedido', args=[pedido.pk])
        for visao in ('grade', 'classica'):
            endereco = f"{reverse('disponibilidade')}?data={self.daqui_5:%Y-%m-%d}&ambiente={pedido.ambiente_id}&visao={visao}"
            html = self.client.get(endereco).content.decode()
            self.assertIn(f'id="pedido-{pedido.pk}"', html, visao)
            self.assertIn(acao, html, visao)
            self.assertIn('aguardando aprovação', html, visao)
            # A Tecnologia Educacional (sem ver tudo) vê quem pediu, para decidir
            self.assertIn(pedido.professor, html, visao)
        # Aprovar na Agenda volta para a mesma Agenda
        voltar = f"{reverse('disponibilidade')}?data={self.daqui_5:%Y-%m-%d}#pedido-{pedido.pk}"
        resposta = self.client.post(acao, {'acao': 'aprovar', 'voltar': voltar})
        self.assertEqual(resposta.url, voltar)
        pedido.refresh_from_db()
        self.assertFalse(pedido.aguardando_aprovacao)
        # Endereço de fora não é seguido
        outro = self.criar_agendamento(data=self.daqui_5, horario=self.manha_3, aguardando_aprovacao=True)
        resposta = self.client.post(reverse('responder_pedido', args=[outro.pk]),
                                    {'acao': 'recusar', 'voltar': 'https://exemplo.invalid/'})
        self.assertEqual(resposta.url, reverse('reservas_para_aprovacao'))
        self.assertFalse(Agendamento.objects.filter(pk=outro.pk).exists())

    def test_agenda_sem_botoes_para_coordenacao_e_professor(self):
        pedido = self.criar_agendamento(data=self.daqui_5, horario=self.manha_2, aguardando_aprovacao=True)
        acao = reverse('responder_pedido', args=[pedido.pk])
        for usuario in (self.coordenador, self.outro_professor):
            self.entrar(usuario)
            for visao in ('grade', 'classica'):
                html = self.client.get(f"{reverse('disponibilidade')}?data={self.daqui_5:%Y-%m-%d}"
                                       f"&ambiente={pedido.ambiente_id}&visao={visao}").content.decode()
                self.assertNotIn(acao, html, (usuario, visao))

    def test_consulta_periodica_traz_os_pedidos_novos_para_o_som(self):
        antigo = self.criar_agendamento(horario=self.manha_2, aguardando_aprovacao=True)
        novo = self.criar_agendamento(horario=self.manha_3, aguardando_aprovacao=True)
        self.entrar(self.tecnico)
        dados = self.client.get(reverse('api_chamados_novos')).json()
        self.assertEqual((dados['pedidos'], dados['maior_pedido'], dados['pedidos_novos']), (2, novo.pk, []))
        dados = self.client.get(reverse('api_chamados_novos'), {'desde_pedido': antigo.pk}).json()
        self.assertEqual([p['numero'] for p in dados['pedidos_novos']], [novo.pk])
        self.assertIn(novo.ambiente.nome, dados['pedidos_novos'][0]['aviso'])
        # Para a coordenação, a consulta não traz pedidos (nem toca)
        self.entrar(self.coordenador)
        dados = self.client.get(reverse('api_chamados_novos'), {'desde_pedido': 0}).json()
        self.assertEqual((dados['pedidos'], dados['pedidos_novos']), (0, []))

    def test_painel_sem_pedidos_nao_mostra_o_aviso(self):
        self.entrar(self.tecnico)
        painel = self.client.get(reverse('painel_controle')).content.decode()
        self.assertNotIn('para aprovação</strong>', painel)
        # O botão do cabeçalho leva à página mesmo sem pedidos
        self.assertIn(reverse('reservas_para_aprovacao'), painel)
        pagina = self.client.get(reverse('reservas_para_aprovacao'))
        self.assertContains(pagina, 'Reservas para aprovação')
        self.assertContains(pagina, 'Nenhuma reserva esperando aprovação.')

    def test_submenu_chamados_e_reservas_no_painel(self):
        self.criar_agendamento(horario=self.manha_2, aguardando_aprovacao=True)
        self.entrar(self.tecnico)
        for nome, ativa in (('painel_controle', 'Chamados'), ('reservas_para_aprovacao', 'Reservas para aprovação')):
            html = self.client.get(reverse(nome)).content.decode()
            self.assertIn('aria-label="Painel de controle"', html, nome)
            self.assertIn(f'href="{reverse("painel_controle")}"', html, nome)
            self.assertIn(f'href="{reverse("reservas_para_aprovacao")}"', html, nome)
            self.assertIn(f'aria-current="page">{ativa}', html, nome)
            self.assertIn('aria-label="1 esperando">1</span>', html, nome)  # quantas reservas esperam

    def test_professor_nao_abre_reservas_para_aprovacao(self):
        self.entrar(self.professor)
        self.assertEqual(self.client.get(reverse('reservas_para_aprovacao')).status_code, 403)

    def test_aprovar_e_recusar_na_pagina_reservas_para_aprovacao(self):
        pedido = self.criar_agendamento(horario=self.manha_2, aguardando_aprovacao=True)
        outro = self.criar_agendamento(horario=self.manha_3, aguardando_aprovacao=True)
        self.entrar(self.tecnico)
        pagina = self.client.get(reverse('reservas_para_aprovacao')).content.decode()
        self.assertIn(reverse('responder_pedido', args=[pedido.pk]), pagina)
        resposta = self.client.post(reverse('responder_pedido', args=[pedido.pk]), {'acao': 'aprovar'})
        self.assertRedirects(resposta, reverse('reservas_para_aprovacao'))
        pedido.refresh_from_db()
        self.assertFalse(pedido.aguardando_aprovacao)
        self.client.post(reverse('responder_pedido', args=[outro.pk]), {'acao': 'recusar', 'motivo': 'Sala ocupada'})
        self.assertFalse(Agendamento.objects.filter(pk=outro.pk).exists())
        self.assertTrue(HistoricoReserva.objects.filter(acao=HistoricoReserva.EXCLUIDA, detalhes__contains='Sala ocupada').exists())
        self.assertTrue(any('não aprovada' in m.subject for m in mail.outbox))

    def test_so_tecnologia_e_administrador_respondem(self):
        pedido = self.criar_agendamento(horario=self.manha_2, aguardando_aprovacao=True)
        self.entrar(self.coordenador)
        self.assertEqual(self.client.post(reverse('responder_pedido', args=[pedido.pk]), {'acao': 'aprovar'}).status_code, 403)
        # A coordenação vê o pedido na página Reservas para aprovação, sem os botões
        pagina = self.client.get(reverse('reservas_para_aprovacao')).content.decode()
        self.assertIn('Aguardando a Tecnologia Educacional', pagina)
        self.assertNotIn('name="acao" value="aprovar"', pagina)

    def test_pedido_sem_resposta_sai_quando_a_aula_acaba(self):
        ontem = self.hoje - timedelta(days=1)
        pedido = self.criar_agendamento(data=ontem, horario=self.manha_2, aguardando_aprovacao=True)
        self.entrar(self.tecnico)
        self.client.get(reverse('painel_controle'))
        self.assertFalse(Agendamento.objects.filter(pk=pedido.pk).exists())

    def test_etiqueta_aguardando_aprovacao_para_o_professor(self):
        self.criar_agendamento(horario=self.manha_2, aguardando_aprovacao=True)
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('reservas')), 'Aguardando aprovação')


class SemListaDeEsperaTest(BaseTestCase):
    def test_nao_ha_mais_avise_me_nem_o_prazo_nas_configuracoes(self):
        for h in Horario.objects.filter(ativo=True, turno=Horario.MATUTINO):
            self.criar_agendamento(data=self.hoje, horario=h)
        self.entrar(self.outro_professor)
        self.assertNotContains(self.client.get(reverse('home')), 'Avise-me')
        self.entrar(self.admin)
        self.assertNotContains(self.client.get(reverse('configuracoes')), 'lista de espera')
