"""Regras decididas com a coordenação, Ambientes, aviso de turma/professor em dois lugares, preferências
de e-mail, calendário por assinatura, painel da TV, exportar CSV e a lista de reservas mais leve"""
from datetime import timedelta
from io import StringIO
from pathlib import Path

from django.core import mail
from django.core.management import call_command
from django.urls import reverse

from ..models import Agendamento, Ambiente, PerfilUsuario
from .base import BaseTestCase


class DecisoesTests(BaseTestCase):
    def test_coordenacao_reserva_sem_estar_em_professores(self):
        self.client.force_login(self.coordenador)
        self.client.post(reverse('home'), self.dados_formulario())
        self.assertTrue(Agendamento.objects.filter(usuario=self.coordenador).exists())

    def test_serie_do_administrador_para_no_fim_do_ano(self):
        from datetime import date
        self.client.force_login(self.admin)
        inicio = date(self.hoje.year, 12, 1)
        while inicio.weekday() != 1:  # uma terça
            inicio += timedelta(days=1)
        resposta = self.client.post(reverse('home'), self.dados_formulario(
            data=inicio.isoformat(), recorrencia='SEMANAL', quantidade=8))
        self.assertContains(resposta, 'passaria do fim do ano letivo')
        self.assertFalse(Agendamento.objects.exists())


class AmbientesTests(BaseTestCase):
    def test_criar_editar_desativar_e_reativar(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('lista_ambientes'), {'nome': 'Laboratório 2', 'capacidade': 30})
        novo = Ambiente.objects.get(nome='Laboratório 2')
        self.assertEqual(novo.codigo, 'LABORATORIO_2')
        self.client.post(reverse('editar_ambiente', args=[novo.pk]), {'nome': 'Laboratório de Robótica', 'capacidade': 25})
        novo.refresh_from_db()
        self.assertEqual((novo.nome, novo.codigo), ('Laboratório de Robótica', 'LABORATORIO_2'))
        self.client.post(reverse('alternar_ambiente', args=[novo.pk]))
        novo.refresh_from_db()
        self.assertFalse(novo.ativo)
        self.client.post(reverse('alternar_ambiente', args=[novo.pk]))
        novo.refresh_from_db()
        self.assertTrue(novo.ativo)

    def test_nome_repetido_e_recusado(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('lista_ambientes'), {'nome': 'laboratório de informática'})
        self.assertEqual(Ambiente.objects.filter(nome__iexact='laboratório de informática').count(), 1)

    def test_so_o_administrador(self):
        self.client.force_login(self.coordenador)
        self.assertEqual(self.client.get(reverse('lista_ambientes')).status_code, 403)


class SimultaneoTests(BaseTestCase):
    def test_mesma_turma_em_outro_ambiente_pede_confirmacao(self):
        self.criar_agendamento(ambiente=self.sala, horario=self.manha_2, turma=self.turma_ef2, usuario=self.outro_professor)
        self.client.force_login(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario())
        self.assertContains(resposta, 'Reservar mesmo assim')
        self.assertContains(resposta, f'a turma {self.turma_ef2}')
        self.assertEqual(Agendamento.objects.count(), 1)
        self.client.post(reverse('home'), self.dados_formulario(confirmar_simultaneo='on'))
        self.assertEqual(Agendamento.objects.count(), 2)

    def test_mesmo_professor_em_outro_ambiente_pede_confirmacao(self):
        self.criar_agendamento(ambiente=self.sala, horario=self.manha_2, turma='9Z')
        self.client.force_login(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario())
        self.assertContains(resposta, 'Reservar mesmo assim')

    def test_outro_horario_nao_avisa(self):
        self.criar_agendamento(ambiente=self.sala, horario=self.manha_1, turma=self.turma_ef2)
        self.client.force_login(self.professor)
        self.client.post(reverse('home'), self.dados_formulario())
        self.assertEqual(Agendamento.objects.count(), 2)


