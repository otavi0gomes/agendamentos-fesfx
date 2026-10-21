from io import StringIO

from django.core import mail
from django.core.management.base import CommandError
from django.test import override_settings

from django.contrib.auth.models import User
from django.core.management import call_command

from ..models import Agendamento
from .base import BaseTestCase


class PopularDemoTest(BaseTestCase):
    def rodar(self, *args):
        saida = StringIO()
        call_command('popular_demo', *args, stdout=saida)
        return saida.getvalue()

    def test_cria_e_limpa(self):
        meu = self.criar_agendamento()
        saida = self.rodar('--quantidade', '30', '--semente', '1')
        self.assertIn('Criados 12 professores e 30 agendamentos', saida)

        demo = Agendamento.objects.filter(usuario__username__startswith='demo_')
        self.assertEqual(demo.count(), 30)
        # Só turmas oficiais do ano (nenhuma inventada) e nenhum dia fechado
        from ..dias import esta_fechado
        self.assertFalse(demo.exclude(turma__ano=self.hoje.year).exists())
        self.assertFalse(any(esta_fechado(d) for d in demo.values_list('data', flat=True)))
        self.assertTrue(demo.passados().exists())
        self.assertTrue(demo.futuros().exists())
        self.assertTrue(demo.filter(recorrencia='SEMANAL').exclude(serie=None).exists())
        self.assertTrue(all(d.weekday() < 5 for d in demo.values_list('data', flat=True)))
        demo_ana = User.objects.get(email='demo_ana@exemplo.invalid')
        self.assertEqual(demo_ana.username, demo_ana.email)
        self.assertFalse(demo_ana.has_usable_password())
        self.assertTrue(User.objects.get(email='demo_ana@exemplo.invalid').groups.filter(name='Professores').exists())

        self.assertIn('Rode com --limpar', self.rodar())

        self.assertIn('Removidos 12 professores', self.rodar('--limpar'))
        self.assertFalse(User.objects.filter(username__startswith='demo_').exists())
        self.assertTrue(Agendamento.objects.filter(pk=meu.pk).exists())

    def test_respeita_ambiente_bloqueado(self):
        from datetime import timedelta
        from ..models import DiaSemAula
        for n in range(-21, 22):
            DiaSemAula.objects.get_or_create(data=self.hoje + timedelta(days=n), ambiente=self.lab, defaults={'descricao': 'Obra'})
        self.rodar('--quantidade', '20', '--semente', '2')
        self.assertFalse(Agendamento.objects.filter(usuario__username__startswith='demo_', ambiente=self.lab).exists())


class CompletarOcupacaoTest(BaseTestCase):
    def rodar(self, *args):
        saida = StringIO()
        call_command('popular_demo', *args, stdout=saida)
        return saida.getvalue()

    def test_enche_o_mes_ate_a_porcentagem(self):
        from datetime import timedelta
        from ..views.relatorios import ocupacao
        self.assertIn('Criados', self.rodar('--ocupacao', '70', '--semente', '3'))
        inicio = self.hoje.replace(day=1)
        fim = (inicio + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        for linha in ocupacao(inicio, fim)['linhas']:
            for celula in linha['celulas']:
                self.assertIn(celula['porcentagem'], (70, 71))
        # Rodar de novo não passa do alvo
        self.assertIn('Criados 0 agendamentos', self.rodar('--ocupacao', '70'))
        # Tudo fica com os professores de demonstração: --limpar apaga
        self.rodar('--limpar')
        self.assertFalse(Agendamento.objects.exists())


class MesRealistaTest(BaseTestCase):
    def test_laboratorio_e_o_mais_usado(self):
        from datetime import timedelta
        from ..views.relatorios import ocupacao
        saida = StringIO()
        call_command('popular_demo', '--realista', '--semente', '4', stdout=saida)
        self.assertIn('Criados', saida.getvalue())
        inicio = self.hoje.replace(day=1)
        fim = (inicio + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        total = {l['ambiente'].codigo: l['porcentagem'] for l in ocupacao(inicio, fim)['linhas']}
        self.assertGreater(total['LAB_INFO'], total['SALA_INVER'])
        self.assertGreater(total['SALA_INVER'], total['ANFIT'])
        # Aulas de cada ambiente: palestra é no anfiteatro, não no laboratório
        self.assertFalse(Agendamento.objects.filter(ambiente=self.lab, aula='Palestra convidada').exists())
        # Sábado quase vazio
        sabados = Agendamento.objects.filter(data__week_day=7).count()
        self.assertLess(sabados, Agendamento.objects.count() * 0.1)


class TestarEmailTest(BaseTestCase):
    def test_envia_email_de_teste(self):
        saida = StringIO()
        call_command('testar_email', 'destino@example.com', stdout=saida)
        self.assertIn('E-mail enviado', saida.getvalue())
        self.assertEqual(mail.outbox[0].to, ['destino@example.com'])

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.smtp.EmailBackend',
                       EMAIL_HOST='127.0.0.1', EMAIL_PORT=1, EMAIL_TIMEOUT=1)
    def test_falha_de_envio_e_explicada(self):
        with self.assertRaisesMessage(CommandError, 'Falha ao enviar'):
            call_command('testar_email', 'destino@example.com', stdout=StringIO())