import json

from django.urls import reverse

from ..models import Segmento, Turma
from .base import SENHA, BaseTestCase


class AcessoTelaTurmasTest(BaseTestCase):
    URLS = ('lista_turmas', 'nova_turma', 'lista_segmentos', 'novo_segmento')

    def test_so_o_administrador_entra(self):
        for usuario in (self.professor, self.coordenador):
            self.entrar(usuario)
            for nome in self.URLS:
                self.assertEqual(self.client.get(reverse(nome)).status_code, 403, (usuario, nome))
        self.entrar(self.admin)
        for nome in self.URLS:
            self.assertEqual(self.client.get(reverse(nome)).status_code, 200, nome)

    def test_link_no_menu_so_para_o_administrador(self):
        self.entrar(self.coordenador)
        self.assertNotContains(self.client.get(reverse('home')), reverse('lista_turmas'))
        self.entrar(self.admin)
        self.assertContains(self.client.get(reverse('home')), 'Turmas e segmentos')


class TelaTurmasTest(BaseTestCase):
    def setUp(self):
        self.entrar(self.admin)

    def test_lista_filtra_por_segmento_busca_e_situacao(self):
        Turma.objects.create(nome='Turma Velha', segmento=self.em, ativo=False)
        resposta = self.client.get(reverse('lista_turmas'), {'segmento': self.ef2.pk})
        nomes = [t.nome for t in resposta.context['pagina'].object_list]
        self.assertIn('2B', nomes)
        self.assertNotIn('1º EM A', nomes)
        resposta = self.client.get(reverse('lista_turmas'), {'busca': 'integ'})
        self.assertEqual([t.nome for t in resposta.context['pagina'].object_list], ['INTEGRAL'])
        resposta = self.client.get(reverse('lista_turmas'), {'busca': 'velha'})
        self.assertEqual(list(resposta.context['pagina'].object_list), [])  # inativa não aparece em "Ativas"
        resposta = self.client.get(reverse('lista_turmas'), {'situacao': 'inativas', 'busca': 'velha'})
        self.assertEqual([t.nome for t in resposta.context['pagina'].object_list], ['Turma Velha'])

    def test_cria_turma_e_ja_aparece_na_reserva(self):
        resposta = self.client.post(reverse('nova_turma'), {'nome': '  8º   C ', 'segmento': self.ef2.pk, 'ano': self.hoje.year, 'ativo': 'on'})
        turma = Turma.objects.get(nome='8º C')
        self.assertRedirects(resposta, reverse('lista_turmas') + f'?ano={self.hoje.year}&segmento={self.ef2.pk}'
                             f'&destaque={turma.pk}#turma-{turma.pk}')
        self.assertEqual(turma.segmento, self.ef2)
        grupos = self.client.get(reverse('home')).context['form'].turmas_por_segmento()
        self.assertIn('8º C', [t['rotulo'] for g in grupos for t in g['turmas']])

    def test_salvar_e_cadastrar_outra_mantem_o_segmento(self):
        resposta = self.client.post(reverse('nova_turma'),
                                    {'nome': '8º D', 'segmento': self.ef2.pk, 'ano': self.hoje.year, 'ativo': 'on', 'salvar_e_nova': '1'})
        self.assertRedirects(resposta, reverse('nova_turma') + f'?segmento={self.ef2.pk}&ano={self.hoje.year}')
        self.assertEqual(self.client.get(resposta.url).context['form'].initial['segmento'], str(self.ef2.pk))

    def test_nome_repetido_sem_diferenciar_maiusculas(self):
        resposta = self.client.post(reverse('nova_turma'), {'nome': '2b', 'segmento': self.ef1.pk, 'ano': self.hoje.year, 'ativo': 'on'})
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('nome', resposta.context['form'].errors)

    def test_renomear_vale_para_as_reservas(self):
        reserva = self.criar_agendamento(turma=self.turma_ef2)
        self.client.post(reverse('editar_turma', args=[self.turma_ef2.pk]),
                         {'nome': '2º B', 'segmento': self.ef2.pk, 'ano': self.hoje.year, 'ativo': 'on'})
        reserva.refresh_from_db()
        self.assertEqual(reserva.turma.nome, '2º B')

    def test_desativar_e_ativar(self):
        url = reverse('alternar_turma', args=[self.turma_ef2.pk])
        self.client.post(url, {'voltar': '/turmas/?segmento=1'})
        self.turma_ef2.refresh_from_db()
        self.assertFalse(self.turma_ef2.ativo)
        grupos = self.client.get(reverse('home')).context['form'].turmas_por_segmento()
        self.assertNotIn('2B', [t['rotulo'] for g in grupos for t in g['turmas']])
        resposta = self.client.post(url, {'voltar': 'https://exemplo-malicioso.com/'})
        self.assertRedirects(resposta, reverse('lista_turmas'))
        self.turma_ef2.refresh_from_db()
        self.assertTrue(self.turma_ef2.ativo)
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_excluir_so_sem_reservas(self):
        self.criar_agendamento(turma=self.turma_ef2)
        resposta = self.client.post(reverse('excluir_turma', args=[self.turma_ef2.pk]))
        self.assertRedirects(resposta, reverse('editar_turma', args=[self.turma_ef2.pk]))
        self.assertTrue(Turma.objects.filter(pk=self.turma_ef2.pk).exists())

        vazia = Turma.objects.create(nome='Sem uso', segmento=self.ef1)
        self.assertEqual(self.client.get(reverse('excluir_turma', args=[vazia.pk])).status_code, 200)
        self.client.post(reverse('excluir_turma', args=[vazia.pk]))
        self.assertFalse(Turma.objects.filter(pk=vazia.pk).exists())


