"""Chamados das salas de aula: QR por sala, formulário sem login, atendimento e salas (docs/REGRAS.md)"""

import re
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import Group
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from ..models import Agendamento, Chamado, EventoSeguranca, HistoricoChamado, RedeBloqueada, SalaDeAula, ordem_natural
from .base import BaseTestCase


class ChamadosBase(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.grupo_tec = Group.objects.get(name=settings.GRUPO_TECNOLOGIA)
        cls.tecnico = cls.criar_usuario('tec', first_name='Tiago', last_name='Técnico')
        cls.tecnico.groups.add(cls.grupo_tec)
        cls.sala5 = SalaDeAula.objects.create(nome='Sala 5')
        cls.sala6 = SalaDeAula.objects.create(nome='Sala 6')

    def endereco(self, sala=None):
        return reverse('abrir_chamado', args=[(sala or self.sala5).codigo])

    def enviar(self, sala=None, **campos):
        dados = {'professor': 'Paula Teste', 'tipo': 'projetor', 'descricao': 'O projetor não liga.', 'impede_aula': 'nao'}
        dados.update(campos)
        return self.client.post(self.endereco(sala), dados)

    def chamado(self, **campos):
        dados = {'sala': self.sala5, 'tipo': 'projetor', 'descricao': 'Não liga', 'professor': 'Paula Teste'}
        dados.update(campos)
        return Chamado.objects.create(**dados)


class AbrirPeloQrTest(ChamadosBase):
    def test_qr_abre_o_formulario_ja_na_sala_sem_login(self):
        resposta = self.client.get(self.endereco())
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'Sala 5')
        self.assertContains(resposta, 'name="professor"')
        self.assertNotContains(resposta, 'name="sala"')
        self.assertNotContains(resposta, 'Nome informado no formulário')  # ajuda do modelo, só para a equipe

    def test_o_que_aconteceu_e_opcional(self):
        self.assertContains(self.client.get(self.endereco()), 'O que aconteceu (opcional)')
        self.enviar(descricao='')
        chamado = Chamado.objects.get()
        self.assertEqual((chamado.tipo, chamado.descricao), ('projetor', ''))
        # O e-mail da equipe não leva o bloco vazio, e a ficha diz "não informado"
        self.assertNotIn('O que aconteceu', mail.outbox[-1].body)
        self.entrar(self.tecnico)
        self.assertContains(self.client.get(reverse('detalhe_chamado', args=[chamado.pk])), 'não informado')

    def test_sem_login_cria_o_chamado_e_avisa_a_equipe(self):
        resposta = self.enviar(impede_aula='on')
        chamado = Chamado.objects.get()
        self.assertContains(resposta, f'Chamado nº {chamado.pk} aberto para a Sala 5')
        self.assertEqual(chamado.sala, self.sala5)
        self.assertIsNone(chamado.aberto_por)
        self.assertTrue(chamado.impede_aula)
        self.assertEqual(chamado.situacao, Chamado.ABERTO)
        self.assertEqual(len(chamado.rede), 64)  # embaralhado, nunca o endereço em si
        self.assertNotIn('127.0.0.1', chamado.rede)
        self.assertEqual(HistoricoChamado.objects.filter(chamado=chamado).count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.tecnico.email])
        self.assertIn('URGENTE', mail.outbox[0].subject)
        self.assertIn('Paula Teste (sem login)', mail.outbox[0].body)

    def test_sem_ninguem_na_equipe_avisa_os_administradores(self):
        self.tecnico.groups.clear()
        self.enviar()
        self.assertEqual(mail.outbox[0].to, [self.admin.email])

    def test_professor_obrigatorio_e_descricao_obrigatoria(self):
        resposta = self.enviar(professor='  ', descricao='')
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Chamado.objects.exists())
        self.assertContains(resposta, 'com-erro')

    def test_com_login_o_nome_vem_preenchido_e_o_chamado_fica_ligado_a_conta(self):
        self.entrar(self.professor)
        self.assertContains(self.client.get(self.endereco()), 'value="Ana"')
        self.enviar(professor='Ana')
        self.assertEqual(Chamado.objects.get().aberto_por, self.professor)

    def test_campo_isca_nao_grava_nada(self):
        resposta = self.enviar(site='http://spam.example')
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Chamado.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_avisa_chamado_aberto_da_sala_sem_mostrar_quem_abriu(self):
        self.chamado(professor='Fulana Secreta', descricao='Texto reservado')
        html = self.client.get(self.endereco()).content.decode()
        self.assertIn('1 chamado aberto de Projetor', html)
        self.assertNotIn('Fulana Secreta', html)
        self.assertNotIn('Texto reservado', html)
        # Na outra sala, nenhum aviso
        self.assertNotIn('chamado aberto', self.client.get(self.endereco(self.sala6)).content.decode())

    def test_sala_desativada_nao_recebe_chamado(self):
        self.sala5.ativa = False
        self.sala5.save()
        resposta = self.client.get(self.endereco())
        self.assertContains(resposta, 'não recebe chamados no momento')
        self.assertNotContains(resposta, 'name="professor"')
        self.enviar()
        self.assertFalse(Chamado.objects.exists())

    def test_codigo_que_nao_existe(self):
        resposta = self.client.get(reverse('abrir_chamado', args=['naoexiste']))
        self.assertEqual(resposta.status_code, 404)
        self.assertContains(resposta, 'QR não reconhecido', status_code=404)

    def test_novo_qr_invalida_a_placa_antiga(self):
        antigo = self.endereco()
        self.entrar(self.admin)
        self.client.post(reverse('novo_qr_sala', args=[self.sala5.pk]))
        self.sala5.refresh_from_db()
        self.assertNotEqual(self.endereco(), antigo)
        self.client.logout()
        self.assertEqual(self.client.get(antigo).status_code, 404)
        self.assertEqual(self.client.get(self.endereco()).status_code, 200)

    def test_renomear_mantem_o_qr(self):
        codigo = self.sala5.codigo
        self.entrar(self.admin)
        self.client.post(reverse('editar_sala', args=[self.sala5.pk]), {'nome': 'Sala 5A'})
        self.sala5.refresh_from_db()
        self.assertEqual((self.sala5.nome, self.sala5.codigo), ('Sala 5A', codigo))

    @override_settings(CHAMADOS_MAX_POR_HORA=2)
    def test_limite_por_hora_da_mesma_rede(self):
        self.enviar()
        self.enviar()
        resposta = self.enviar()
        self.assertContains(resposta, 'Muitos chamados abertos desta rede na última hora')
        self.assertEqual(Chamado.objects.count(), 2)

    @override_settings(CHAMADOS_MAX_POR_HORA=100, CHAMADOS_MAX_POR_DIA=2)
    def test_limite_por_dia_conta_as_ultimas_24_horas(self):
        self.enviar()
        antigo = self.enviar() and Chamado.objects.latest('pk')
        Chamado.objects.filter(pk=antigo.pk).update(aberto_em=timezone.now() - timedelta(days=2))
        self.enviar()  # o de 2 dias atrás não conta
        self.assertContains(self.enviar(), 'Muitos chamados abertos desta rede hoje')
        self.assertEqual(Chamado.objects.count(), 3)

    def test_rede_bloqueada_nao_abre_chamado(self):
        self.enviar()
        RedeBloqueada.objects.create(rede=Chamado.objects.get().rede)
        self.assertContains(self.enviar(), 'Esta rede não pode abrir chamados')
        self.assertEqual(Chamado.objects.count(), 1)

    def test_chamado_nao_mexe_em_reservas(self):
        self.criar_agendamento()
        antes = list(Agendamento.objects.values_list('pk', 'ambiente_id', 'uso'))
        self.enviar()
        self.assertEqual(list(Agendamento.objects.values_list('pk', 'ambiente_id', 'uso')), antes)

    def test_pagina_sem_script_nem_estilo_inline(self):
        html = self.client.get(self.endereco()).content.decode()
        self.assertNotIn(' style="', html)
        self.assertNotRegex(html, r'\son[a-z]+="')