class PreferenciasTests(BaseTestCase):
    def test_salvar_preferencias_no_perfil(self):
        self.client.force_login(self.professor)
        self.client.post(reverse('perfil'), {'acao': 'avisos', 'receber_lembrete': 'on'})
        perfil = PerfilUsuario.de(self.professor)
        self.assertTrue(perfil.receber_lembrete)
        self.assertFalse(perfil.receber_avisos)

    def test_sem_avisos_nao_recebe_exclusao_feita_por_outro(self):
        PerfilUsuario.objects.update_or_create(usuario=self.professor, defaults={'receber_avisos': False})
        reserva = self.criar_agendamento()
        self.client.force_login(self.coordenador)
        self.client.post(reverse('deletar_agendamento', args=[reserva.pk]))
        self.assertEqual(len(mail.outbox), 0)

    def test_sem_lembrete_nao_recebe_na_vespera(self):
        from ..dias import proximo_dia_aberto
        PerfilUsuario.objects.update_or_create(usuario=self.professor, defaults={'receber_lembrete': False})
        self.criar_agendamento(data=proximo_dia_aberto(self.hoje + timedelta(days=1)))
        call_command('tarefas_diarias', '--sem-backup', stdout=StringIO())
        self.assertEqual(len(mail.outbox), 0)


class CalendarioAssinaturaTests(BaseTestCase):
    def test_criar_link_e_assinar(self):
        self.criar_agendamento(aula='Robótica')
        self.client.force_login(self.professor)
        self.client.post(reverse('perfil'), {'acao': 'calendario_novo'})
        token = PerfilUsuario.de(self.professor).token_calendario
        self.assertGreater(len(token), 30)
        self.assertContains(self.client.get(reverse('perfil')), token)
        self.client.logout()
        resposta = self.client.get(reverse('calendario_assinatura', args=[token]))
        self.assertEqual(resposta['Content-Type'], 'text/calendar; charset=utf-8')
        ics = resposta.content.decode()
        self.assertIn('X-WR-CALNAME:Reservas FESFX', ics)
        self.assertIn('Robótica', ics)

    def test_link_novo_invalida_o_antigo_e_desligar(self):
        self.client.force_login(self.professor)
        self.client.post(reverse('perfil'), {'acao': 'calendario_novo'})
        antigo = PerfilUsuario.de(self.professor).token_calendario
        self.client.post(reverse('perfil'), {'acao': 'calendario_novo'})
        self.assertEqual(self.client.get(reverse('calendario_assinatura', args=[antigo])).status_code, 404)
        self.client.post(reverse('perfil'), {'acao': 'calendario_desligar'})
        self.assertEqual(PerfilUsuario.de(self.professor).token_calendario, '')

    def test_endereco_inventado_nao_existe(self):
        self.assertEqual(self.client.get(reverse('calendario_assinatura', args=['nada'])).status_code, 404)


class PainelTests(BaseTestCase):
    def test_coordenacao_ve_turma_e_professor(self):
        self.criar_agendamento(data=self.hoje, horario=self.tarde_1, turma='7Q')
        self.client.force_login(self.coordenador)
        resposta = self.client.get(reverse('painel'))
        self.assertContains(resposta, 'class="painel-grade"')
        self.assertContains(resposta, '7Q')
        self.assertContains(resposta, 'js/painel.js')

    def test_professor_ve_so_ocupado(self):
        # Nome que não aparece por acaso nos códigos aleatórios da página (token, nonce)
        self.criar_agendamento(data=self.hoje, horario=self.tarde_1, turma='Turma Sigilosa', usuario=self.outro_professor)
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('painel'))
        self.assertNotContains(resposta, 'Turma Sigilosa')
        self.assertContains(resposta, '<strong>Ocupado</strong>')

    def test_precisa_entrar(self):
        self.assertEqual(self.client.get(reverse('painel')).status_code, 302)


class CsvTests(BaseTestCase):
    def test_exporta_com_ponto_e_virgula_e_acentos(self):
        self.criar_agendamento(aula='Educação física')
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('exportar_csv'))
        self.assertIn('attachment', resposta['Content-Disposition'])
        texto = resposta.content.decode('utf-8')
        self.assertTrue(texto.startswith('﻿Data;Dia;Início'))
        self.assertIn('Educação física', texto)