class TelaSegmentosTest(BaseTestCase):
    def setUp(self):
        self.entrar(self.admin)

    def test_cria_segmento_com_codigo_automatico(self):
        self.client.post(reverse('novo_segmento'), {'nome': 'Educação Infantil', 'cor': 'roxo', 'ordem': 0, 'ativo': 'on'})
        segmento = Segmento.objects.get(nome='Educação Infantil')
        self.assertEqual(segmento.codigo, 'EDUCACAO')
        self.client.post(reverse('novo_segmento'), {'nome': 'Educação de Jovens', 'cor': 'cinza', 'ordem': 4, 'ativo': 'on'})
        self.assertEqual(Segmento.objects.get(nome='Educação de Jovens').codigo, 'EDUCACA2')
        # O novo segmento já pode receber turmas e aparece primeiro (ordem 0)
        self.client.post(reverse('nova_turma'), {'nome': 'Infantil 5', 'segmento': segmento.pk, 'ano': self.hoje.year, 'ativo': 'on'})
        grupos = self.client.get(reverse('home')).context['form'].turmas_por_segmento()
        self.assertEqual(grupos[0]['nome'], 'Educação Infantil')

    def test_editar_mantem_o_codigo(self):
        self.client.post(reverse('editar_segmento', args=[self.em.pk]), {'nome': 'Ensino Médio', 'cor': 'verde', 'ordem': 3, 'ativo': 'on'})
        self.em.refresh_from_db()
        self.assertEqual((self.em.nome, self.em.codigo), ('Ensino Médio', 'EM'))

    def test_segmento_inativo_some_do_cadastro_de_turma(self):
        self.client.post(reverse('editar_segmento', args=[self.em.pk]), {'nome': 'EM', 'cor': 'verde', 'ordem': 3})
        form = self.client.get(reverse('nova_turma')).context['form']
        self.assertNotIn(self.em, form.fields['segmento'].queryset)

    def test_excluir_so_sem_turmas(self):
        resposta = self.client.post(reverse('excluir_segmento', args=[self.em.pk]))
        self.assertRedirects(resposta, reverse('editar_segmento', args=[self.em.pk]))
        vazio = Segmento.objects.create(codigo='X', nome='Vazio')
        self.client.post(reverse('excluir_segmento', args=[vazio.pk]))
        self.assertFalse(Segmento.objects.filter(pk=vazio.pk).exists())


class BackupComTurmasTest(BaseTestCase):
    def test_backup_inclui_turmas_e_segmentos(self):
        self.criar_agendamento(turma=self.turma_ef2)
        self.entrar(self.admin)
        dados = json.loads(self.client.post(reverse('baixar_backup'), {'senha': SENHA}).content)
        modelos = {item['model'] for item in dados}
        self.assertIn('agendamentos.segmento', modelos)
        self.assertIn('agendamentos.turma', modelos)


