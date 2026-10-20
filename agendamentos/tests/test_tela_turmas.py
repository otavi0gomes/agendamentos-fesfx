import json

from django.urls import reverse

from ..models import Segmento, Turma
from .base import BaseTestCase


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
        resposta = self.client.post(reverse('nova_turma'), {'nome': '  8º   C ', 'segmento': self.ef2.pk, 'ativo': 'on'})
        self.assertRedirects(resposta, reverse('lista_turmas'))
        turma = Turma.objects.get(nome='8º C')
        self.assertEqual(turma.segmento, self.ef2)
        grupos = self.client.get(reverse('home')).context['form'].turmas_por_segmento()
        self.assertIn('8º C', [t['rotulo'] for g in grupos for t in g['turmas']])

    def test_salvar_e_cadastrar_outra_mantem_o_segmento(self):
        resposta = self.client.post(reverse('nova_turma'),
                                    {'nome': '8º D', 'segmento': self.ef2.pk, 'ativo': 'on', 'salvar_e_nova': '1'})
        self.assertRedirects(resposta, reverse('nova_turma') + f'?segmento={self.ef2.pk}')
        self.assertEqual(self.client.get(resposta.url).context['form'].initial['segmento'], str(self.ef2.pk))

    def test_nome_repetido_sem_diferenciar_maiusculas(self):
        resposta = self.client.post(reverse('nova_turma'), {'nome': '2b', 'segmento': self.ef1.pk, 'ativo': 'on'})
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('nome', resposta.context['form'].errors)

    def test_renomear_vale_para_as_reservas(self):
        reserva = self.criar_agendamento(turma=self.turma_ef2)
        self.client.post(reverse('editar_turma', args=[self.turma_ef2.pk]),
                         {'nome': '2º B', 'segmento': self.ef2.pk, 'ativo': 'on'})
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
        self.client.post(reverse('novo_segmento'), {'nome': 'Educação Infantil', 'ordem': 0, 'ativo': 'on'})
        segmento = Segmento.objects.get(nome='Educação Infantil')
        self.assertEqual(segmento.codigo, 'EDUCACAO')
        self.client.post(reverse('novo_segmento'), {'nome': 'Educação de Jovens', 'ordem': 4, 'ativo': 'on'})
        self.assertEqual(Segmento.objects.get(nome='Educação de Jovens').codigo, 'EDUCACA2')
        # O novo segmento já pode receber turmas e aparece primeiro (ordem 0)
        self.client.post(reverse('nova_turma'), {'nome': 'Infantil 5', 'segmento': segmento.pk, 'ativo': 'on'})
        grupos = self.client.get(reverse('home')).context['form'].turmas_por_segmento()
        self.assertEqual(grupos[0]['nome'], 'Educação Infantil')

    def test_editar_mantem_o_codigo(self):
        self.client.post(reverse('editar_segmento', args=[self.em.pk]), {'nome': 'Ensino Médio', 'ordem': 3, 'ativo': 'on'})
        self.em.refresh_from_db()
        self.assertEqual((self.em.nome, self.em.codigo), ('Ensino Médio', 'EM'))

    def test_segmento_inativo_some_do_cadastro_de_turma(self):
        self.client.post(reverse('editar_segmento', args=[self.em.pk]), {'nome': 'EM', 'ordem': 3})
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
        dados = json.loads(self.client.get(reverse('baixar_backup')).content)
        modelos = {item['model'] for item in dados}
        self.assertIn('agendamentos.segmento', modelos)
        self.assertIn('agendamentos.turma', modelos)
