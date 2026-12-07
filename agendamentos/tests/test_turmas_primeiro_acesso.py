"""Turmas no primeiro acesso e "Minhas turmas" em Meu perfil (docs/REGRAS.md, Contas e acesso, 14)"""

from datetime import timedelta

from django.test import override_settings
from django.urls import reverse

from ..models import PerfilUsuario, Turma
from .base import BaseTestCase


@override_settings(TURMAS_NO_PRIMEIRO_ACESSO=True)
class TurmasNoPrimeiroAcessoTest(BaseTestCase):
    def escolher(self):
        return reverse('escolher_turmas')

    def ligar(self, usuario, *turmas):
        perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
        perfil.turmas.set(turmas)

    def test_professor_sem_turmas_so_segue_depois_de_escolher(self):
        self.entrar(self.professor)
        self.assertRedirects(self.client.get(reverse('home')), self.escolher())
        self.assertRedirects(self.client.get(reverse('reservas')), f'{self.escolher()}?next=%2Freservas%2F',
                             fetch_redirect_response=False)
        tela = self.client.get(self.escolher())
        self.assertContains(tela, 'Em quais turmas você dá aula?')
        self.assertContains(tela, f'value="{self.turma_ef2.pk}"')

    def test_precisa_marcar_pelo_menos_uma(self):
        self.entrar(self.professor)
        resposta = self.client.post(self.escolher(), {})
        self.assertContains(resposta, 'Marque pelo menos uma turma.')
        self.assertRedirects(self.client.get(reverse('home')), self.escolher())

    def test_depois_de_escolher_volta_para_onde_ia_e_libera(self):
        self.entrar(self.professor)
        resposta = self.client.post(self.escolher(), {'turmas': [self.turma_ef2.pk], 'next': '/reservas/'})
        self.assertRedirects(resposta, reverse('reservas'))
        self.assertEqual(list(self.professor.perfil.turmas.all()), [self.turma_ef2])
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)

    def test_nao_volta_para_a_pagina_de_entrar(self):
        self.entrar(self.professor)
        self.assertRedirects(self.client.get(reverse('login')), self.escolher(), fetch_redirect_response=False)
        resposta = self.client.post(self.escolher(), {'turmas': [self.turma_ef2.pk], 'next': reverse('login')})
        self.assertRedirects(resposta, reverse('home'))

    def test_pagina_mobile_com_botoes_e_barra_de_salvar(self):
        self.entrar(self.professor)
        html = self.client.get(self.escolher()).content.decode()
        self.assertIn('class="turmas-em-botoes" data-escolha-turmas', html)
        self.assertIn('data-contagem-turmas', html)
        self.assertIn('js/turmas_professor.js', html)
        self.assertNotIn(' style="', html)

    @override_settings(CONFIRMAR_USO_NO_LOGIN=True)
    def test_com_aulas_para_confirmar_escolhe_as_turmas_e_depois_ve_o_card(self):
        # Antes, a tela das turmas mandava confirmar o uso, e o card não aparecia nela: o professor ficava preso
        self.criar_agendamento(data=self.hoje - timedelta(days=1))
        self.client.force_login(self.professor)
        self.assertTrue(self.client.session.get('confirmar_uso'))
        resposta = self.client.post(self.escolher(), {'turmas': [self.turma_ef2.pk]})
        self.assertRedirects(resposta, reverse('home'), fetch_redirect_response=False)
        self.assertEqual(list(self.professor.perfil.turmas.all()), [self.turma_ef2])
        self.assertContains(self.client.get(reverse('home')), 'data-obrigatorio')

    def test_turma_de_fora_da_lista_e_ignorada(self):
        antiga = Turma.objects.create(nome='9Z', segmento=self.ef2, ano=self.hoje.year - 1)
        self.entrar(self.professor)
        resposta = self.client.post(self.escolher(), {'turmas': [antiga.pk]})
        self.assertContains(resposta, 'Marque pelo menos uma turma.')

    def test_envio_por_script_recebe_409(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('api_pendencias'), HTTP_ACCEPT='application/json')
        self.assertEqual(resposta.status_code, 409)

    def test_sair_funciona_antes_de_escolher(self):
        self.entrar(self.professor)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))

    def test_quem_ja_tem_turmas_coordenacao_e_administrador_nao_veem(self):
        self.ligar(self.professor, self.turma_ef2)
        for usuario in (self.professor, self.coordenador, self.admin):
            self.entrar(usuario)
            self.assertEqual(self.client.get(reverse('home')).status_code, 200, usuario)

    def test_sem_turmas_ativas_nao_pede(self):
        Turma.objects.update(ativo=False)
        self.entrar(self.professor)
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)

    def test_administrador_liga_turmas_e_a_tela_some(self):
        self.entrar(self.professor)
        self.assertRedirects(self.client.get(reverse('home')), self.escolher())
        self.ligar(self.professor, self.turma_ef2)
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)

    @override_settings(TURMAS_NO_PRIMEIRO_ACESSO=False)
    def test_desligado_nao_pede(self):
        self.entrar(self.professor)
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)


class MinhasTurmasNoPerfilTest(BaseTestCase):
    """Depois do primeiro acesso, o professor só vê as turmas; quem muda é o administrador"""

    def ligar(self, *turmas):
        perfil, _ = PerfilUsuario.objects.get_or_create(usuario=self.professor)
        perfil.turmas.set(turmas)
        return perfil

    def test_professor_ve_as_turmas_sem_poder_mudar(self):
        self.ligar(self.turma_ef2)
        self.entrar(self.professor)
        html = self.client.get(reverse('perfil')).content.decode()
        self.assertIn('Minhas turmas', html)
        self.assertIn(f'{self.turma_ef2.segmento.nome}</span> {self.turma_ef2.nome}</li>', html)
        self.assertIn('Para mudar, peça à Tecnologia Educacional.', html)
        self.assertNotIn('name="turmas"', html)
        self.assertNotIn('value="turmas"', html)

    def test_envio_para_mudar_as_turmas_no_perfil_nao_faz_nada(self):
        perfil = self.ligar(self.turma_ef2)
        outra = self.turma('7A')
        self.entrar(self.professor)
        self.client.post(reverse('perfil'), {'acao': 'turmas', 'turmas': [outra.pk]})
        self.assertEqual(list(perfil.turmas.all()), [self.turma_ef2])

    @override_settings(TURMAS_NO_PRIMEIRO_ACESSO=True)
    def test_tela_do_primeiro_acesso_recusa_quem_ja_escolheu(self):
        perfil = self.ligar(self.turma_ef2)
        outra = self.turma('7A')
        self.entrar(self.professor)
        self.assertRedirects(self.client.get(reverse('escolher_turmas')), reverse('home'))
        self.client.post(reverse('escolher_turmas'), {'turmas': [outra.pk]})
        self.assertEqual(list(perfil.turmas.all()), [self.turma_ef2])

    def test_coordenacao_nao_tem_minhas_turmas(self):
        self.entrar(self.coordenador)
        self.assertNotContains(self.client.get(reverse('perfil')), 'Minhas turmas')