class AnoLetivoTest(BaseTestCase):
    def setUp(self):
        self.entrar(self.admin)
        self.ano = self.hoje.year

    def test_mesmo_codigo_em_anos_diferentes(self):
        Turma.objects.create(nome='2B', ano=self.ano + 1, segmento=self.ef2)
        self.assertEqual(Turma.objects.filter(nome='2B').count(), 2)
        resposta = self.client.post(reverse('nova_turma'), {'nome': '2b', 'segmento': self.ef1.pk, 'ano': self.ano + 1, 'ativo': 'on'})
        self.assertIn('nome', resposta.context['form'].errors)

    def test_copiar_turmas_para_o_proximo_ano(self):
        from ..models import Agendamento
        reserva = self.criar_agendamento(turma=self.turma_ef2)
        Turma.objects.create(nome='Velha', ano=self.turma_ef2.ano, segmento=self.ef1, ativo=False)
        self.client.post(reverse('copiar_turmas'), {'ano': self.turma_ef2.ano})
        proximas = Turma.objects.filter(ano=self.turma_ef2.ano + 1)
        self.assertIn('2B', proximas.values_list('nome', flat=True))
        self.assertNotIn('Velha', proximas.values_list('nome', flat=True))  # inativas não vão
        self.assertEqual(proximas.get(nome='2B').segmento, self.ef2)
        reserva.refresh_from_db()
        self.assertEqual(reserva.turma, self.turma_ef2)  # o histórico continua com a turma antiga
        # Copiar de novo não duplica
        total = proximas.count()
        self.client.post(reverse('copiar_turmas'), {'ano': self.turma_ef2.ano})
        self.assertEqual(Turma.objects.filter(ano=self.turma_ef2.ano + 1).count(), total)
        self.assertTrue(Agendamento.objects.filter(pk=reserva.pk).exists())

    def test_sala_da_turma(self):
        """10/12/2026: cada turma pode ter a sala de aula dela (para o Registrar atendimento); vai junto na cópia"""
        from ..models import SalaDeAula
        sala = SalaDeAula.objects.create(nome='Sala 7')
        SalaDeAula.objects.create(nome='Sala 9', ativa=False)
        html = self.client.get(reverse('editar_turma', args=[self.turma_ef2.pk])).content.decode()
        self.assertIn('name="sala"', html)
        self.assertIn('>Sem sala</option>', html)
        self.assertIn('>Sala 7</option>', html)
        self.assertNotIn('>Sala 9</option>', html)  # desativada não aparece
        self.client.post(reverse('editar_turma', args=[self.turma_ef2.pk]), {
            'nome': self.turma_ef2.nome, 'segmento': self.ef2.pk, 'sala': sala.pk, 'ano': self.turma_ef2.ano, 'ativo': 'on'})
        self.turma_ef2.refresh_from_db()
        self.assertEqual(self.turma_ef2.sala, sala)
        self.assertContains(self.client.get(reverse('lista_turmas')), '<td class="tt-sala">Sala 7</td>', html=False)
        self.client.post(reverse('copiar_turmas'), {'ano': self.turma_ef2.ano})
        self.assertEqual(Turma.objects.get(nome=self.turma_ef2.nome, ano=self.turma_ef2.ano + 1).sala, sala)

    def test_reserva_exige_turma_do_ano_da_data(self):
        from ..forms import AgendamentoForm
        outra = Turma.objects.create(nome='2B', ano=self.turma_ef2.ano + 1, segmento=self.ef2)
        form = AgendamentoForm(data=self.dados_formulario(turma=outra.pk), usuario=self.admin)
        self.assertFalse(form.is_valid())
        self.assertIn(f'ano letivo {outra.ano}', form.errors['turma'][0])
        # A turma do ano seguinte aparece com o ano no nome
        rotulos = [t['rotulo'] for g in AgendamentoForm(usuario=self.admin).turmas_por_segmento() for t in g['turmas']]
        self.assertIn(f'2B ({outra.ano})', rotulos)

    def test_lista_filtra_por_ano(self):
        Turma.objects.create(nome='ZZ-PROXIMO', ano=self.ano + 1, segmento=self.ef1)
        nomes = [t.nome for t in self.client.get(reverse('lista_turmas')).context['pagina'].object_list]
        self.assertNotIn('ZZ-PROXIMO', nomes)
        nomes = [t.nome for t in self.client.get(reverse('lista_turmas'), {'ano': self.ano + 1}).context['pagina'].object_list]
        self.assertEqual(nomes, ['ZZ-PROXIMO'])


class VariasTurmasTest(BaseTestCase):
    def test_cadastra_a_lista_e_ignora_as_que_ja_existem(self):
        self.entrar(self.admin)
        ano = self.hoje.year
        Turma.objects.create(nome='X1', ano=ano, segmento=self.ef1)
        resposta = self.client.post(reverse('varias_turmas'), {
            'segmento': self.em.pk, 'ano': ano, 'nomes': 'X1\nX2\n  X3 \n\nX2, X4',
        }, follow=True)
        novas = list(Turma.objects.filter(ano=ano, segmento=self.em, nome__startswith='X').values_list('nome', flat=True))
        self.assertEqual(sorted(novas), ['X2', 'X3', 'X4'])
        self.assertContains(resposta, '3 turmas cadastradas')
        self.assertContains(resposta, '1 já existia e foi ignorada')

    def test_lista_vazia_e_recusada(self):
        self.entrar(self.admin)
        resposta = self.client.post(reverse('varias_turmas'), {'segmento': self.em.pk, 'ano': self.hoje.year, 'nomes': ' \n '})
        self.assertIn('nomes', resposta.context['form'].errors)


class CoresDosSegmentosTest(BaseTestCase):
    def test_cores_iniciais_e_na_tela(self):
        cores = dict(Segmento.objects.values_list('codigo', 'cor'))
        self.assertEqual(cores, {'EF_I': 'azul', 'EF_II': 'rosa', 'EM': 'verde', 'OUTROS': 'laranja'})
        self.entrar(self.admin)
        self.assertContains(self.client.get(reverse('lista_segmentos')), 'etiqueta-cor-rosa')
        grupos = self.client.get(reverse('home')).context['form'].turmas_por_segmento()
        self.assertEqual(grupos[0]['cor'], 'azul')

    def test_segmento_novo_comeca_numa_cor_livre(self):
        self.entrar(self.admin)
        form = self.client.get(reverse('novo_segmento')).context['form']
        self.assertEqual(form.initial['cor'], 'roxo')
        self.client.post(reverse('editar_segmento', args=[self.em.pk]), {'nome': 'EM', 'cor': 'amarelo', 'ordem': 3, 'ativo': 'on'})
        self.em.refresh_from_db()
        self.assertEqual(self.em.cor, 'amarelo')
