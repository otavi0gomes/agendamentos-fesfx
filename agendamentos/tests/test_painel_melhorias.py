"""11/12/2026: Painel de controle mais útil: indicadores que filtram, fila vazia, resolvidos hoje,
urgência na lista e Assumir/Resolver na linha (com Ctrl+Z, que usa "devolver" e "reabrir")"""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from ..models import Chamado
from .test_chamados import ChamadosBase


class PainelMelhoriasTests(ChamadosBase):
    def painel(self, **parametros):
        self.entrar(self.tecnico)
        return self.client.get(reverse('painel_controle'), parametros)

    def numeros(self, resposta):
        return [c.pk for c in resposta.context['pagina'].object_list]

    def test_indicadores_filtram_a_lista(self):
        aberto = self.chamado()
        impede = self.chamado(impede_aula=True, sala=self.sala6)
        atendendo = self.chamado(situacao=Chamado.EM_ATENDIMENTO, responsavel=self.tecnico)
        resposta = self.painel(estado='impedem')
        self.assertEqual(self.numeros(resposta), [impede.pk])
        self.assertTrue(resposta.context['filtro_ativo'])
        self.assertContains(resposta, 'aria-current="true"><strong>1</strong><span>Impede a aula')
        self.assertEqual(self.numeros(self.painel(estado='atendimento')), [atendendo.pk])
        self.assertEqual(set(self.numeros(self.painel(estado='aberto'))), {aberto.pk, impede.pk})
        # Estado desconhecido não filtra
        self.assertEqual(len(self.numeros(self.painel(estado='xyz'))), 3)

    def test_resolvidos_hoje_no_numero_na_lista_e_no_filtro(self):
        feito = self.chamado(situacao=Chamado.RESOLVIDO, responsavel=self.tecnico, concluido_em=timezone.now(), solucao='Cabo trocado')
        self.chamado(situacao=Chamado.RESOLVIDO, concluido_em=timezone.now() - timedelta(days=2), solucao='Antigo')
        resposta = self.painel()
        self.assertEqual(resposta.context['resumo']['resolvidos_hoje'], 1)
        self.assertEqual([c.pk for c in resposta.context['resolvidos_hoje_painel']], [feito.pk])
        self.assertContains(resposta, 'Resolvidos hoje <span class="texto-suave">· 1</span>')
        self.assertEqual(self.numeros(self.painel(situacao='resolvidos', estado='hoje')), [feito.pk])

    def test_fila_vazia_mostra_tudo_em_dia_e_o_ultimo_chamado(self):
        ultimo = self.chamado(situacao=Chamado.RESOLVIDO, concluido_em=timezone.now(), solucao='ok')
        resposta = self.painel()
        self.assertContains(resposta, 'Tudo em dia: nenhum chamado em aberto.')
        self.assertContains(resposta, f'Último chamado: <a href="{reverse("detalhe_chamado", args=[ultimo.pk])}">nº {ultimo.pk}</a>')
        self.assertContains(resposta, reverse('registrar_atendimento'))
        # Com filtro, a mensagem é a de sempre
        self.assertNotContains(self.painel(tipo='projetor'), 'Tudo em dia')

    def test_o_que_impede_a_aula_vem_primeiro_com_faixa_e_tempo_de_espera(self):
        antigo = self.chamado()
        Chamado.objects.filter(pk=antigo.pk).update(aberto_em=timezone.now() - timedelta(minutes=25))
        impede = self.chamado(impede_aula=True)
        resposta = self.painel()
        self.assertEqual(self.numeros(resposta)[0], impede.pk)
        self.assertContains(resposta, 'class="cc-faixa-impede"')
        self.assertContains(resposta, 'há 25 min')

    def test_filtro_sem_botao_filtrar_com_x_para_limpar(self):
        resposta = self.painel()
        self.assertContains(resposta, 'data-filtro-painel')
        self.assertContains(resposta, 'data-so-sem-js')
        self.assertContains(resposta, 'data-limpar-filtro aria-label="Limpar os filtros" title="Limpar os filtros" hidden')
        self.assertNotContains(self.painel(sala=self.sala5.pk), 'title="Limpar os filtros" hidden')

    def test_assumir_resolver_e_desfazer_pela_lista(self):
        chamado = self.chamado()
        self.entrar(self.tecnico)
        url = reverse('detalhe_chamado', args=[chamado.pk])
        resposta = self.client.get(reverse('painel_controle'))
        self.assertContains(resposta, f'data-acao-chamado="assumir" data-url="{url}"')
        j = self.client.post(url, {'acao': 'assumir'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest').json()
        self.assertTrue(j['ok'])
        self.assertIn('assumiu', j['mensagem'])
        chamado.refresh_from_db()
        self.assertEqual((chamado.situacao, chamado.responsavel), (Chamado.EM_ATENDIMENTO, self.tecnico))
        # Ctrl+Z do "Assumir": volta para a fila
        self.assertTrue(self.client.post(url, {'acao': 'devolver'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest').json()['ok'])
        chamado.refresh_from_db()
        self.assertEqual((chamado.situacao, chamado.responsavel, chamado.assumido_em), (Chamado.ABERTO, None, None))
        # Resolver sem texto: erro em JSON, sem mensagem sobrando para a próxima página
        resposta = self.client.post(url, {'acao': 'resolver'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(resposta.json()['erro'], 'Escreva a solução.')
        self.assertTrue(self.client.post(url, {'acao': 'resolver', 'texto': 'Cabo trocado'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest').json()['ok'])
        chamado.refresh_from_db()
        self.assertEqual(chamado.situacao, Chamado.RESOLVIDO)
        # Ctrl+Z do "Resolver": reabre
        self.client.post(url, {'acao': 'reabrir', 'texto': 'Resolução desfeita'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        chamado.refresh_from_db()
        self.assertEqual(chamado.situacao, Chamado.ABERTO)
        self.assertNotContains(self.client.get(reverse('painel_controle')), 'Cabo trocado')

    def test_so_quem_assumiu_devolve(self):
        outro = self.criar_usuario('tec2', first_name='Outro')
        outro.groups.add(self.grupo_tec)
        chamado = self.chamado(situacao=Chamado.EM_ATENDIMENTO, responsavel=outro, assumido_em=timezone.now())
        self.entrar(self.tecnico)
        j = self.client.post(reverse('detalhe_chamado', args=[chamado.pk]), {'acao': 'devolver'},
                             HTTP_X_REQUESTED_WITH='XMLHttpRequest').json()
        self.assertFalse(j['ok'])
        chamado.refresh_from_db()
        self.assertEqual(chamado.responsavel, outro)

    def test_coordenacao_ve_o_painel_sem_os_botoes_de_atender(self):
        self.chamado()
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('painel_controle'))
        self.assertNotContains(resposta, 'data-acao-chamado')
