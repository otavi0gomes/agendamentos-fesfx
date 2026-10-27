"""Troca de horário entre professores e ligar os computadores antes da aula (Wake-on-LAN)"""
from datetime import datetime, timedelta
from unittest import mock

from django.core import mail
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from ..models import Agendamento, Ambiente, Configuracao, HistoricoReserva, PedidoTroca
from ..services import trocas, wol
from .base import BaseTestCase


class TrocaTests(BaseTestCase):
    def setUp(self):
        # Ana (professor) tem o 1º horário no laboratório; Bruno, o 2º na sala invertida
        self.minha = self.criar_agendamento(horario=self.manha_1, turma='1A', aula='Python')
        self.dele = self.criar_agendamento(usuario=self.outro_professor, professor='Bruno', ambiente=self.sala,
                                           horario=self.manha_2, turma='3C', aula='Química')

    def propor(self, **campos):
        dados = {'oferecida': self.minha.pk, 'recado': 'preciso da sala'}
        dados.update(campos)
        return self.client.post(reverse('propor_troca', args=[self.dele.pk]), dados)

    def test_agenda_mostra_propor_troca_so_nas_reservas_dos_outros(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, reverse('propor_troca', args=[self.dele.pk]))
        self.assertNotContains(resposta, reverse('propor_troca', args=[self.minha.pk]))

    def test_pagina_lista_minhas_reservas_sem_mostrar_o_dono(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('propor_troca', args=[self.dele.pk]))
        self.assertContains(resposta, f'value="{self.minha.pk}"')
        self.assertNotContains(resposta, 'Bruno')
        self.assertNotContains(resposta, 'Química')

    def test_propor_cria_o_pedido_e_avisa(self):
        self.entrar(self.professor)
        mail.outbox.clear()
        resposta = self.propor()
        self.assertEqual(resposta.status_code, 302)
        pedido = PedidoTroca.objects.get()
        self.assertEqual((pedido.solicitante, pedido.destinatario, pedido.recado),
                         (self.professor, self.outro_professor, 'preciso da sala'))
        self.assertEqual([m.to for m in mail.outbox], [[self.outro_professor.email]])
        self.assertIn('trocar de horário', mail.outbox[0].subject)
        # Bruno vê o pedido na página Reservas; Ana vê o enviado
        self.entrar(self.outro_professor)
        self.assertContains(self.client.get(reverse('home')), reverse('responder_troca', args=[pedido.pk]))
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('home')), reverse('cancelar_troca', args=[pedido.pk]))

    def test_aceitar_troca_dia_horario_e_ambiente(self):
        self.entrar(self.professor)
        self.propor()
        pedido = PedidoTroca.objects.get()
        self.entrar(self.outro_professor)
        mail.outbox.clear()
        self.client.post(reverse('responder_troca', args=[pedido.pk]), {'acao': 'aceitar'})
        self.minha.refresh_from_db()
        self.dele.refresh_from_db()
        # Cada reserva continua com a turma, a aula e o dono; o lugar trocou
        self.assertEqual((self.minha.ambiente, self.minha.horario, self.minha.usuario, self.minha.aula),
                         (self.sala, self.manha_2, self.professor, 'Python'))
        self.assertEqual((self.dele.ambiente, self.dele.horario, self.dele.usuario, self.dele.aula),
                         (self.lab, self.manha_1, self.outro_professor, 'Química'))
        self.assertEqual((self.minha.vaga, self.dele.vaga), (1, 1))
        self.assertEqual(PedidoTroca.objects.get().situacao, PedidoTroca.ACEITA)
        self.assertEqual(HistoricoReserva.objects.filter(acao=HistoricoReserva.TROCADA).count(), 2)
        self.assertEqual([m.to for m in mail.outbox], [[self.professor.email]])
        self.assertIn('aceita', mail.outbox[0].subject)

    def test_trocar_no_mesmo_dia_e_ambiente(self):
        outra = self.criar_agendamento(usuario=self.outro_professor, professor='Bruno', horario=self.manha_3)
        pedido = trocas.propor(self.professor, self.minha, outra)
        trocas.aceitar(pedido, self.outro_professor)
        self.minha.refresh_from_db()
        outra.refresh_from_db()
        self.assertEqual((self.minha.horario, outra.horario), (self.manha_3, self.manha_1))

    def test_recusar_e_cancelar(self):
        pedido = trocas.propor(self.professor, self.minha, self.dele)
        self.entrar(self.outro_professor)
        mail.outbox.clear()
        self.client.post(reverse('responder_troca', args=[pedido.pk]), {'acao': 'recusar'})
        self.assertEqual(PedidoTroca.objects.get().situacao, PedidoTroca.RECUSADA)
        self.assertIn('recusada', mail.outbox[0].subject)
        self.minha.refresh_from_db()
        self.assertEqual(self.minha.horario, self.manha_1)

        segundo = trocas.propor(self.professor, self.minha, self.dele)
        self.entrar(self.professor)
        self.client.post(reverse('cancelar_troca', args=[segundo.pk]))
        segundo.refresh_from_db()
        self.assertEqual(segundo.situacao, PedidoTroca.CANCELADA)

    def test_so_o_destinatario_responde(self):
        pedido = trocas.propor(self.professor, self.minha, self.dele)
        self.entrar(self.professor)
        self.assertEqual(self.client.post(reverse('responder_troca', args=[pedido.pk]), {'acao': 'aceitar'}).status_code, 404)
        self.entrar(self.outro_professor)
        self.assertEqual(self.client.post(reverse('cancelar_troca', args=[pedido.pk])).status_code, 404)

    def test_nao_troca_equipamento_nem_reserva_propria(self):
        notebooks = Ambiente.objects.create(codigo='NOTES', nome='Notebooks', unidades=30)
        equip = self.criar_agendamento(usuario=self.outro_professor, ambiente=notebooks, horario=self.manha_3)
        with self.assertRaises(trocas.TrocaInvalida):
            trocas.propor(self.professor, self.minha, equip)
        with self.assertRaises(trocas.TrocaInvalida):
            trocas.propor(self.professor, self.dele, self.minha)  # oferecer a reserva de outro
        self.entrar(self.professor)
        resposta = self.client.get(reverse('propor_troca', args=[equip.pk]))
        self.assertEqual(resposta.status_code, 302)

    def test_uma_reserva_em_um_pedido_aberto_por_vez(self):
        trocas.propor(self.professor, self.minha, self.dele)
        outra = self.criar_agendamento(usuario=self.outro_professor, professor='Bruno', horario=self.manha_3)
        with self.assertRaises(trocas.TrocaInvalida):
            trocas.propor(self.professor, self.minha, outra)
        self.assertEqual(trocas.para_oferecer(self.professor, outra), [])

    def test_pedido_deixa_de_valer_se_a_reserva_mudar(self):
        pedido = trocas.propor(self.professor, self.minha, self.dele)
        Agendamento.objects.filter(pk=self.minha.pk).update(horario=self.manha_3)
        self.assertEqual(trocas.recebidos(self.outro_professor), [])
        pedido.refresh_from_db()
        self.assertEqual(pedido.situacao, PedidoTroca.INVALIDA)
        with self.assertRaises(trocas.TrocaInvalida):
            trocas.aceitar(pedido, self.outro_professor)

    def test_aceitar_invalida_os_outros_pedidos_das_mesmas_reservas(self):
        terceiro = self.criar_usuario('prof_c', first_name='Clara', professor=True)
        dela = self.criar_agendamento(usuario=terceiro, professor='Clara', horario=self.manha_3)
        primeiro = trocas.propor(self.professor, self.minha, self.dele)
        segundo = trocas.propor(terceiro, dela, self.dele)
        trocas.aceitar(primeiro, self.outro_professor)
        segundo.refresh_from_db()
        self.assertEqual(segundo.situacao, PedidoTroca.INVALIDA)

    def test_aula_que_ja_comecou_nao_entra(self):
        ontem = self.criar_agendamento(usuario=self.outro_professor, data=self.hoje - timedelta(days=1),
                                       horario=self.manha_3)
        with self.assertRaises(trocas.TrocaInvalida):
            trocas.propor(self.professor, self.minha, ontem)

    def test_turma_em_dois_lugares_pede_confirmacao(self):
        # A turma 1A já está no anfiteatro no horário que Ana quer
        self.criar_agendamento(ambiente=self.anfiteatro, horario=self.manha_2, turma='1A', usuario=self.coordenador)
        self.entrar(self.professor)
        resposta = self.propor()
        self.assertEqual(resposta.status_code, 400)
        self.assertContains(resposta, 'Propor mesmo assim', status_code=400)
        self.assertFalse(PedidoTroca.objects.exists())
        self.propor(confirmar='on')
        self.assertTrue(PedidoTroca.objects.exists())

    def test_professor_sem_permissao_nao_propoe(self):
        self.entrar(self.sem_permissao)
        self.assertEqual(self.client.get(reverse('propor_troca', args=[self.dele.pk])).status_code, 403)


