import re
from datetime import timedelta

from django.urls import reverse

from .base import BaseTestCase


class ProfessorVeSoOsSeusTest(BaseTestCase):
    """Um professor (usuário padrão) nunca vê os dados das reservas de outra pessoa"""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.minha = cls.criar_agendamento(turma='MINHA-TURMA', aula='Minha aula')
        cls.minha_passada = cls.criar_agendamento(data=cls.hoje - timedelta(days=2), turma='MINHA-ANTIGA')
        cls.alheia = cls.criar_agendamento(
            usuario=cls.outro_professor, professor='Bruno Outro', ambiente=cls.sala,
            turma='TURMA-ALHEIA', aula='Aula do Bruno',
        )
        cls.alheia_passada = cls.criar_agendamento(
            usuario=cls.outro_professor, professor='Bruno Outro', data=cls.hoje - timedelta(days=2),
            ambiente=cls.sala, turma='ALHEIA-ANTIGA', aula='Aula antiga do Bruno',
        )

    def setUp(self):
        self.entrar(self.professor)

    def assert_sem_dados_alheios(self, resposta):
        self.assertEqual(resposta.status_code, 200)
        # A lista de turmas do formulário é o cadastro da escola (vale para todos),
        # não dado de reserva; fora dela nada da reserva alheia pode aparecer
        html = re.sub(r'<script id="turmas-dados".*?</script>|<select name="turma".*?</select>', '',
                      resposta.content.decode(), flags=re.S)
        for texto in ('TURMA-ALHEIA', 'ALHEIA-ANTIGA', 'Aula do Bruno', 'Bruno Outro'):
            self.assertNotIn(texto, html)

    def test_agenda(self):
        for params in ({}, {'todos': '1'}, {'busca': 'Bruno', 'filtrar': '1'}, {'busca': 'TURMA', 'filtrar': '1'}):
            self.assert_sem_dados_alheios(self.client.get(reverse('home'), params))

    def test_historico_calendario_relatorios(self):
        for nome in ('historico', 'calendario', 'relatorios'):
            for params in ({}, {'todos': '1'}):
                self.assert_sem_dados_alheios(self.client.get(reverse(nome), params))
        self.assertEqual(self.client.get(reverse('relatorios'), {'todos': '1'}).context['total'], 2)

    def test_api_do_calendario(self):
        for data in (self.hoje - timedelta(days=2), self.daqui_5):
            for params in ({}, {'todos': '1'}):
                params = dict(params, mes=data.strftime('%Y-%m'))
                self.assert_sem_dados_alheios(self.client.get(reverse('api_calendario'), params))

    def test_pdf(self):
        resposta = self.client.get(reverse('exportar_pdf'), {'todos': '1', 'data_inicio': '2000-01-01'})
        self.assertNotIn(b'Bruno', resposta.content)

    def test_disponibilidade_mostra_so_que_esta_reservado(self):
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assert_sem_dados_alheios(resposta)
        self.assertContains(resposta, 'MINHA-TURMA')
        self.assertContains(resposta, 'Reservado')

    def test_editar_e_excluir_alheia_proibido(self):
        self.assertEqual(self.client.get(reverse('editar_agendamento', args=[self.alheia.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse('deletar_agendamento', args=[self.alheia.pk])).status_code, 403)

    def test_coordenacao_continua_vendo_detalhes_na_disponibilidade(self):
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, 'TURMA-ALHEIA')
        self.assertContains(resposta, 'Bruno Outro')