class ListaLeveTests(BaseTestCase):
    def test_carrega_por_completo_so_a_pagina(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        for n in range(30):
            self.criar_agendamento(data=self.hoje + timedelta(days=1 + n // 3 * 7 % 50),
                                   horario=[self.manha_1, self.manha_2, self.manha_3][n % 3],
                                   ambiente=[self.lab, self.sala, self.anfiteatro][(n // 3) % 3]) if not Agendamento.objects.filter(
                data=self.hoje + timedelta(days=1 + n // 3 * 7 % 50), horario=[self.manha_1, self.manha_2, self.manha_3][n % 3],
                ambiente=[self.lab, self.sala, self.anfiteatro][(n // 3) % 3]).exists() else None
        self.client.force_login(self.professor)
        with CaptureQueriesContext(connection) as consultas:
            resposta = self.client.get(reverse('reservas'))
        self.assertEqual(len(resposta.context['agendamentos']), 12)
        completas = [c['sql'] for c in consultas.captured_queries
                     if 'FROM "agendamentos_agendamento"' in c['sql'] and '"agendamentos_agendamento"."aula"' in c['sql']
                     and 'IN (' in c['sql']]
        self.assertEqual(len(completas), 1)  # só as 12 da página vêm inteiras


class PainelVoltarTests(BaseTestCase):
    def test_painel_tem_botao_de_voltar_para_a_agenda(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('painel'))
        self.assertContains(resposta, f'href="{reverse("disponibilidade")}" data-sair-painel')


class BarraLoteTests(BaseTestCase):
    def test_passar_para_fica_junto_da_lista_e_do_botao(self):
        self.client.force_login(self.admin)
        resposta = self.client.get(reverse('reservas'))
        self.assertContains(resposta, '<span class="barra-lote-grupo">')
        self.assertContains(resposta, '<label for="lote-para">Passar para</label>')


class CelularTests(BaseTestCase):
    def test_calendario_esconde_as_palavras_das_setas_no_celular(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'periodo': 'mes'})
        self.assertContains(resposta, '‹<span class="texto-largo"> Anterior</span>')

    def test_css_e_js_das_tabelas_em_cartoes(self):
        from pathlib import Path
        from django.conf import settings
        pasta = Path(settings.BASE_DIR) / 'agendamentos' / 'static' / 'agendamentos'
        css = (pasta / 'css' / 'app.css').read_text(encoding='utf-8')
        js = (pasta / 'js' / 'base.js').read_text(encoding='utf-8')
        self.assertIn('.tabela-empilhada td[data-rotulo]::before', css)
        self.assertIn("tabela.classList.add('tabela-empilhada')", js)

    def test_reservas_tem_nova_reserva_e_menu_de_tres_pontos_na_mesma_linha(self):
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, '<div class="acoes acoes-reservas">')
        self.assertContains(resposta, 'aria-label="Mais ações" title="Mais ações"><svg')
        self.assertNotContains(resposta, '⋯ Mais')


class SaudacaoTests(BaseTestCase):
    def test_periodos_do_dia(self):
        from datetime import datetime
        from django.utils import timezone
        from ..usuarios import saudacao
        def as_(h, m=0):
            return timezone.make_aware(datetime(2026, 10, 21, h, m))
        self.assertEqual(saudacao(as_(4, 59)), 'Boa noite')
        self.assertEqual(saudacao(as_(5)), 'Bom dia')
        self.assertEqual(saudacao(as_(11, 59)), 'Bom dia')
        self.assertEqual(saudacao(as_(12)), 'Boa tarde')
        self.assertEqual(saudacao(as_(17, 59)), 'Boa tarde')
        self.assertEqual(saudacao(as_(18)), 'Boa noite')

    def test_primeiro_nome_ou_parte_do_email(self):
        from ..usuarios import primeiro_nome
        self.professor.first_name, self.professor.last_name = 'Ana Maria', 'Souza'
        self.assertEqual(primeiro_nome(self.professor), 'Ana')
        self.professor.first_name = self.professor.last_name = ''
        self.professor.email = 'joao.silva@escola.com'
        self.assertEqual(primeiro_nome(self.professor), 'joao.silva')

    def test_titulo_da_tela_inicial(self):
        self.professor.first_name = 'Beatriz'
        self.professor.save()
        self.client.force_login(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, '<h1>Olá, Beatriz! Bom dia.</h1>')  # o relógio dos testes marca 06:30


class MensagensNoRodapeTests(BaseTestCase):
    """As mensagens das ações aparecem fixas no rodapé da tela (a página não volta ao topo)"""

    def test_mensagem_da_acao_vem_flutuante(self):
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.post(reverse('deletar_agendamento', args=[reserva.pk]), follow=True)
        self.assertContains(resposta, 'class="mensagens mensagens-flutuantes"')
        self.assertContains(resposta, 'data-mensagens-flutuantes')

    def test_avisos_fixos_da_pagina_continuam_no_lugar(self):
        # Ex.: o aviso de contas aguardando, em Usuários, não é mensagem de ação
        self.entrar(self.admin)
        resposta = self.client.get(reverse('lista_usuarios'))
        self.assertNotContains(resposta, 'mensagens-flutuantes')


class AcessibilidadeTests(BaseTestCase):
    """Alto contraste e tamanho da letra: no botão de acessibilidade, aplicados antes de desenhar"""

    def test_controles_no_menu_e_no_perfil(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, 'data-alternar-contraste', count=1)
        self.assertContains(resposta, 'data-letra-opcao="maior"', count=1)
        perfil = self.client.get(reverse('perfil'))
        self.assertContains(perfil, 'data-alternar-contraste', count=1)  # só o botão de acessibilidade
        self.assertNotContains(perfil, 'id="rotulo-contraste-perfil"')

    def test_preferencia_aplicada_antes_de_desenhar_inclusive_sem_login(self):
        # O script do <head> lê a escolha guardada, também nas páginas sem menu (login, painel, pública)
        for resposta in (self.client.get(reverse('login')), self.client.get(reverse('agenda_publica'))):
            self.assertContains(resposta, "localStorage.getItem('contraste')")
            self.assertContains(resposta, 'prefers-contrast: more')


class MelhoriasDeInterfaceTests(BaseTestCase):
    """Barra de baixo no celular, atalhos, filtros automáticos, tabelas ordenáveis, legenda, arrastar e contador"""

    def test_barra_de_baixo_e_atalhos_em_toda_pagina(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('historico'))
        self.assertContains(resposta, 'class="barra-inferior"')
        self.assertContains(resposta, 'data-nova-reserva')
        self.assertContains(resposta, 'id="modal-atalhos"')
        self.entrar(self.sem_permissao)
        self.assertNotContains(self.client.get(reverse('historico')), 'data-nova-reserva')

    def test_filtros_automaticos_e_tabelas_ordenaveis(self):
        self.criar_agendamento()  # a busca só aparece para quem tem alguma reserva
        self.entrar(self.admin)
        self.assertContains(self.client.get(reverse('reservas')), 'data-filtro-automatico')
        usuarios = self.client.get(reverse('lista_usuarios'))
        self.assertContains(usuarios, 'data-filtro-automatico')
        self.assertContains(usuarios, 'data-ordenavel')
        self.assertContains(usuarios, 'tabela-longa')

    def test_agenda_tem_legenda_setas_e_reserva_arrastavel(self):
        self.criar_agendamento(data=self.daqui_5, horario=self.manha_2)
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'data': self.daqui_5.isoformat()})
        self.assertContains(resposta, 'Legenda da Agenda')
        self.assertContains(resposta, 'data-deslizar="anterior"')
        self.assertContains(resposta, 'draggable="true"')
        self.assertContains(resposta, '?parcial=1')

    def test_mover_reserva_pela_edicao_parcial(self):
        reserva = self.criar_agendamento(data=self.daqui_5, horario=self.manha_2)
        self.entrar(self.professor)
        resposta = self.client.post(f"{reverse('editar_agendamento', args=[reserva.pk])}?parcial=1", {
            'data': self.daqui_5.isoformat(), 'ambiente': self.sala.pk, 'horario': self.manha_3.pk,
            'turma': reserva.turma_id, 'aula': reserva.aula, 'unidades': 1})
        self.assertEqual(resposta.json(), {'ok': True})
        reserva.refresh_from_db()
        self.assertEqual((reserva.ambiente, reserva.horario), (self.sala, self.manha_3))

    def test_calendario_tem_visao_de_semana(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'), {'periodo': 'semana'})
        self.assertContains(resposta, 'class="calendario calendario-semana"')
        self.assertContains(resposta, 'Legenda do Calendário')

    def test_contador_de_pendencias_no_titulo(self):
        from datetime import timedelta
        self.criar_agendamento(data=self.hoje - timedelta(days=1))  # aula passada sem "Usei/Não usei"
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('home')), '<title>(1) Início · FESFX</title>', html=False)
        self.entrar(self.outro_professor)
        self.assertContains(self.client.get(reverse('home')), '<title>Início · FESFX</title>', html=False)

    def test_tela_vazia_oferece_o_proximo_passo(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('lista_usuarios'), {'busca': 'ninguém com esse nome'})
        self.assertContains(resposta, 'Limpar filtros')


class MaisMelhoriasDeInterfaceTests(BaseTestCase):
    """Sininho, reserva nova em destaque, horários como botões, ajuda, impressão, modo compacto, tour e erros"""

    def test_sininho_lista_as_pendencias(self):
        from datetime import timedelta
        self.criar_agendamento(data=self.hoje - timedelta(days=1))  # aula sem "Usei/Não usei"
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('home')), 'data-sino')
        dados = self.client.get(reverse('api_pendencias')).json()
        self.assertEqual(dados['total'], 1)
        self.assertEqual(dados['itens'][0]['tipo'], 'uso')
        self.assertIn('#titulo-confirmar-uso', dados['itens'][0]['url'])

    def test_sininho_vazio_e_so_para_quem_reserva(self):
        self.entrar(self.outro_professor)
        self.assertEqual(self.client.get(reverse('api_pendencias')).json(), {'total': 0, 'itens': []})
        self.entrar(self.sem_permissao)
        self.assertNotContains(self.client.get(reverse('perfil')), 'data-sino')
        self.client.logout()
        self.assertEqual(self.client.get(reverse('api_pendencias')).status_code, 302)

    def test_reserva_criada_aparece_em_destaque_uma_vez(self):
        self.entrar(self.professor)
        resposta = self.client.post(reverse('home'), self.dados_formulario(), follow=True)
        nova = Agendamento.objects.get()
        self.assertContains(resposta, f'agendamento-nova" data-reserva="{nova.pk}"')
        self.assertNotContains(self.client.get(reverse('home')), 'agendamento-nova')

    def test_formulario_tem_horarios_em_botoes_e_ajuda(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, 'data-chips-horarios')
        self.assertContains(resposta, 'class="ajuda-campo"')
        self.assertContains(resposta, 'data-tour')
        self.assertContains(resposta, 'data-alternar-compacto')

    def test_agenda_tem_botao_imprimir(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('disponibilidade'))
        self.assertContains(resposta, 'data-imprimir')
        self.assertContains(resposta, 'titulo-impressao')

    def test_pagina_de_erro_tem_atalhos_para_quem_esta_logado(self):
        self.entrar(self.professor)
        resposta = self.client.get('/endereco-que-nao-existe/')
        self.assertEqual(resposta.status_code, 404)
        self.assertContains(resposta, 'erro-atalhos', status_code=404)
        self.assertContains(resposta, 'Ir para Reservas', status_code=404)
        self.client.logout()
        self.assertNotContains(self.client.get('/endereco-que-nao-existe/'), 'erro-atalhos', status_code=404)


class ContagemDoSininhoTests(BaseTestCase):
    def test_sininho_e_titulo_contam_igual(self):
        from datetime import timedelta
        for dias in (1, 2, 3):  # três aulas passadas sem "Usei/Não usei"
            self.criar_agendamento(data=self.hoje - timedelta(days=dias))
        self.entrar(self.professor)
        self.assertContains(self.client.get(reverse('home')), '<title>(3) Início · FESFX</title>', html=False)
        dados = self.client.get(reverse('api_pendencias')).json()
        self.assertEqual(dados['total'], 3)
        self.assertEqual(len(dados['itens']), 1)  # numa linha só: "3 aulas para confirmar o uso"


class ExcluirNoCardDeEdicaoTests(BaseTestCase):
    def test_pagina_de_edicao_tem_excluir_e_volta_para_a_origem(self):
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.get(reverse('editar_agendamento', args=[reserva.pk]) + '?voltar=/disponibilidade/')
        self.assertContains(resposta, 'botao-excluir-edicao')
        self.assertContains(resposta, reverse('deletar_agendamento', args=[reserva.pk]))
        self.assertContains(resposta, 'name="voltar" value="/disponibilidade/"')  # não volta para a reserva excluída
        self.assertContains(resposta, 'js/excluir.js')

    def test_janela_de_edicao_tem_excluir(self):
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.get(reverse('editar_agendamento', args=[reserva.pk]) + '?parcial=1')
        self.assertContains(resposta, 'botao-excluir-edicao')

    def test_rodape_da_edicao_fica_numa_linha_so(self):
        from django.conf import settings
        css = (Path(settings.BASE_DIR) / 'agendamentos/static/agendamentos/css/app.css').read_text(encoding='utf-8')
        self.assertIn('.modal-caixa > form > .modal-rodape:has(.botao-excluir-edicao) { flex-wrap: nowrap; }', css)
        self.assertIn('.modal-rodape:has(.botao-excluir-edicao) .resumo-reserva { flex: 1 1 0; min-width: 0; }', css)

    def test_excluir_pela_edicao_oferece_desfazer(self):
        reserva = self.criar_agendamento()
        self.entrar(self.professor)
        resposta = self.client.post(reverse('deletar_agendamento', args=[reserva.pk]), {'voltar': '/disponibilidade/'})
        self.assertRedirects(resposta, '/disponibilidade/', fetch_redirect_response=False)
        self.assertFalse(Agendamento.objects.filter(pk=reserva.pk).exists())


class QuinzeMinutosAntesDoFimTests(BaseTestCase):
    """Com a reserva aceita durante a aula, ela fecha quando faltam 15 minutos para terminar"""

    def test_limite_do_horario(self):
        from datetime import time
        from ..dias import horario_passou
        aula = self.tarde_1  # 13:00 às 13:50
        self.assertFalse(horario_passou(aula, time(13, 34), bloquear_ao_iniciar=False))
        self.assertTrue(horario_passou(aula, time(13, 35), bloquear_ao_iniciar=False))
        self.assertTrue(horario_passou(aula, time(13, 0), bloquear_ao_iniciar=True))
        self.assertFalse(horario_passou(aula, time(12, 59), bloquear_ao_iniciar=True))

    def test_formulario_recusa_faltando_menos_de_15_minutos(self):
        from datetime import datetime
        from unittest import mock
        from django.utils import timezone
        from ..models import Configuracao
        Configuracao.objects.update_or_create(pk=1, defaults={'horario_bloqueia_ao_iniciar': False})
        quase_no_fim = timezone.make_aware(datetime.combine(self.hoje, self.manha_1.fim)) - timedelta(minutes=10)
        self.entrar(self.professor)
        with mock.patch('django.utils.timezone.now', return_value=quase_no_fim):
            resposta = self.client.post(reverse('home'), self.dados_formulario(
                data=self.hoje.isoformat(), horario=self.manha_1.pk))
        self.assertFalse(Agendamento.objects.exists())
        self.assertContains(resposta, 'faltam menos de 15 minutos')


class SegmentoPorExtensoTests(BaseTestCase):
    """Nos relatórios, no PDF e na planilha o segmento aparece por extenso"""

    def test_migracao_preenche_os_segmentos_da_escola(self):
        self.ef1.refresh_from_db()
        self.assertEqual(self.ef1.por_extenso, 'Ensino Fundamental 1')
        self.assertEqual(self.ef2.por_extenso, 'Ensino Fundamental 2')
        self.assertEqual(self.em.por_extenso, 'Ensino Médio')

    def test_grafico_e_filtro_dos_relatorios(self):
        self.criar_agendamento(turma=self.turma_ef2)
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('relatorios'), {'todos': '1'})
        self.assertIn('Ensino Fundamental 2', resposta.context['graficos']['segmento']['rotulos']
                      if 'graficos' in resposta.context else resposta.content.decode())
        self.assertContains(resposta, '>Ensino Médio</option>')

    def test_planilha_e_pdf(self):
        self.criar_agendamento(turma=self.turma_ef2)
        self.entrar(self.professor)
        csv = self.client.get(reverse('exportar_csv')).content.decode('utf-8-sig')
        self.assertIn('Ensino Fundamental 2', csv)
        self.assertNotIn(';EF II;', csv)
        self.assertEqual(self.client.get(reverse('exportar_pdf')).status_code, 200)

    def test_sem_nome_por_extenso_usa_o_curto(self):
        from ..models import Segmento
        outros = Segmento.objects.create(codigo='TEC', nome='Técnico', ordem=9)
        self.assertEqual(outros.por_extenso, 'Técnico')

    def test_tela_do_segmento_edita_o_nome_por_extenso(self):
        self.entrar(self.admin)
        self.client.post(reverse('editar_segmento', args=[self.ef1.pk]), {
            'nome': 'EF I', 'nome_completo': 'Anos Iniciais', 'cor': self.ef1.cor, 'ordem': self.ef1.ordem, 'ativo': 'on'})
        self.ef1.refresh_from_db()
        self.assertEqual(self.ef1.por_extenso, 'Anos Iniciais')


