"""10/12/2026: na Agenda e na nova reserva, o professor aparece só com nome e sobrenome"""
from django.contrib.auth.models import User
from django.urls import reverse

from ..forms import AgendamentoForm
from ..usuarios import nome_curto, nomes_curtos
from .base import BaseTestCase


class NomeCurtoTests(BaseTestCase):
    def test_primeiro_nome_e_ultimo_sobrenome(self):
        self.assertEqual(nome_curto('Alcebíades Fernando de Oliveira Trindade'), 'Alcebíades Trindade')
        self.assertEqual(nome_curto('Ana Souza'), 'Ana Souza')
        self.assertEqual(nome_curto(' Ana '), 'Ana')
        self.assertEqual(nome_curto(''), '')

    def test_nomes_que_ficariam_iguais_continuam_inteiros(self):
        a = User.objects.create_user('a@example.com', first_name='Ana', last_name='Maria Silva')
        b = User.objects.create_user('b@example.com', first_name='Ana', last_name='Paula Silva')
        c = User.objects.create_user('c@example.com', first_name='Bruno', last_name='de Lima Costa')
        self.assertEqual(nomes_curtos([a, b, c]), {a.pk: 'Ana Maria Silva', b.pk: 'Ana Paula Silva', c.pk: 'Bruno Costa'})

    def test_nova_reserva_e_agenda_mostram_o_nome_curto(self):
        longo = User.objects.create_user('alc@example.com', 'alc@example.com', first_name='Alcebíades',
                                         last_name='Fernando de Oliveira Trindade')
        from django.conf import settings
        from django.contrib.auth.models import Group
        longo.groups.add(Group.objects.get(name=settings.GRUPO_PROFESSORES))
        rotulos = [rotulo for _valor, rotulo in AgendamentoForm(usuario=self.admin).fields['para'].choices]
        self.assertIn('Alcebíades Trindade', rotulos)
        self.criar_agendamento(data=self.daqui_5, ambiente=self.lab, horario=self.manha_1, usuario=longo,
                               professor='Alcebíades Fernando de Oliveira Trindade')
        self.entrar(self.admin)
        for visao in ('grade', 'classica'):
            html = self.client.get(reverse('disponibilidade'), {'visao': visao, 'ambiente': self.lab.pk,
                                                                'data': self.daqui_5.isoformat()}).content.decode()
            self.assertIn('Alcebíades Trindade', html, visao)
            self.assertNotIn('Alcebíades Fernando de Oliveira Trindade<', html, visao)