MAC1, MAC2 = '00:1A:2B:3C:4D:5E', '00:1A:2B:3C:4D:5F'


class LigarComputadoresTests(BaseTestCase):
    def setUp(self):
        Ambiente.objects.filter(pk=self.lab.pk).update(computadores=f'PC01 {MAC1}\npc02 00-1a-2b-3c-4d-5f\n{MAC1}')
        Configuracao.objects.update_or_create(pk=1, defaults={'ligar_computadores': True, 'minutos_ligar_antes': 10})

    def aula_em(self, minutos, ambiente=None):
        """Reserva hoje no horário que começa daqui a N minutos (ajusta o relógio)"""
        inicio = timezone.make_aware(datetime.combine(self.hoje, self.tarde_1.inicio))
        self.criar_agendamento(data=self.hoje, horario=self.tarde_1, ambiente=ambiente or self.lab)
        return inicio - timedelta(minutes=minutos)

    def test_le_os_macs_em_varios_formatos_sem_repetir(self):
        self.lab.refresh_from_db()
        self.assertEqual(self.lab.lista_macs(), [MAC1, MAC2])
        self.assertEqual(wol.linhas_invalidas('PC01 00:1A\nok 00:1A:2B:3C:4D:5E'), ['PC01 00:1A'])

    def test_pacote_magico(self):
        pacote = wol.pacote_magico(MAC1)
        self.assertEqual(len(pacote), 102)
        self.assertEqual(pacote[:6], b'\xff' * 6)
        self.assertEqual(pacote[6:12], bytes.fromhex('001A2B3C4D5E'))

    def test_liga_so_dentro_da_janela(self):
        agora = self.aula_em(8)
        self.assertEqual(wol.para_ligar(agora), [
            {'ambiente': 'LAB_INFO', 'nome': self.lab.nome, 'inicio': '13:00', 'macs': [MAC1, MAC2]}])
        self.assertEqual(wol.para_ligar(agora - timedelta(minutes=5)), [])   # 13 min antes: cedo
        self.assertEqual(wol.para_ligar(agora + timedelta(minutes=9)), [])   # já começou

    def test_desligado_nas_configuracoes(self):
        agora = self.aula_em(5)
        Configuracao.objects.filter(pk=1).update(ligar_computadores=False)
        from ..config import esquecer
        esquecer()
        self.assertEqual(wol.para_ligar(agora), [])

    def test_ambiente_sem_computadores_fica_de_fora(self):
        agora = self.aula_em(5, ambiente=self.sala)
        self.assertEqual(wol.para_ligar(agora), [])

    def test_api_pede_a_chave(self):
        endereco = reverse('api_computadores_para_ligar')
        with self.settings(WOL_CHAVE=''):
            self.assertEqual(self.client.get(endereco).status_code, 404)
        with self.settings(WOL_CHAVE='chave-de-teste'):
            self.assertEqual(self.client.get(endereco).status_code, 403)
            self.assertEqual(self.client.get(endereco, HTTP_AUTHORIZATION='Bearer errada').status_code, 403)
            with mock.patch.object(wol, 'para_ligar', return_value=[{'macs': [MAC1]}]):
                resposta = self.client.get(endereco, HTTP_AUTHORIZATION='Bearer chave-de-teste')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), {'ligado': True, 'minutos_antes': 10, 'ligar': [{'macs': [MAC1]}]})

    def test_comando_manda_o_sinal(self):
        with mock.patch.object(wol, 'para_ligar', return_value=[
                {'ambiente': 'LAB_INFO', 'nome': 'Laboratório', 'inicio': '13:00', 'macs': [MAC1, MAC2]}]), \
                mock.patch.object(wol, 'enviar', return_value=2) as enviar:
            call_command('ligar_computadores', stdout=mock.MagicMock())
        enviar.assert_called_once_with([MAC1, MAC2], '255.255.255.255', 9)

    def test_formulario_do_ambiente_recusa_mac_errado(self):
        self.entrar(self.admin)
        resposta = self.client.post(reverse('editar_ambiente', args=[self.sala.pk]), {
            'nome': self.sala.nome, 'computadores': 'PC01 12:34'})
        self.assertContains(resposta, 'Sem endereço MAC reconhecível')
        self.client.post(reverse('editar_ambiente', args=[self.sala.pk]), {
            'nome': self.sala.nome, 'computadores': f'PC01 {MAC1}'})
        self.sala.refresh_from_db()
        self.assertEqual(self.sala.lista_macs(), [MAC1])

    def test_tela_de_configuracoes_salva_e_avisa_sem_chave(self):
        self.entrar(self.admin)
        self.client.post(reverse('configuracoes'), {
            'reserva_max_dias': 60, 'dias_fechados': ['6'], 'ligar_computadores': 'on', 'minutos_ligar_antes': 15})
        config = Configuracao.objects.get()
        self.assertEqual((config.ligar_computadores, config.minutos_ligar_antes), (True, 15))
        with self.settings(WOL_CHAVE=''):
            self.assertContains(self.client.get(reverse('configuracoes')), 'Falta a chave WOL_CHAVE')