class AtenderTest(ChamadosBase):
    def acao(self, chamado, acao, texto=''):
        return self.client.post(reverse('detalhe_chamado', args=[chamado.pk]), {'acao': acao, 'texto': texto})

    def test_equipe_assume_e_resolve_com_historico_e_aviso_a_quem_abriu(self):
        chamado = self.chamado(aberto_por=self.professor)
        self.entrar(self.tecnico)
        self.acao(chamado, 'assumir')
        chamado.refresh_from_db()
        self.assertEqual((chamado.situacao, chamado.responsavel), (Chamado.EM_ATENDIMENTO, self.tecnico))
        self.acao(chamado, 'resolver', 'Troquei o cabo HDMI.')
        chamado.refresh_from_db()
        self.assertEqual(chamado.situacao, Chamado.RESOLVIDO)
        self.assertEqual(chamado.solucao, 'Troquei o cabo HDMI.')
        self.assertIsNotNone(chamado.concluido_em)
        self.assertEqual(list(chamado.historico.values_list('situacao', flat=True)),
                         [Chamado.EM_ATENDIMENTO, Chamado.RESOLVIDO])
        self.assertTrue(all(h.autor == self.tecnico for h in chamado.historico.all()))
        self.assertEqual(mail.outbox[-1].to, [self.professor.email])
        self.assertIn('resolvido', mail.outbox[-1].subject)

    def test_tipo_de_incidente_so_o_administrador_depois_de_aberto(self):
        # Ninguém escolhe ao abrir (nem a equipe, nem o administrador)
        for usuario in (self.tecnico, self.admin):
            self.entrar(usuario)
            self.assertNotContains(self.client.get(self.endereco()), 'name="incidente"')
        chamado = self.chamado()
        # A equipe atende sem ver o tipo de incidente e não consegue marcar
        self.entrar(self.tecnico)
        self.assertNotContains(self.client.get(reverse('detalhe_chamado', args=[chamado.pk])), 'Tipo de incidente')
        self.client.post(reverse('detalhe_chamado', args=[chamado.pk]), {'acao': 'incidente', 'incidente': 'usuario'})
        chamado.refresh_from_db()
        self.assertEqual(chamado.incidente, '')
        self.acao(chamado, 'resolver', 'Ensinei a ligar o projetor.')  # resolver não pede o tipo
        chamado.refresh_from_db()
        self.assertEqual(chamado.situacao, Chamado.RESOLVIDO)
        # O administrador marca na ficha, também com o chamado já resolvido
        self.entrar(self.admin)
        ficha = self.client.get(reverse('detalhe_chamado', args=[chamado.pk])).content.decode()
        self.assertIn('Tipo de incidente', ficha)
        self.assertIn('ainda não classificado', ficha)
        for valor in ('usuario', 'tecnico', 'manutencao'):
            self.assertIn(f'name="incidente" value="{valor}"', ficha)
        self.client.post(reverse('detalhe_chamado', args=[chamado.pk]), {'acao': 'incidente', 'incidente': 'usuario'})
        chamado.refresh_from_db()
        self.assertEqual(chamado.incidente, 'usuario')
        self.assertEqual(chamado.historico.last().texto, 'Tipo de incidente: Usuário.')
        self.assertContains(self.client.get(reverse('detalhe_chamado', args=[chamado.pk])), 'aria-pressed="true">Usuário')
        # Valor fora da lista não grava
        self.client.post(reverse('detalhe_chamado', args=[chamado.pk]), {'acao': 'incidente', 'incidente': 'outro'})
        chamado.refresh_from_db()
        self.assertEqual(chamado.incidente, 'usuario')

    def test_administrador_troca_o_tipo_de_problema_na_ficha(self):
        chamado = self.chamado(tipo='projetor')
        acao = reverse('detalhe_chamado', args=[chamado.pk])
        # A equipe vê o tipo, sem poder trocar
        self.entrar(self.tecnico)
        self.assertNotContains(self.client.get(acao), 'name="tipo"')
        self.client.post(acao, {'acao': 'tipo', 'tipo': 'hdmi'})
        chamado.refresh_from_db()
        self.assertEqual(chamado.tipo, 'projetor')
        # O administrador troca, e fica no histórico
        self.entrar(self.admin)
        ficha = self.client.get(acao).content.decode()
        self.assertIn('name="tipo"', ficha)
        self.assertIn('value="projetor" selected', ficha)
        self.client.post(acao, {'acao': 'tipo', 'tipo': 'hdmi'})
        chamado.refresh_from_db()
        self.assertEqual(chamado.tipo, 'hdmi')
        self.assertEqual(chamado.historico.last().texto, 'Tipo de problema: Projetor → Cabo HDMI.')
        # Fora da lista não grava
        self.client.post(acao, {'acao': 'tipo', 'tipo': 'qualquer'})
        chamado.refresh_from_db()
        self.assertEqual(chamado.tipo, 'hdmi')

    def test_filtro_por_tipo_de_incidente_so_para_o_administrador(self):
        self.chamado(descricao='Problema de usuário', incidente='usuario')
        self.chamado(descricao='Problema de manutenção', incidente='manutencao')
        self.entrar(self.admin)
        painel = self.client.get(reverse('painel_controle'), {'incidente': 'manutencao'}).content.decode()
        self.assertIn('name="incidente"', painel)
        self.assertIn('Problema de manutenção', painel)
        self.assertNotIn('Problema de usuário', painel)
        # A equipe não vê o filtro (e o parâmetro não filtra)
        self.entrar(self.tecnico)
        painel = self.client.get(reverse('painel_controle'), {'incidente': 'manutencao'}).content.decode()
        self.assertNotIn('name="incidente"', painel)
        self.assertIn('Problema de usuário', painel)

    def test_resolver_e_fechar_pedem_texto(self):
        chamado = self.chamado()
        self.entrar(self.tecnico)
        self.acao(chamado, 'resolver', '   ')
        self.acao(chamado, 'fechar', '')
        chamado.refresh_from_db()
        self.assertEqual(chamado.situacao, Chamado.ABERTO)

    def test_fechar_sem_resolver_e_reabrir(self):
        chamado = self.chamado()
        self.entrar(self.tecnico)
        self.acao(chamado, 'fechar', 'Repetido do nº 1.')
        chamado.refresh_from_db()
        self.assertEqual(chamado.situacao, Chamado.FECHADO)
        self.assertEqual(chamado.responsavel, self.tecnico)
        self.acao(chamado, 'reabrir')
        chamado.refresh_from_db()
        self.assertEqual((chamado.situacao, chamado.concluido_em), (Chamado.ABERTO, None))

    def test_recado_fica_no_historico_sem_mudar_a_situacao(self):
        chamado = self.chamado()
        self.entrar(self.tecnico)
        self.acao(chamado, 'recado', 'Peça encomendada.')
        chamado.refresh_from_db()
        self.assertEqual(chamado.situacao, Chamado.ABERTO)
        self.assertEqual(chamado.historico.get().texto, 'Peça encomendada.')

    def test_coordenacao_ve_todos_mas_nao_atende(self):
        chamado = self.chamado()
        self.entrar(self.coordenador)
        self.assertContains(self.client.get(reverse('painel_controle')), 'Sala 5')
        resposta = self.client.get(reverse('detalhe_chamado', args=[chamado.pk]))
        self.assertContains(resposta, 'Não liga')
        self.assertNotContains(resposta, 'Assumir o chamado')
        self.assertEqual(self.acao(chamado, 'assumir').status_code, 403)

    def test_professor_ve_so_os_proprios(self):
        meu = self.chamado(aberto_por=self.professor, descricao='Meu problema')
        outro = self.chamado(aberto_por=self.outro_professor, descricao='Problema do colega')
        sem_login = self.chamado(descricao='Problema sem login')
        self.entrar(self.professor)
        html = self.client.get(reverse('lista_chamados')).content.decode()
        self.assertIn('Meu problema', html)
        self.assertNotIn('Problema do colega', html)
        self.assertNotIn('Problema sem login', html)
        self.assertEqual(self.client.get(reverse('detalhe_chamado', args=[meu.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('detalhe_chamado', args=[outro.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse('detalhe_chamado', args=[sem_login.pk])).status_code, 403)
        self.assertEqual(self.acao(meu, 'assumir').status_code, 403)

    def test_menu_chamados_para_a_equipe_e_meus_chamados_so_para_quem_abriu(self):
        self.entrar(self.tecnico)
        self.assertContains(self.client.get(reverse('home')), 'Tecnologia Educacional')
        self.entrar(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), 'Meus chamados')
        self.chamado(aberto_por=self.professor)
        self.assertContains(self.client.get(reverse('home')), 'Meus chamados')

    def test_equipe_nao_entra_nas_configuracoes(self):
        self.entrar(self.tecnico)
        for nome in ('configuracoes', 'lista_salas', 'lista_usuarios'):
            self.assertEqual(self.client.get(reverse(nome)).status_code, 403, nome)

    def test_lista_em_aberto_poe_quem_impede_a_aula_primeiro(self):
        self.chamado(descricao='Comum antigo')
        self.chamado(descricao='Urgente novo', impede_aula=True)
        self.chamado(descricao='Já resolvido', situacao=Chamado.RESOLVIDO)
        self.entrar(self.tecnico)
        html = self.client.get(reverse('painel_controle')).content.decode()
        self.assertLess(html.index('Urgente novo'), html.index('Comum antigo'))
        self.assertNotIn('Já resolvido', html)
        self.assertIn('Já resolvido', self.client.get(reverse('painel_controle'), {'situacao': 'resolvidos'}).content.decode())

    def test_so_o_administrador_exclui_e_pode_bloquear_a_rede(self):
        self.enviar()
        chamado = Chamado.objects.get()
        self.entrar(self.tecnico)
        self.assertEqual(self.client.post(reverse('excluir_chamado', args=[chamado.pk])).status_code, 403)
        self.entrar(self.admin)
        # Sem motivo, não exclui
        self.client.post(reverse('excluir_chamado', args=[chamado.pk]), {'bloquear': '1'})
        self.assertTrue(Chamado.objects.exists())
        self.client.post(reverse('excluir_chamado', args=[chamado.pk]), {'bloquear': '1', 'motivo': 'Brincadeira'})
        self.assertFalse(Chamado.objects.exists())
        self.assertTrue(RedeBloqueada.objects.filter(rede=chamado.rede).exists())
        self.assertTrue(EventoSeguranca.objects.filter(tipo=EventoSeguranca.CHAMADO, detalhe__contains='rede bloqueada').exists())
        self.assertTrue(EventoSeguranca.objects.filter(detalhe__contains='Motivo: Brincadeira').exists())
        self.client.post(reverse('desbloquear_rede', args=[RedeBloqueada.objects.get().pk]))
        self.assertFalse(RedeBloqueada.objects.exists())



class PainelDeControleTest(ChamadosBase):
    def test_botao_azul_no_menu_com_o_numero_em_aberto(self):
        self.chamado()
        self.chamado(situacao=Chamado.RESOLVIDO)
        for usuario in (self.tecnico, self.coordenador, self.admin):
            self.entrar(usuario)
            html = self.client.get(reverse('home')).content.decode()
            self.assertIn('class="menu-destaque"', html)
            self.assertIn('title="Painel de controle: chamados das salas">Painel <span class="menu-contador" data-contador-chamados aria-label="1 chamado em aberto">1</span>', html)
        self.entrar(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), 'class="menu-destaque')

    def test_professor_nao_abre_o_painel(self):
        self.entrar(self.professor)
        self.assertEqual(self.client.get(reverse('painel_controle')).status_code, 403)

    def test_chamados_virou_parte_do_painel(self):
        self.entrar(self.tecnico)
        resposta = self.client.get(reverse('lista_chamados'), {'situacao': 'todos', 'sala': self.sala5.pk})
        self.assertRedirects(resposta, f"{reverse('painel_controle')}?situacao=todos&sala={self.sala5.pk}")

    def test_resumo_do_topo(self):
        self.chamado(impede_aula=True)
        self.chamado(situacao=Chamado.EM_ATENDIMENTO)
        self.chamado(situacao=Chamado.RESOLVIDO, concluido_em=timezone.now())
        self.entrar(self.tecnico)
        resumo = self.client.get(reverse('painel_controle')).context['resumo']
        self.assertEqual(resumo, {'abertos': 1, 'atendimento': 1, 'aguardando': 0, 'atrasados': 0, 'impedem': 1, 'resolvidos_hoje': 1})

    def test_atualizacao_traz_so_o_resumo_e_a_tabela_com_os_filtros(self):
        self.chamado(descricao='Da sala cinco')
        self.chamado(sala=self.sala6, descricao='Da sala seis')
        self.entrar(self.tecnico)
        resposta = self.client.get(reverse('painel_controle'), {'sala': self.sala6.pk}, HTTP_X_PAINEL_PARCIAL='1')
        html = resposta.content.decode()
        self.assertNotIn('<html', html)
        self.assertIn('data-abertos="2"', html)  # o resumo conta todos
        self.assertIn('Da sala seis', html)
        self.assertNotIn('Da sala cinco', html)
        self.assertIn('Atualizado às', html)

    def test_pagina_do_painel_carrega_o_script_e_nao_tem_estilo_inline(self):
        self.entrar(self.tecnico)
        html = self.client.get(reverse('painel_controle')).content.decode()
        self.assertIn('js/painel_controle.js', html)
        self.assertIn('data-painel-ao-vivo', html)
        self.assertNotIn(' style="', html)
        self.assertNotRegex(html, r'\son[a-z]+="')

    def test_paginacao_nao_leva_o_pedido_de_atualizacao(self):
        for _ in range(55):
            self.chamado()
        self.entrar(self.tecnico)
        html = self.client.get(reverse('painel_controle'), HTTP_X_PAINEL_PARCIAL='1').content.decode()
        self.assertIn('page=2', html)
        self.assertNotIn('parcial', html)



class AvisoEmTodasAsPaginasTest(ChamadosBase):
    def test_script_do_aviso_so_para_quem_acompanha(self):
        for usuario, carrega in ((self.tecnico, True), (self.coordenador, True), (self.admin, True), (self.professor, False)):
            self.entrar(usuario)
            for nome in ('home', 'reservas'):
                html = self.client.get(reverse(nome)).content.decode()
                self.assertEqual('js/chamados_alerta.js' in html, carrega, f'{usuario} em {nome}')
        self.client.logout()
        self.assertNotContains(self.client.get(self.endereco()), 'chamados_alerta.js')

    def test_api_traz_os_numeros_e_so_os_novos_em_aberto(self):
        antigo = self.chamado()
        self.chamado(situacao=Chamado.RESOLVIDO)
        novo = self.chamado(sala=self.sala6, tipo='internet', impede_aula=True)
        self.entrar(self.tecnico)
        dados = self.client.get(reverse('api_chamados_novos')).json()
        self.assertEqual((dados['em_aberto'], dados['maior'], dados['novos']), (2, novo.pk, []))
        dados = self.client.get(reverse('api_chamados_novos'), {'desde': antigo.pk}).json()
        self.assertEqual(dados['novos'], [{'numero': novo.pk, 'aviso': f'nº {novo.pk} · Sala 6 · Internet · impede a aula',
                                           'urgente': True}])

    def test_api_fechada_para_professor_e_sem_login(self):
        self.assertEqual(self.client.get(reverse('api_chamados_novos')).status_code, 302)
        self.entrar(self.professor)
        self.assertEqual(self.client.get(reverse('api_chamados_novos')).status_code, 403)


class SalasTest(ChamadosBase):
    def test_cria_varias_salas_de_uma_vez_sem_repetir(self):
        self.entrar(self.admin)
        resposta = self.client.post(reverse('lista_salas'), {'nomes': 'Sala 1\nSala 2\n\nsala 5\nSala 2'}, follow=True)
        self.assertEqual(set(SalaDeAula.objects.values_list('nome', flat=True)), {'Sala 1', 'Sala 2', 'Sala 5', 'Sala 6'})
        self.assertContains(resposta, '2 salas criadas')
        codigos = list(SalaDeAula.objects.values_list('codigo', flat=True))
        self.assertEqual(len(set(codigos)), len(codigos))

    def test_salas_nao_aparecem_nas_reservas(self):
        self.entrar(self.admin)
        for nome in ('disponibilidade', 'reservas', 'relatorios'):
            self.assertNotContains(self.client.get(reverse(nome)), 'Sala 5', msg_prefix=nome)

    def test_placa_de_uma_sala_e_folha_so_com_as_ativas(self):
        self.sala6.ativa = False
        self.sala6.save()
        self.entrar(self.admin)
        resposta = self.client.get(reverse('qr_sala', args=[self.sala5.pk]))
        self.assertContains(resposta, '<svg')
        self.assertNotContains(resposta, 'Gerar novo QR')  # o botão saiu da tela (04/12/2026)
        self.assertContains(resposta, self.endereco())
        folha = self.client.get(reverse('placas_salas')).content.decode()
        self.assertIn('Sala 5', folha)
        self.assertNotIn('Sala 6', folha)

    def test_adesivo_para_chamar_a_tecnologia_educacional(self):
        self.sala6.ativa = False
        self.sala6.save()
        self.entrar(self.admin)
        # A folha de placas oferece o formato adesivo
        self.assertContains(self.client.get(reverse('placas_salas')), '?formato=adesivo')
        folha = self.client.get(reverse('placas_salas'), {'formato': 'adesivo'}).content.decode()
        self.assertIn('Precisa da Tecnologia Educacional?', folha)
        self.assertIn('class="adesivo-icones"', folha)  # ícones 2D dos equipamentos
        self.assertEqual(folha.count('class="adesivo"'), 1)  # só a Sala 5 está ativa
        self.assertIn('<div class="adesivo-qr"><svg', folha)  # o endereço da sala vai dentro do QR
        self.assertNotIn('Sala 6', folha)
        self.assertIn('1 adesivo · 1 folha A4', folha)
        # Cópias de cada sala (1, 2, 4 ou 8); valor fora da lista volta a 1
        quatro = self.client.get(reverse('qr_sala', args=[self.sala5.pk]), {'formato': 'adesivo', 'copias': '4'})
        self.assertEqual(quatro.content.decode().count('class="adesivo"'), 4)
        self.assertIn('4 adesivos · 2 folhas A4', quatro.content.decode())  # 2 por folha A4 em retrato
        estranho = self.client.get(reverse('placas_salas'), {'formato': 'adesivo', 'copias': '99'})
        self.assertEqual(estranho.content.decode().count('class="adesivo"'), 1)
        # "Ver em PDF": abre o PDF dos adesivos no navegador (2 por folha: 4 cópias = 2 páginas)
        self.assertIn('pdf=1', folha)
        pdf = self.client.get(reverse('qr_sala', args=[self.sala5.pk]), {'formato': 'adesivo', 'copias': '4', 'pdf': '1'})
        self.assertEqual(pdf['Content-Type'], 'application/pdf')
        self.assertTrue(pdf['Content-Disposition'].startswith('inline'))
        self.assertTrue(pdf.content.startswith(b'%PDF'))
        self.assertEqual(len(re.findall(rb'/Type /Page[^s]', pdf.content)), 2)
        self.assertIn(b'Poppins', pdf.content)  # a mesma fonte das telas, embutida no PDF
        # Só o administrador
        self.entrar(self.coordenador)
        self.assertEqual(self.client.get(reverse('placas_salas'), {'formato': 'adesivo', 'pdf': '1'}).status_code, 403)
        self.entrar(self.admin)
        # Sem o formato, continua a placa A4 de sempre
        self.assertNotIn('class="adesivo"', self.client.get(reverse('placas_salas')).content.decode())

    def test_so_o_administrador_cuida_das_salas(self):
        self.entrar(self.coordenador)
        self.assertEqual(self.client.get(reverse('lista_salas')).status_code, 403)
        self.assertEqual(self.client.post(reverse('alternar_sala', args=[self.sala5.pk])).status_code, 403)

    def test_ordem_natural_dos_nomes(self):
        nomes = ['Sala 10', 'Sala 2', 'Sala 1']
        self.assertEqual(sorted(nomes, key=ordem_natural), ['Sala 1', 'Sala 2', 'Sala 10'])


class RegistrarAtendimentoTest(ChamadosBase):
    """Atendimento presencial já feito (como a planilha antiga de suporte): nasce resolvido, sem avisos"""

    def dados(self, **campos):
        quando = timezone.localtime() - timedelta(hours=1)
        dados = {'quando': quando.strftime('%Y-%m-%dT%H:%M'), 'sala': self.sala5.pk, 'professor': 'Paula  Teste',
                 'tipo': 'lousa', 'descricao': '', 'solucao': 'Calibrei a lousa.'}
        dados.update(campos)
        return dados

    def test_equipe_registra_e_o_chamado_ja_nasce_resolvido(self):
        self.entrar(self.tecnico)
        self.assertContains(self.client.get(reverse('painel_controle')), reverse('registrar_atendimento'))
        pagina = self.client.get(reverse('registrar_atendimento'))
        self.assertContains(pagina, 'Registrar atendimento')
        self.assertNotContains(pagina, 'name="incidente"')  # o tipo de incidente é só do administrador
        resposta = self.client.post(reverse('registrar_atendimento'), self.dados())
        chamado = Chamado.objects.get()
        self.assertRedirects(resposta, reverse('detalhe_chamado', args=[chamado.pk]))
        self.assertEqual((chamado.situacao, chamado.responsavel, chamado.aberto_por, chamado.tipo, chamado.professor),
                         (Chamado.RESOLVIDO, self.tecnico, self.tecnico, 'lousa', 'Paula Teste'))
        self.assertEqual(chamado.solucao, 'Calibrei a lousa.')
        # O horário é o informado, e os prazos ficam cumpridos (atendido na hora)
        self.assertEqual(chamado.aberto_em, chamado.concluido_em)
        self.assertEqual(chamado.prazo_resolver, chamado.concluido_em)
        self.assertEqual(list(chamado.historico.values_list('situacao', flat=True)), [Chamado.ABERTO, Chamado.RESOLVIDO])
        self.assertEqual(len(mail.outbox), 0)  # ninguém é avisado

    def test_administrador_ja_classifica_o_tipo_de_incidente(self):
        self.entrar(self.admin)
        self.assertContains(self.client.get(reverse('registrar_atendimento')), 'name="incidente"')
        self.client.post(reverse('registrar_atendimento'), self.dados(incidente='usuario', outro='1'))
        self.assertEqual(Chamado.objects.get().incidente, 'usuario')

    def test_validacoes_e_permissao(self):
        self.entrar(self.tecnico)
        futuro = (timezone.localtime() + timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        self.assertContains(self.client.post(reverse('registrar_atendimento'), self.dados(quando=futuro)),
                            'não pode estar no futuro')
        self.assertContains(self.client.post(reverse('registrar_atendimento'), self.dados(solucao='  ')), 'Escreva a solução')
        self.assertFalse(Chamado.objects.exists())
        for usuario in (self.coordenador, self.professor):
            self.entrar(usuario)
            self.assertEqual(self.client.get(reverse('registrar_atendimento')).status_code, 403)


class TelaNovaDoRegistrarTest(ChamadosBase):
    """Registrar atendimento (07/12/2026): equipamento em botões com ícone, atalhos de horário e Você resolveu hoje"""

    dados = RegistrarAtendimentoTest.dados

    def test_equipamento_em_botoes_com_icone_e_atalhos_de_horario(self):
        self.entrar(self.tecnico)
        html = self.client.get(reverse('registrar_atendimento')).content.decode()
        self.assertEqual(html.count('type="radio" name="tipo"'), len(Chamado.TIPOS_ATUAIS))
        self.assertIn('opcoes-equipamento', html)
        self.assertIn('class="icone-chamado"', html)
        for minutos in (0, 15, 30, 60):
            self.assertIn(f'data-minutos="{minutos}"', html)
        resposta = self.client.post(reverse('registrar_atendimento'), self.dados(tipo=''))
        self.assertContains(resposta, 'Escolha o equipamento.')
        self.assertFalse(Chamado.objects.exists())

    def test_cabecalho_so_com_titulo_e_seta_de_voltar(self):
        """10/12/2026: sem o parágrafo de explicação; o botão "← Painel de controle" virou só a seta"""
        self.entrar(self.tecnico)
        html = self.client.get(reverse('registrar_atendimento')).content.decode()
        self.assertIn(f'class="voltar-seta" href="{reverse("painel_controle")}" aria-label="Voltar ao Painel de controle"', html)
        self.assertNotIn('← Painel de controle', html)
        self.assertNotIn('Ninguém recebe aviso', html)

    def test_equipamentos_menos_usados_atras_de_mostrar_mais(self):
        """10/12/2026: de "Interface de áudio" para baixo ficam escondidos até tocar em "Mostrar mais";
        se um deles voltou escolhido (erro no formulário), já aparecem todos"""
        self.entrar(self.tecnico)
        html = self.client.get(reverse('registrar_atendimento')).content.decode()
        self.assertIn('data-mostrar-equipamentos', html)
        extras = len(Chamado.TIPOS_ATUAIS) - 6
        self.assertEqual(html.count('data-equipamento-extra hidden'), extras)
        self.assertLess(html.index('Amplificador de Áudio'), html.index('data-equipamento-extra hidden'))
        resposta = self.client.post(reverse('registrar_atendimento'), self.dados(tipo='webcam', solucao='  '))
        html = resposta.content.decode()
        self.assertNotIn('data-equipamento-extra hidden', html)
        self.assertNotIn('data-mostrar-equipamentos', html)

    def _turmas(self):
        """Duas turmas do ano: a 71 na Sala 6 e a 72 sem sala"""
        from ..models import Segmento, Turma, ano_atual
        Turma.objects.all().delete()
        segmento = Segmento.objects.order_by('ordem').first()
        com_sala = Turma.objects.create(nome='71', ano=ano_atual(), segmento=segmento, sala=self.sala6)
        sem_sala = Turma.objects.create(nome='72', ano=ano_atual(), segmento=segmento)
        Turma.objects.create(nome='73', ano=ano_atual() - 1, segmento=segmento, sala=self.sala5)  # de outro ano
        return segmento, com_sala, sem_sala

    def test_turma_no_lugar_da_sala_com_a_sala_em_cinza(self):
        """10/12/2026: Segmento e Turma na mesma linha; a lista leva a sala de cada turma; o campo Sala fica escondido"""
        segmento, com_sala, sem_sala = self._turmas()
        self.entrar(self.tecnico)
        html = self.client.get(reverse('registrar_atendimento')).content.decode()
        linha = html[html.index('registrar-linha-sempre-dupla'):html.index('id="id_professor"')]
        self.assertIn('id="id_segmento"', linha)
        self.assertIn('id="id_turma"', linha)
        self.assertIn('data-combo-turma-chamado', linha)
        self.assertIn('>Turma/Sala</label>', linha)
        self.assertIn('<div data-sala-avulsa hidden>', html)
        self.assertIn(f'<option value="{com_sala.pk}">71 · Sala 6</option>', html)
        self.assertIn(f'<option value="{sem_sala.pk}">72 · sem sala</option>', html)
        self.assertNotIn('>73 ·', html)
        self.assertIn('"nome": "71", "segmento": "%d", "grupo": "%s", "sala": "Sala 6"' % (segmento.pk, segmento.nome), html)

    def test_turma_manda_o_chamado_para_a_sala_dela(self):
        _, com_sala, sem_sala = self._turmas()
        self.entrar(self.tecnico)
        dados = self.dados(turma=com_sala.pk)
        del dados['sala']
        self.client.post(reverse('registrar_atendimento'), dados)
        self.assertEqual(Chamado.objects.get().sala, self.sala6)
        # Turma sem sala: pede a sala e abre o campo; com a sala escolhida, registra
        dados = self.dados(turma=sem_sala.pk)
        del dados['sala']
        resposta = self.client.post(reverse('registrar_atendimento'), dados)
        self.assertContains(resposta, 'A turma 72 não tem sala cadastrada: escolha a sala.')
        self.assertContains(resposta, '<div data-sala-avulsa>')
        self.client.post(reverse('registrar_atendimento'), self.dados(turma=sem_sala.pk, sala=self.sala5.pk))
        self.assertEqual(Chamado.objects.order_by('-pk').first().sala, self.sala5)
        # Nem turma nem sala
        dados = self.dados()
        del dados['sala']
        self.assertContains(self.client.post(reverse('registrar_atendimento'), dados), 'Escolha a turma.')
        self.assertEqual(Chamado.objects.count(), 2)

    def test_pelo_qr_a_sala_vem_escolhida_e_aparece(self):
        self._turmas()
        self.entrar(self.tecnico)
        html = self.client.get(reverse('registrar_atendimento') + f'?sala={self.sala5.pk}').content.decode()
        self.assertIn('<div data-sala-avulsa>', html)
        self.assertIn(f'<option value="{self.sala5.pk}" selected>', html)

    def test_sem_turmas_no_ano_fica_so_a_sala(self):
        from ..models import Turma
        Turma.objects.all().delete()
        self.entrar(self.tecnico)
        html = self.client.get(reverse('registrar_atendimento')).content.decode()
        self.assertNotIn('id="id_turma"', html)
        self.assertNotIn('id="id_segmento"', html)
        self.assertIn('id="id_sala"', html)
        dados = self.dados()
        del dados['sala']
        resposta = self.client.post(reverse('registrar_atendimento'), dados)
        self.assertFalse(Chamado.objects.exists())
        self.assertEqual(resposta.status_code, 200)

    def test_salas_da_escola_por_segmento(self):
        """10/12/2026: 42 salas; o mesmo nome existe em mais de um segmento (cada prédio tem a sua numeração) e o
        segmento fica ligado à sala, fora do nome. Rodar de novo não duplica. Nas listas, o segmento vai ao lado."""
        from collections import Counter

        from ..management.commands.popular_demo import criar_salas_da_escola
        from ..models import Segmento
        SalaDeAula.objects.all().delete()
        criar_salas_da_escola()
        criar_salas_da_escola()
        contagem = Counter(SalaDeAula.objects.values_list('segmento__nome', flat=True))
        self.assertEqual(contagem, {'EF I': 17, 'EF II': 13, 'EM': 12})
        self.assertEqual(set(SalaDeAula.objects.filter(nome='Sala 5').values_list('segmento__nome', flat=True)),
                         {'EF I', 'EF II'})
        self.assertFalse(SalaDeAula.objects.filter(nome__contains=' · ').exists())
        self.assertFalse(SalaDeAula.objects.filter(nome='Sala 22').exists())
        from ..forms_chamados import RegistrarAtendimentoForm
        rotulos = [r for _, r in RegistrarAtendimentoForm().fields['sala'].choices]
        self.assertIn('Sala 5 · EF I', rotulos)
        self.assertIn('Sala 5 · EF II', rotulos)
        # Tela de salas: só o nome; mesmo nome no mesmo segmento não pode, em outro pode
        self.entrar(self.admin)
        html = self.client.get(reverse('lista_salas')).content.decode()
        self.assertNotIn('Sala 5 · EF I', html)
        ef1, em = Segmento.objects.get(nome='EF I'), Segmento.objects.get(nome='EM')
        sala = SalaDeAula.objects.get(nome='Sala 5', segmento=ef1)
        resposta = self.client.post(reverse('editar_sala', args=[sala.pk]), {'nome': 'sala 6', 'segmento': ef1.pk})
        self.assertContains(resposta, 'Já existe uma sala com esse nome neste segmento.')
        self.client.post(reverse('editar_sala', args=[sala.pk]), {'nome': 'Sala 25', 'segmento': em.pk})
        sala.refresh_from_db()
        self.assertEqual((sala.nome, sala.segmento), ('Sala 25', em))
        # Em lote: o nome que já existe em outro segmento é criado neste
        self.client.post(reverse('lista_salas'), {'nomes': 'Sala 1', 'segmento': em.pk})
        self.assertTrue(SalaDeAula.objects.filter(nome='Sala 1', segmento=em).exists())

    def test_registrar_guarda_a_turma(self):
        """10/12/2026: o chamado guarda a turma escolhida no Registrar atendimento"""
        _, com_sala, _ = self._turmas()
        self.entrar(self.tecnico)
        dados = self.dados(turma=com_sala.pk)
        del dados['sala']
        self.client.post(reverse('registrar_atendimento'), dados)
        self.assertEqual(Chamado.objects.get().turma, com_sala)

    def test_voce_resolveu_hoje(self):
        self.entrar(self.tecnico)
        self.assertContains(self.client.get(reverse('registrar_atendimento')), 'Nada ainda.')
        self.client.post(reverse('registrar_atendimento'), self.dados(outro='1'))
        ontem = (timezone.localtime() - timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        self.client.post(reverse('registrar_atendimento'), self.dados(quando=ontem, sala=self.sala6.pk))
        # De outra pessoa não aparece
        self.chamado(sala=self.sala6, situacao=Chamado.RESOLVIDO, responsavel=self.admin, concluido_em=timezone.now())
        html = self.client.get(reverse('registrar_atendimento')).content.decode()
        self.assertIn('Você resolveu hoje <span class="contador-titulo">1</span>', html)
        self.assertEqual(html.count('Sala 5</strong>'), 1)
        self.assertNotIn('Sala 6</strong>', html)


class MelhoriasDoRegistrarTest(ChamadosBase):
    """Registrar atendimento comparado ao AppSheet: sugestões, professores, QR da sala e "lançar outro" com a hora"""

    def dados(self, **campos):
        quando = timezone.localtime() - timedelta(hours=1)
        dados = {'quando': quando.strftime('%Y-%m-%dT%H:%M'), 'sala': self.sala5.pk, 'professor': 'Paula Teste',
                 'tipo': 'projetor', 'descricao': 'Não liga', 'solucao': 'Liguei pelo controle'}
        dados.update(campos)
        return dados

    def test_sugestoes_de_problema_e_solucao_por_equipamento(self):
        import json
        self.entrar(self.tecnico)
        pagina = self.client.get(reverse('registrar_atendimento'))
        self.assertContains(pagina, 'data-sugestoes="problemas"')
        self.assertContains(pagina, 'registrar-atendimento.js')
        html = pagina.content.decode()
        bruto = re.search(r'<script id="sugestoes-atendimento" type="application/json">(.*?)</script>', html, re.S).group(1)
        sugestoes = json.loads(bruto)
        self.assertIn('Não liga', sugestoes['problemas']['projetor'])
        self.assertIn('Calibrei a lousa', sugestoes['solucoes']['lousa'])
        self.assertIn('Orientei o professor', sugestoes['solucoes']['lousa'])  # vale para todos
        # Todo equipamento do formulário tem a sua lista
        for tipo, _ in Chamado.TIPOS_ATUAIS:
            self.assertIn(tipo, sugestoes['problemas'])
            self.assertIn(tipo, sugestoes['solucoes'])

    def test_professor_com_sugestoes(self):
        self.chamado(professor='Marta  Exemplo')
        self.entrar(self.tecnico)
        pagina = self.client.get(reverse('registrar_atendimento'))
        self.assertContains(pagina, 'list="professores-sugeridos"')
        self.assertContains(pagina, '<option value="Marta Exemplo">')
        self.assertContains(pagina, f'<option value="{self.professor.first_name}')  # professor com conta

    def test_lancar_outro_mantem_a_data_e_a_hora(self):
        self.entrar(self.tecnico)
        dados = self.dados(outro='1')
        resposta = self.client.post(reverse('registrar_atendimento'), dados)
        self.assertRedirects(resposta, f"{reverse('registrar_atendimento')}?quando={dados['quando']}")
        self.assertContains(self.client.get(resposta['Location']), f'value="{dados["quando"]}"')
        self.assertEqual(self.client.get(reverse('registrar_atendimento'), {'quando': 'xyz'}).status_code, 200)

    def test_qr_da_sala_leva_a_equipe_ao_registrar_com_a_sala(self):
        self.assertNotContains(self.client.get(self.endereco()), 'Registrar atendimento nesta sala')  # sem login
        self.entrar(self.professor)
        self.assertNotContains(self.client.get(self.endereco()), 'Registrar atendimento nesta sala')
        self.entrar(self.tecnico)
        pagina = self.client.get(self.endereco())
        link = f"{reverse('registrar_atendimento')}?sala={self.sala5.pk}"
        self.assertContains(pagina, link)
        self.assertContains(self.client.get(link), f'<option value="{self.sala5.pk}" selected>')

    def test_problemas_que_mais_se_repetem_no_relatorio(self):
        self.chamado(descricao='Não liga.')
        self.chamado(descricao='não  liga')
        self.chamado(descricao='Sem imagem')
        self.chamado(tipo='notebook', descricao='Não liga')
        self.entrar(self.tecnico)
        resposta = self.client.get(reverse('relatorio_chamados'))
        self.assertEqual(resposta.context['chamados']['problemas_comuns'],
                         [{'equipamento': 'Projetor', 'problema': 'Não liga', 'total': 2}])
        self.assertContains(resposta, 'Problemas que mais se repetem')


class RelatorioIncidentesTest(ChamadosBase):
    def test_tipo_de_incidente_por_segmento_e_atendente_so_para_o_administrador(self):
        from ..models import Segmento
        infantil = Segmento.objects.create(nome='Infantil')
        self.sala5.segmento = infantil
        self.sala5.save()
        agora = timezone.now()
        self.chamado(incidente='tecnico', responsavel=self.tecnico, situacao=Chamado.RESOLVIDO, concluido_em=agora)
        self.chamado(incidente='tecnico', responsavel=self.tecnico, situacao=Chamado.RESOLVIDO, concluido_em=agora)
        self.chamado(sala=self.sala6, incidente='usuario')
        self.chamado(sala=self.sala6)  # sem classificar
        self.entrar(self.admin)
        html = self.client.get(reverse('relatorios')).content.decode()
        self.assertIn('Tipo de incidente', html)
        self.assertIn('Sem classificar', html)
        texto = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html))
        self.assertIn('Infantil 0 2 0 0 2', texto)       # Usuário, Técnico, Manutenção, Sem classificar, Total
        self.assertIn('Sem segmento 1 0 0 1 2', texto)
        self.assertIn('Tiago Técnico 0 2 0 0 2', texto)   # por atendente
        self.entrar(self.tecnico)
        self.assertNotIn('Sem classificar', self.client.get(reverse('relatorios')).content.decode())


class RelatorioDeChamadosTest(ChamadosBase):
    """Relatórios → Chamados: a página com gráficos, a planilha e o PDF, com os mesmos filtros"""

    def setUp(self):
        from ..models import Segmento
        self.medio = Segmento.objects.create(nome='Infantil', nome_completo='Educação Infantil', cor='verde')
        self.sala6.segmento = self.medio
        self.sala6.save()
        agora = timezone.now()
        self.chamado(tipo='projetor', incidente='tecnico', responsavel=self.tecnico, situacao=Chamado.RESOLVIDO,
                     concluido_em=agora + timedelta(minutes=40))
        self.chamado(sala=self.sala6, tipo='hdmi', descricao='=HIPERLINK("x")', impede_aula=True)

    def test_so_quem_ve_os_chamados(self):
        for nome in ('relatorio_chamados', 'relatorio_chamados_planilha', 'relatorio_chamados_pdf'):
            self.entrar(self.professor)
            self.assertEqual(self.client.get(reverse(nome)).status_code, 403)
            for usuario in (self.tecnico, self.coordenador, self.admin):
                self.entrar(usuario)
                self.assertEqual(self.client.get(reverse(nome)).status_code, 200)

    def test_um_grafico_de_salas_para_cada_segmento(self):
        """10/12/2026: a Sala 5 do EF I e a do EF II são salas diferentes; cada segmento tem o seu gráfico de salas,
        só com o nome da sala, na ordem dos segmentos e sem segmento no fim"""
        from ..models import Segmento
        ef1, ef2 = Segmento.objects.get(nome='EF I'), Segmento.objects.get(nome='EF II')
        self.sala5.segmento = ef1
        self.sala5.save()
        outra5 = SalaDeAula.objects.create(nome='Sala 5', segmento=ef2)
        sem = SalaDeAula.objects.create(nome='Depósito')
        self.chamado(sala=outra5)
        self.chamado(sala=outra5)
        self.chamado(sala=sem)
        self.entrar(self.tecnico)
        resposta = self.client.get(reverse('relatorio_chamados'))
        grupos = resposta.context['chamados']['graficos']['salas_por_segmento']
        ordem = sorted([ef1, ef2, self.medio], key=lambda s: (s.ordem, s.nome))
        self.assertEqual([g['segmento'] for g in grupos], [s.nome for s in ordem] + ['Sem segmento'])
        por_nome = {g['segmento']: g for g in grupos}
        self.assertEqual((por_nome[ef1.nome]['rotulos'], por_nome[ef1.nome]['valores']), (['Sala 5'], [1]))
        self.assertEqual((por_nome[ef2.nome]['rotulos'], por_nome[ef2.nome]['valores']), (['Sala 5'], [2]))
        self.assertEqual(por_nome['Sem segmento']['cor'], 'cinza')
        for g in grupos:
            self.assertContains(resposta, f'id="{g["id"]}"')
        self.assertNotContains(resposta, 'id="grafico-sala"')

    def test_download_em_cada_grafico(self):
        """10/12/2026: o botão Download (PNG) em cada gráfico, como na seção Gráficos de Relatórios"""
        self.entrar(self.admin)
        resposta = self.client.get(reverse('relatorio_chamados'))
        html = resposta.content.decode()
        graficos = resposta.context['chamados']['graficos']
        ids = ['grafico-tempo', 'grafico-equipamento', 'grafico-segmento', 'grafico-situacao', 'grafico-atendente',
               'grafico-incidente'] + [g['id'] for g in graficos['salas_por_segmento']]
        for id_grafico in ids:
            self.assertIn(f'id="{id_grafico}"', html)
            self.assertIn(f'data-salvar-grafico="{id_grafico}"', html)
        self.assertEqual(html.count('data-salvar-grafico='), len(ids))
        self.assertIn('data-arquivo="chamados-por-sala-infantil"', html)
        self.assertIn('salvar-grafico.js', html)
        self.assertIn('data-periodo-graficos', html)

    def test_pagina_com_graficos_e_aba_em_relatorios(self):
        self.entrar(self.tecnico)
        resposta = self.client.get(reverse('relatorio_chamados'))
        self.assertContains(resposta, 'id="grafico-equipamento"')
        self.assertContains(resposta, 'id="graficos-chamados"')
        self.assertContains(resposta, 'relatorio-chamados.js')
        self.assertNotContains(resposta, 'id="grafico-incidente"')  # tipo de incidente: só o administrador
        self.assertNotContains(resposta, 'name="incidente"')
        graficos = resposta.context['chamados']['graficos']
        self.assertEqual(sorted(graficos['equipamento']['rotulos']), ['Cabo HDMI', 'Projetor'])
        self.assertEqual(graficos['segmento']['rotulos'], ['Educação Infantil', 'Sem segmento'])
        self.assertEqual(graficos['segmento']['cores'], ['verde', 'cinza'])
        self.assertEqual(graficos['tempo']['por'], 'dia')
        self.assertEqual(sum(graficos['tempo']['valores']), 2)
        self.assertContains(self.client.get(reverse('relatorios')), reverse('relatorio_chamados'))
        self.entrar(self.professor)
        self.assertNotContains(self.client.get(reverse('relatorios')), reverse('relatorio_chamados'))

    def test_filtros(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('relatorio_chamados'), {'segmento': self.medio.pk})
        self.assertEqual(resposta.context['chamados']['total'], 1)
        self.assertEqual(self.client.get(reverse('relatorio_chamados'), {'tipo': 'projetor'}).context['chamados']['total'], 1)
        self.assertEqual(self.client.get(reverse('relatorio_chamados'), {'sala': self.sala5.pk}).context['chamados']['total'], 1)
        self.assertEqual(self.client.get(reverse('relatorio_chamados'), {'incidente': 'tecnico'}).context['chamados']['total'], 1)
        self.assertContains(self.client.get(reverse('relatorio_chamados')), 'id="grafico-incidente"')
        # O mês passado não tem chamados
        inicio = (timezone.localdate().replace(day=1) - timedelta(days=1)).replace(day=1)
        vazio = self.client.get(reverse('relatorio_chamados'), {'data_inicio': inicio.isoformat()})
        self.assertContains(vazio, 'Nenhum chamado para este filtro')
        # O incidente é ignorado para quem não é administrador
        self.entrar(self.tecnico)
        self.assertEqual(self.client.get(reverse('relatorio_chamados'), {'incidente': 'usuario'}).context['chamados']['total'], 2)

    def test_turma_na_pagina_planilha_pdf_e_ficha(self):
        """10/12/2026: a turma gravada; sem ela, pelo QR, a única turma da sala; com várias, "71 / 72" no relatório"""
        from ..models import Turma, ano_atual
        Turma.objects.all().delete()
        segmento = self.sala6.segmento
        t71 = Turma.objects.create(nome='71', ano=ano_atual(), segmento=segmento, sala=self.sala5)
        Turma.objects.create(nome='9', ano=ano_atual(), segmento=segmento, sala=self.sala6)
        Turma.objects.create(nome='10', ano=ano_atual(), segmento=segmento, sala=self.sala6)
        Chamado.objects.all().delete()
        self.enviar()
        self.enviar(sala=self.sala6, tipo='hdmi')
        pelo_qr5 = Chamado.objects.get(sala=self.sala5)
        pelo_qr6 = Chamado.objects.get(sala=self.sala6)
        self.assertEqual(pelo_qr5.turma, t71)       # a sala tem uma turma só
        self.assertIsNone(pelo_qr6.turma)            # duas turmas na mesma sala: não dá para saber
        self.entrar(self.admin)
        lista = {c.pk: c.nome_turma for c in self.client.get(reverse('relatorio_chamados')).context['chamados']['chamados']}
        self.assertEqual(lista, {pelo_qr5.pk: '71', pelo_qr6.pk: '9 / 10'})
        self.assertContains(self.client.get(reverse('relatorio_chamados')), '<th scope="col">Turma</th>')
        planilha = self.client.get(reverse('relatorio_chamados_planilha')).content.decode('utf-8')
        self.assertIn(';9 / 10;Cabo HDMI;', planilha)
        self.assertEqual(self.client.get(reverse('relatorio_chamados_pdf')).status_code, 200)
        self.assertContains(self.client.get(reverse('detalhe_chamado', args=[pelo_qr6.pk])), '<dt>Turma</dt><dd>9 / 10</dd>')

    def test_planilha(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('relatorio_chamados_planilha'))
        self.assertEqual(resposta['Content-Type'], 'text/csv; charset=utf-8')
        linhas = resposta.content.decode('utf-8').lstrip('\ufeff').splitlines()
        self.assertTrue(linhas[0].startswith('Nº;Aberto em;Sala;Segmento;Turma;Equipamento'))
        self.assertTrue(linhas[0].endswith('Tipo de incidente'))
        self.assertEqual(len(linhas), 3)
        self.assertIn(';Projetor;Não;Paula Teste;Resolvido;Tiago Técnico;', linhas[1])
        self.assertIn(';40 min;', linhas[1])
        self.assertIn('Educação Infantil;;Cabo HDMI;Sim', linhas[2])
        self.assertIn("'=HIPERLINK", linhas[2])  # não vira fórmula no Excel
        self.entrar(self.coordenador)
        cabecalho = self.client.get(reverse('relatorio_chamados_planilha')).content.decode('utf-8').splitlines()[0]
        self.assertNotIn('Tipo de incidente', cabecalho)

    def test_pdf(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('relatorio_chamados_pdf'), {'tipo': 'hdmi'})
        self.assertEqual(resposta['Content-Type'], 'application/pdf')
        self.assertTrue(resposta.content.startswith(b'%PDF'))
        self.assertIn('attachment; filename="chamados-', resposta['Content-Disposition'])
        vazio = self.client.get(reverse('relatorio_chamados_pdf'), {'data_inicio': '2020-01-01', 'data_fim': '2020-01-31'})
        self.assertTrue(vazio.content.startswith(b'%PDF'))

    def test_duracao_ate_concluir(self):
        from ..services.relatorio_chamados import _duracao_ate_concluir
        aberto = timezone.now()
        for minutos, texto in ((45, '45 min'), (60, '1 h'), (130, '2 h 10'), (3 * 24 * 60, '3 dias')):
            c = Chamado(aberto_em=aberto, concluido_em=aberto + timedelta(minutes=minutos))
            self.assertEqual(_duracao_ate_concluir(c), texto)
        self.assertEqual(_duracao_ate_concluir(Chamado(aberto_em=aberto)), '')


class PainelNoCelularTest(ChamadosBase):
    """Painel de controle no celular (07/12/2026): cada chamado vira um cartão (classes cc-*), com a data curta"""

    def test_celulas_com_classe_e_data_curta(self):
        self.chamado()
        self.entrar(self.tecnico)
        html = self.client.get(reverse('painel_controle')).content.decode()
        for classe in ('cc-numero', 'cc-sala', 'cc-problema', 'cc-professor', 'cc-aberto', 'cc-situacao', 'cc-prazo'):
            self.assertIn(f'class="{classe}"', html)
        self.assertIn('<span class="texto-curto">', html)

    def test_linha_de_botoes_nao_alarga_a_pagina(self):
        from django.contrib.staticfiles import finders
        with open(finders.find('agendamentos/css/08-celular-ajustes.css'), encoding='utf-8') as arquivo:
            css = arquivo.read()
        # minmax(0, 1fr): o texto longo de um botão quebra em vez de alargar a tela do celular
        self.assertIn('.acoes-abas { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }', css)
        self.assertIn('.trocar-tipo select { min-width: 0;', css)


class RegistreSeNoLoginTest(ChamadosBase):
    def test_link_simples_logo_abaixo_do_entrar(self):
        """08/12/2026: "Não tem conta? Registre-se" virou link simples, dentro do cartão, logo abaixo do Entrar"""
        html = self.client.get(reverse('login')).content.decode()
        convite = f'<p class="convite-registrar">Não tem conta? <a href="{reverse('registrar')}">Registre-se</a></p>'
        self.assertIn(convite, html)
        self.assertLess(html.index('>Entrar</button>'), html.index(convite))
        self.assertNotIn('link-registrar', html)


class TelasDeAcessoNoLayoutDoLoginTest(ChamadosBase):
    def test_criar_conta_e_senha_com_a_metade_azul_e_links_no_cartao(self):
        """08/12/2026: criar conta e recuperar senha no mesmo layout da página de entrar"""
        for nome, titulo, link in (('registrar', 'Criar conta', 'login'), ('senha_recuperar', 'Recuperar senha', 'login'),
                                   ('senha_enviada', 'Verifique seu e-mail', 'login')):
            html = self.client.get(reverse(nome)).content.decode()
            self.assertIn('class="acesso acesso-dividido"', html)
            self.assertIn('class="acesso-lateral"', html)
            self.assertIn(f'<h2 class="titulo-cartao-login">{titulo}</h2>', html)
            convite = html.split('class="acesso-convite"', 1)[1].split('</p>', 1)[0]
            self.assertIn(f'href="{reverse(link)}"', convite)
            # O link fica dentro do cartão; embaixo dele, só a Privacidade (no criar conta) ou nada
            embaixo = html.split('<div class="acesso-links">', 1)[1].split('</div>', 1)[0]
            self.assertNotIn('acesso-convite', embaixo)


class MarcaDoTopoTest(ChamadosBase):
    def test_menu_so_com_o_logo(self):
        """O topo mostra só o logo (o nome "Agendamentos" ao lado saiu em 07/12/2026)"""
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        marca = html.split('class="marca"', 1)[1].split('</a>', 1)[0]
        self.assertIn('alt="FESFX"', marca)
        self.assertNotIn('Agendamentos', marca)

    def test_pagina_publica_so_com_o_logo(self):
        from ..models import Configuracao
        Configuracao.objects.update(agenda_publica=True)
        html = self.client.get(reverse('agenda_publica')).content.decode()
        self.assertIn('class="marca"', html)
        self.assertNotIn('<span>Agendamentos</span>', html)


class InicioDaEquipeTest(ChamadosBase):
    """Início da Tecnologia Educacional e do administrador: "Precisa de atenção" (só os números), no carrossel com as
    aulas acontecendo agora, e o botão Registrar atendimento"""

    def inicio(self, usuario, hora=None):
        from datetime import datetime
        from unittest import mock
        self.entrar(usuario)
        if hora is None:
            return self.client.get(reverse('home')).content.decode()
        momento = timezone.make_aware(datetime.combine(self.hoje, hora))
        with mock.patch('django.utils.timezone.now', return_value=momento):
            return self.client.get(reverse('home')).content.decode()

    def test_equipe_ve_so_os_numeros(self):
        self.chamado(impede_aula=True, descricao='Sem imagem nenhuma')
        self.chamado(sala=self.sala6, tipo='notebook', situacao=Chamado.EM_ATENDIMENTO, responsavel=self.admin)
        html = self.inicio(self.tecnico)
        self.assertIn('Precisa de atenção', html)
        self.assertIn('Chamados em aberto · 1 sem ninguém', html)
        self.assertIn('Impede a aula', html)
        for nome in ('registrar_atendimento', 'painel_controle', 'reservas_para_aprovacao'):
            self.assertIn(f'href="{reverse(nome)}"', html)
        # Só os números: sem a lista de chamados, o Assumir e o "Abrir o Painel"
        self.assertNotIn('Sem imagem nenhuma', html)
        self.assertNotIn('name="acao" value="assumir"', html)
        self.assertNotIn('Abrir o Painel', html)
        # Painel e Relatório de chamados não são atalhos do Início (o Painel já está no menu)
        self.assertNotIn(f'href="{reverse("relatorio_chamados")}"', html)
        self.assertNotIn('os problemas relatados pelo QR das salas ficam no', html)

    def test_carrossel_com_as_aulas_de_agora(self):
        from datetime import time
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, aula='Robótica')
        self.chamado()  # com um chamado em aberto, o "Precisa de atenção" entra no carrossel
        html = self.inicio(self.admin, time(7, 20))
        self.assertIn('data-carrossel ', html)
        # Três cartões: "Precisa de atenção", a aula de agora e os números das reservas
        for n in (1, 2, 3):
            self.assertIn(f'aria-label="{n} de 3"', html)
        self.assertEqual(html.count('data-carrossel-ir='), 3)
        self.assertNotIn('data-carrossel-proximo', html)  # sem as setas laterais (08/12/2026)
        self.assertIn('js/carrossel.js', html)
        self.assertLess(html.index('titulo-atencao'), html.index('class="cartao aula-agora'))
        self.assertLess(html.index('class="cartao aula-agora'), html.index('titulo-resumo-reservas'))
        self.assertIn('Robótica', html)
        # Os números saem da faixa de baixo (estão no carrossel)
        self.assertNotIn('aria-label="Resumo"', html)

    def test_sem_aula_agora_so_o_cartao_sem_controles(self):
        from datetime import time
        self.chamado()
        html = self.inicio(self.tecnico, time(12, 0))
        self.assertIn('data-carrossel ', html)
        self.assertNotIn('data-carrossel-ir=', html)
        self.assertNotIn(' de 1"', html)
        self.assertNotIn('class="cartao aula-agora', html)

    def test_sem_pendencias_nao_mostra_o_cartao(self):
        """14/12/2026: sem chamado em aberto nem reserva para aprovação, o cartão "Precisa de atenção" não aparece"""
        html = self.inicio(self.admin)
        self.assertNotIn('Tudo em dia', html)
        self.assertNotIn('titulo-atencao', html)
        self.assertNotIn('painel-resumo', html)
        self.assertIn('Registrar atendimento', html)  # o atalho continua
        # Com um chamado em aberto, o cartão volta
        self.chamado()
        self.assertIn('titulo-atencao', self.inicio(self.admin))

    def test_professor_e_coordenacao_sem_carrossel(self):
        from datetime import time
        self.chamado()
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, aula='Robótica')
        for usuario in (self.professor, self.coordenador):
            html = self.inicio(usuario, time(7, 20))
            self.assertNotIn('titulo-atencao', html)
            self.assertNotIn('data-carrossel', html)
            self.assertNotIn(f'href="{reverse("registrar_atendimento")}"', html)
            self.assertIn('class="cartao aula-agora', html)  # o aviso continua como antes
