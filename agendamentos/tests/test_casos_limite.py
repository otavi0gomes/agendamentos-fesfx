"""Casos de borda que não aparecem no uso normal, mas precisam continuar funcionando"""

from datetime import timedelta
from unittest import mock

from django.contrib.messages import get_messages
from django.core import mail, signing
from django.core.cache import cache
from django.db import IntegrityError
from django.test import override_settings
from django.urls import reverse

from ..models import Agendamento
from ..services import mfa, recorrencia
from .base import SENHA, BaseTestCase


def mensagens(resposta):
    return [str(m) for m in get_messages(resposta.wsgi_request)]


class CorridaNaGravacaoTest(BaseTestCase):
    def test_outra_pessoa_reserva_no_mesmo_instante(self):
        # A checagem de conflito não vê nada, mas quando chega a hora de gravar outra
        # pessoa já salvou o mesmo horário: o banco recusa e o modal mostra o conflito
        real = recorrencia.em_conflito
        chamadas = []

        def checagem(*args, **kwargs):
            chamadas.append(args)
            if len(chamadas) > 1:
                return real(*args, **kwargs)
            # Bem na hora da checagem, o outro professor salva o mesmo horário
            self.criar_agendamento(horario=self.manha_2, usuario=self.outro_professor)
            return []

        self.entrar(self.professor)
        with mock.patch.object(recorrencia, 'em_conflito', side_effect=checagem):
            resposta = self.client.post(reverse('home'), self.dados_formulario())
        self.assertEqual(len(chamadas), 2)
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.context['abrir_modal'])
        self.assertEqual(resposta.context['conflitos'], [(self.daqui_5, self.manha_2)])
        self.assertFalse(Agendamento.objects.filter(aula='Robótica').exists())

    def test_corrida_sem_conflito_visivel_avisa_que_nada_foi_criado(self):
        # Se o banco recusar sem deixar rastro do conflito, nada é criado e a pessoa é avisada
        self.entrar(self.professor)
        with mock.patch.object(Agendamento, 'save', side_effect=IntegrityError('duplicado')):
            resposta = self.client.post(reverse('home'), self.dados_formulario())
        self.assertRedirects(resposta, reverse('home'))
        self.assertIn('Nenhum horário livre: nada foi criado.', mensagens(resposta))
        self.assertFalse(Agendamento.objects.filter(aula='Robótica').exists())


class SerieSemHorarioLivreTest(BaseTestCase):
    def test_todos_ocupados_mesmo_pulando_conflitos_nao_cria_nada(self):
        datas = [self.daqui_5 + timedelta(days=7 * i) for i in range(2)]
        for data in datas:
            self.criar_agendamento(data=data, horario=self.manha_2, usuario=self.outro_professor)
        self.entrar(self.admin)
        resposta = self.client.post(reverse('home'), self.dados_formulario(
            recorrencia='SEMANAL', quantidade='2', ignorar_conflitos='on',
        ))
        # Não sobra nenhuma data livre: o modal volta listando todas as ocupadas
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.context['conflitos'], [(d, self.manha_2) for d in datas])
        self.assertFalse(Agendamento.objects.filter(aula='Robótica').exists())
        self.assertEqual(len(mail.outbox), 0)


class FiltroDeDataInvalidaTest(BaseTestCase):
    def test_data_de_filtro_invalida_avisa_e_ignora(self):
        self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.get(reverse('reservas'), {'data_filtro': '31/02/2026', 'filtrar': '1'})
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'Data de filtro inválida.')
        self.assertEqual(resposta.context['filtros']['data'], '')


class LoginLimitesTest(BaseTestCase):
    def setUp(self):
        cache.clear()

    def senha(self):
        return self.client.post(reverse('login'), {'username': 'prof_a@example.com', 'password': SENHA})

    @override_settings(MFA_REENVIO_SEGUNDOS=0, MFA_MAX_CODIGOS_POR_HORA=2)
    def test_limite_de_codigos_ja_na_primeira_etapa(self):
        self.senha()
        self.senha()
        resposta = self.senha()
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'Muitos códigos pedidos na última hora')
        self.assertEqual(len(mail.outbox), 2)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_cookie_de_navegador_confiavel_adulterado_e_ignorado(self):
        valido = signing.dumps({'u': self.professor.pk, 'a': 'x'}, salt='outro-sal')
        for valor in ('lixo', valido, valido[:-2] + 'zz'):
            self.client.cookies[mfa.COOKIE_CONFIAVEL] = valor
            resposta = self.senha()
            self.assertRedirects(resposta, reverse('verificar_codigo'))
            self.assertNotIn('_auth_user_id', self.client.session)
            self.client.session.flush()

    def test_cookie_de_outra_pessoa_nao_vale(self):
        # Cookie legítimo, mas emitido para outra conta
        resposta = self.client.get('/')  # só para ter um objeto de resposta onde gravar
        mfa.marcar_navegador_confiavel(resposta, self.outro_professor)
        self.client.cookies[mfa.COOKIE_CONFIAVEL] = resposta.cookies[mfa.COOKIE_CONFIAVEL].value
        self.assertRedirects(self.senha(), reverse('verificar_codigo'))