class NovidadesTests(BaseTestCase):
    """Página Novidades: o que mudou, em linguagem simples, para cada papel"""

    def test_professor_ve_so_o_que_vale_para_ele(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('novidades'))
        self.assertContains(resposta, 'Novidades')
        self.assertContains(resposta, 'horários do dia aparecem como botões')
        self.assertNotContains(resposta, 'segmentos por extenso')        # da coordenação
        self.assertNotContains(resposta, 'QR code para a porta')         # do administrador

    def test_coordenacao_e_administrador_veem_mais(self):
        self.entrar(self.coordenador)
        resposta = self.client.get(reverse('novidades'))
        self.assertContains(resposta, 'segmentos por extenso')
        self.assertNotContains(resposta, 'QR code para a porta')
        self.entrar(self.admin)
        self.assertContains(self.client.get(reverse('novidades')), 'QR code para a porta')

    def test_rodape_tem_o_link_com_a_novidade_mais_recente_e_a_versao(self):
        import re
        from django.conf import settings
        from ..novidades import mais_recente
        self.entrar(self.professor)
        html = self.client.get(reverse('home')).content.decode()
        rodape = re.search(r'<footer class="rodape">(.*?)</footer>', html, re.S).group(1)
        self.assertIn(f'data-novidade="{mais_recente()}"', rodape)
        self.assertIn(f'versão {settings.VERSAO}', rodape)
        # Saiu do menu do usuário
        menu = re.search(r'id="menu-usuario-lista"(.*?)</div>\s*</div>', html, re.S).group(1)
        self.assertNotIn('data-link-novidades', menu)

    def test_historico_de_versoes_inclui_a_versao_atual_e_a_primeira(self):
        from django.conf import settings
        from ..novidades import VERSOES
        numeros = [numero for numero, _, _ in VERSOES]
        self.assertIn(settings.VERSAO, numeros, 'acrescente a versão nova no topo de VERSOES')
        self.assertEqual(len(numeros), len(set(numeros)))
        self.entrar(self.professor)
        resposta = self.client.get(reverse('novidades'))
        self.assertContains(resposta, 'Todas as versões')
        self.assertContains(resposta, 'Primeira versão.')

    def test_nome_do_sistema_e_fesfx(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertContains(resposta, 'Sistema de Agendamentos · FESFX')
        self.assertNotContains(resposta, 'CSFX')

    def test_precisa_entrar(self):
        self.assertEqual(self.client.get(reverse('novidades')).status_code, 302)


class AchadosDoQaTests(BaseTestCase):
    """Defeitos encontrados no teste de QA da simulação de produção (versão 0.55.0-alfa)"""

    def _css(self):
        from pathlib import Path
        from django.conf import settings
        return (Path(settings.BASE_DIR) / 'agendamentos/static/agendamentos/css/app.css').read_text(encoding='utf-8')

    def test_link_de_nova_reserva_com_ambiente_ou_horario_invalido_nao_derruba_a_pagina(self):
        self.entrar(self.professor)
        for consulta in ('novo=1&ambiente=abc', 'novo=1&horario=abc', 'novo=1&data=abc&ambiente=abc&horario=abc',
                         'novo=1&ambiente=-1', 'novo=1&ambiente=%20'):
            self.assertEqual(self.client.get(reverse('home') + '?' + consulta).status_code, 200, consulta)

    def test_link_de_nova_reserva_valido_continua_preenchendo(self):
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'), {'novo': '1', 'ambiente': self.sala.pk})
        self.assertEqual(resposta.context['form'].initial['ambiente'], self.sala)

    def test_agenda_com_data_no_limite_do_calendario_abre_no_dia_de_hoje(self):
        from django.utils import timezone
        self.entrar(self.professor)
        for data in ('9999-12-31', '0001-01-01', '1899-12-31', '3000-01-01'):
            resposta = self.client.get(reverse('disponibilidade'), {'data': data})
            self.assertEqual(resposta.status_code, 200, data)
            self.assertEqual(resposta.context['data'], timezone.localdate(), data)

    def test_horario_escolhido_continua_legivel_com_o_mouse_em_cima(self):
        css = self._css()
        self.assertIn('.chip-horario:hover:not(:disabled):not([aria-pressed="true"])', css)

    def test_tema_escuro_usa_letra_escura_sobre_o_azul_e_o_vermelho_claros(self):
        css = self._css()
        for seletor in ('.chip-horario[aria-pressed="true"]', '.pular-conteudo', '.sino-contador'):
            self.assertIn(f':root[data-tema="escuro"] {seletor}', css)

    def test_modo_tv_e_imprimir_ficam_juntos(self):
        self.entrar(self.professor)
        html = self.client.get(reverse('disponibilidade')).content.decode()
        # Os dois ficam juntos no menu ⋯ da barra do topo
        self.assertRegex(html, r'<details class="menu-mais atalhos-agenda" data-menu-mais>[\s\S]*?<a class="link-painel"[\s\S]*?data-imprimir')

    def test_mensagens_falam_reserva(self):
        self.entrar(self.professor)
        reserva = self.criar_agendamento()
        resposta = self.client.post(reverse('deletar_agendamento', args=[reserva.pk]), follow=True)
        self.assertContains(resposta, 'Horário cancelado.')
        self.assertNotContains(resposta, 'Agendamento excluído')

    def test_aviso_de_erro_do_campo_some_ao_corrigir(self):
        from pathlib import Path
        from django.conf import settings
        js = (Path(settings.BASE_DIR) / 'agendamentos/static/agendamentos/js/base.js').read_text(encoding='utf-8')
        self.assertIn("document.addEventListener('input', limparErroDoCampo)", js)


class PainelModernoTests(BaseTestCase):
    """Modo TV: o momento no topo e a aula que está acontecendo em destaque"""

    def get(self, hora, usuario=None):
        from datetime import datetime
        from unittest import mock

        from django.utils import timezone
        momento = timezone.make_aware(datetime.combine(self.hoje, hora))
        self.client.force_login(usuario or self.coordenador)
        with mock.patch('django.utils.timezone.now', return_value=momento):
            return self.client.get(reverse('painel'))

    def test_aula_acontecendo_e_o_agora_mesmo_sem_aceitar_reserva(self):
        from datetime import time
        self.criar_agendamento(data=self.hoje, horario=self.manha_1, turma='8C', ambiente=self.lab)
        resposta = self.get(time(7, 20))  # 07:00–07:50 acontecendo
        self.assertEqual(resposta.context['horario_agora'], self.manha_1.pk)
        self.assertTrue(resposta.context['acontecendo'])
        self.assertContains(resposta, '<em class="painel-selo-agora">Agora</em>', html=False)
        self.assertContains(resposta, 'data-inicio="07:00" data-fim="07:50"')
        # Dois dos três ambientes livres agora; uma reserva hoje
        self.assertEqual((resposta.context['livres_agora'], resposta.context['reservas_hoje']), (2, 1))
        self.assertContains(resposta, '8C')

    def test_entre_aulas_mostra_o_proximo_horario(self):
        from datetime import time
        resposta = self.get(time(6, 30))  # antes da primeira aula
        self.assertEqual(resposta.context['horario_agora'], self.manha_1.pk)
        self.assertFalse(resposta.context['acontecendo'])
        self.assertContains(resposta, 'Próximo horário')
        self.assertNotContains(resposta, 'painel-selo-agora">Agora')

    def test_modo_escuro_e_opcional_com_botao_no_painel(self):
        from datetime import time
        resposta = self.get(time(7, 20))
        # O painel segue o tema do sistema; o botão troca (base.js), a mesma escolha do resto do sistema
        self.assertContains(resposta, 'class="painel-botao" data-alternar-tema')

    def test_css_do_painel_tem_tema_claro_e_escuro(self):
        from pathlib import Path
        from django.conf import settings
        css = (Path(settings.BASE_DIR) / 'agendamentos' / 'static' / 'agendamentos' / 'css' / 'app.css').read_text(encoding='utf-8')
        self.assertIn('.pagina-painel {\n   --tv-fundo: #f2f5fa;', css)  # claro é o padrão
        self.assertIn(':root[data-tema="escuro"] .pagina-painel {', css)

    def test_nomes_dos_ambientes_ficam_presos_na_rolagem(self):
        from pathlib import Path
        from django.conf import settings
        pasta = Path(settings.BASE_DIR) / 'agendamentos' / 'static' / 'agendamentos'
        css = (pasta / 'css' / 'app.css').read_text(encoding='utf-8')
        js = (pasta / 'js' / 'painel.js').read_text(encoding='utf-8')
        # Presos logo abaixo do topo, cuja altura o painel.js mede
        self.assertIn('position: sticky; top: calc(var(--tv-topo-altura, 6.5rem) + .4rem);', css)
        self.assertIn("setProperty('--tv-topo-altura'", js)
