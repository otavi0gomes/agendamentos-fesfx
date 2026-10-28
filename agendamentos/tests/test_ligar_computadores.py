"""Ligar os computadores antes da aula (Wake-on-LAN)"""
from datetime import datetime, timedelta
from unittest import mock

from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from ..models import Ambiente, Configuracao
from ..services import wol
from .base import BaseTestCase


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
