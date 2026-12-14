"""Testes de ponta a ponta: um navegador de verdade clica nas telas (reservar, alterar, excluir, desfazer...).

Usam o Playwright (pip install -r requirements-dev.txt) com o Edge ou o Chrome já instalados no
computador. Sem o Playwright ou sem navegador, ficam de fora, como os testes de JavaScript sem o Node.
Ninguém digita senha: a sessão é criada direto no banco de teste e entregue ao navegador.
"""
import os
import re
from datetime import time, timedelta
from unittest import SkipTest

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.db import connections
from django.test import Client
from django.utils import timezone

from ..dias import proximo_dia_aberto
from ..models import Agendamento, Ambiente, Configuracao, DiaSemAula, Horario, Segmento, Turma

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:  # sem o Playwright os testes são pulados
    sync_playwright = None

CELULAR = {'width': 375, 'height': 812}
COMPUTADOR = {'width': 1280, 'height': 800}


class PontaAPontaTests(StaticLiveServerTestCase):
    # Os ambientes, horários e segmentos vêm das migrações: voltam depois de cada teste
    serialized_rollback = True

    @classmethod
    def setUpClass(cls):
        if sync_playwright is None:
            raise SkipTest('Playwright não instalado (pip install -r requirements-dev.txt)')
        # O Playwright roda um laço assíncrono nesta thread; o Django precisa saber que o banco é usado mesmo assim
        os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', 'true')
        # Com o laço do Playwright ligado, o Django passa a usar outro objeto de conexão nesta thread
        # (o banco em memória é o mesmo). Ele precisa da cópia dos dados das migrações para restaurá-los.
        semente = getattr(connections['default'], '_test_serialized_contents', None)
        cls._playwright = sync_playwright().start()
        if semente is not None:
            connections['default']._test_serialized_contents = semente
        cls.navegador = None
        for canal in ('msedge', 'chrome', None):
            try:
                cls.navegador = cls._playwright.chromium.launch(channel=canal, headless=True)
                break
            except Exception:  # noqa: BLE001 - tenta o próximo navegador
                continue
        if cls.navegador is None:
            cls._playwright.stop()
            raise SkipTest('Nenhum navegador (Edge, Chrome ou Chromium) para os testes de ponta a ponta')
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.navegador.close()
        cls._playwright.stop()

    def setUp(self):
        from django.core.cache import cache
        cache.clear()  # "Desfazer" e bloqueio de login de um teste não passam para o seguinte
        self.lab = Ambiente.objects.get(codigo='LAB_INFO')
        self.sala = Ambiente.objects.get(codigo='SALA_INVER')
        self.manha_1 = Horario.objects.get(inicio=time(7, 0))
        self.manha_2 = Horario.objects.get(inicio=time(7, 50))
        self.hoje = timezone.localdate()
        self.dia = proximo_dia_aberto(self.hoje + timedelta(days=5))
        self.turma = Turma.objects.create(nome='2B', segmento=Segmento.objects.get(codigo='EF_II'), ano=self.dia.year)
        self.professor = User.objects.create_user('ana@example.com', 'ana@example.com', first_name='Ana')
        self.professor.groups.add(Group.objects.get(name=settings.GRUPO_PROFESSORES))
        self.contexto = None

    def tearDown(self):
        if self.contexto:
            self.contexto.close()

    def abrir(self, usuario=None, tela=COMPUTADOR):
        """Uma aba nova; com usuário, já entra com a sessão dele (sem digitar senha)"""
        self.contexto = self.navegador.new_context(viewport=tela, locale='pt-BR', has_touch=tela is CELULAR)
        # 15 s: na primeira rodada depois de mudar o código, o Python recompila e o servidor de teste fica lento
        self.contexto.set_default_timeout(15000)
        expect.set_options(timeout=15000)
        if usuario:
            cliente = Client()
            cliente.force_login(usuario)
            self.contexto.add_cookies([{'name': settings.SESSION_COOKIE_NAME, 'value': cliente.cookies[settings.SESSION_COOKIE_NAME].value,
                                        'url': self.live_server_url}])
        pagina = self.contexto.new_page()
        # O navegador usa o mesmo relógio fixo dos testes (quarta-feira, 06:30)
        pagina.clock.install(time=timezone.localtime().replace(tzinfo=None))
        # Sem o passeio de boas-vindas por cima da página
        pagina.add_init_script("try { localStorage.setItem('tour-visto', '1'); } catch (e) {}")
        # As mensagens de sucesso somem sozinhas em 6 s; com o computador carregado o teste podia chegar
        # depois disso. Aqui elas ficam paradas (folha construída: a CSP do site não deixa escrever <style>)
        pagina.add_init_script("""document.addEventListener('DOMContentLoaded', function () {
            var parar = new CSSStyleSheet();
            parar.replaceSync('.mensagem-tempo { animation-play-state: paused !important; }');
            document.adoptedStyleSheets = document.adoptedStyleSheets.concat([parar]);
        });""")
        self.erros = []
        pagina.on('pageerror', lambda erro: self.erros.append(str(erro)))
        return pagina

    def ir(self, pagina, caminho):
        pagina.goto(self.live_server_url + caminho)

    def esperar_notificacao(self, pagina, segundos=15):
        """Espera a notificação de mentira, conferindo pelo relógio de verdade.

        Com o relógio da página parado (pagina.clock), o wait_for_function pode não conferir de novo
        se a resposta do servidor chegar depois da primeira conferência.
        """
        import time as relogio
        fim = relogio.monotonic() + segundos
        while relogio.monotonic() < fim:
            if pagina.evaluate('window.__notificacoes.length'):
                return
            relogio.sleep(0.1)
        self.fail('A notificação não chegou')

    def escolher_turma(self, janela, nome):
        """A turma é um campo de busca: digita e escolhe a primeira com Enter"""
        busca = janela.get_by_role('combobox', name='Turma')
        busca.fill(nome)
        expect(janela.get_by_role('option', name=nome, exact=True).first).to_be_visible()
        busca.press('Enter')
        expect(busca).to_have_value(nome)

    def reservar_pela_agenda(self, pagina, aula='Robótica'):
        self.ir(pagina, f'/disponibilidade/?data={self.dia.isoformat()}')
        pagina.click(f'a[data-reservar][data-ambiente="{self.lab.pk}"][data-horario="{self.manha_2.pk}"]')
        janela = pagina.locator('#modal-novo.aberto')
        expect(janela).to_be_visible()
        self.escolher_turma(janela, '2B')
        janela.locator('input[name=aula]').fill(aula)
        janela.get_by_role('button', name='Confirmar reserva').click()
        expect(pagina.locator('.mensagem', has_text='Reserva criada')).to_be_visible()

    # ----- Reservar, alterar, excluir e desfazer -----

    def test_professor_reserva_clicando_num_horario_livre_da_agenda(self):
        pagina = self.abrir(self.professor)
        self.reservar_pela_agenda(pagina)
        reserva = Agendamento.objects.get()
        self.assertEqual((reserva.usuario, reserva.data, reserva.ambiente, reserva.horario, reserva.turma, reserva.aula),
                         (self.professor, self.dia, self.lab, self.manha_2, self.turma, 'Robótica'))
        # A grade mostra a reserva como da própria pessoa
        celula = pagina.locator('a.celula-minha')
        expect(celula).to_contain_text('2B')
        expect(celula).to_contain_text('Você')
        self.assertEqual(self.erros, [])

    def test_altera_a_reserva_na_janela_da_pagina_reservas(self):
        reserva = Agendamento.objects.create(usuario=self.professor, professor='Ana', data=self.dia, ambiente=self.lab,
                                             horario=self.manha_1, turma=self.turma, aula='Antes')
        pagina = self.abrir(self.professor)
        self.ir(pagina, '/')
        pagina.locator(f'[data-reserva="{reserva.pk}"] a[data-editar-na-pagina]').click()
        janela = pagina.locator('#modal-editar.aberto')
        expect(janela.locator('input[name=aula]')).to_have_value('Antes')
        janela.locator('input[name=aula]').fill('Depois')
        janela.get_by_role('button', name='Salvar alterações').click()
        expect(pagina.locator(f'[data-reserva="{reserva.pk}"]')).to_contain_text('Depois')
        reserva.refresh_from_db()
        self.assertEqual(reserva.aula, 'Depois')
        self.assertEqual(self.erros, [])

    def test_exclui_e_desfaz(self):
        reserva = Agendamento.objects.create(usuario=self.professor, professor='Ana', data=self.dia, ambiente=self.lab,
                                             horario=self.manha_1, turma=self.turma, aula='Vai e volta')
        pagina = self.abrir(self.professor)
        self.ir(pagina, '/')
        pagina.locator(f'[data-reserva="{reserva.pk}"] [data-excluir]').click()
        desfazer = pagina.get_by_role('button', name='Desfazer')
        expect(desfazer).to_be_visible()
        self.assertFalse(Agendamento.objects.filter(pk=reserva.pk).exists())
        with pagina.expect_navigation():  # o "Desfazer" envia um formulário e a página recarrega
            desfazer.click()
        try:
            expect(pagina.locator('.mensagem', has_text='Reserva restaurada')).to_be_visible()
        except AssertionError:
            # Diagnóstico: o que estava na tela e no banco quando falhou
            raise AssertionError(f'url={pagina.url} mensagens={pagina.locator(".mensagem").all_inner_texts()} '
                                 f'reserva voltou={Agendamento.objects.filter(pk=reserva.pk).exists()}')
        self.assertTrue(Agendamento.objects.filter(pk=reserva.pk).exists())  # volta com o mesmo número
        self.assertEqual(self.erros, [])

    def test_horario_ocupado_por_outra_pessoa_nao_e_clicavel(self):
        outro = User.objects.create_user('bruno@example.com', 'bruno@example.com', first_name='Bruno')
        Agendamento.objects.create(usuario=outro, professor='Bruno', data=self.dia, ambiente=self.lab,
                                   horario=self.manha_2, turma=self.turma, aula='Segredo')
        pagina = self.abrir(self.professor)
        self.ir(pagina, f'/disponibilidade/?data={self.dia.isoformat()}')
        expect(pagina.locator('.celula-reservada').first).to_have_text('Reservado')
        self.assertEqual(pagina.locator(f'a[data-reservar][data-ambiente="{self.lab.pk}"][data-horario="{self.manha_2.pk}"]').count(), 0)
        self.assertNotIn('Segredo', pagina.content())

    # ----- Telas -----

    def test_modo_escuro_pelo_nome_do_interruptor_e_fica_guardado(self):
        pagina = self.abrir(self.professor)
        self.ir(pagina, '/')
        self.assertEqual(pagina.locator('html').get_attribute('data-tema'), 'claro')
        pagina.locator('[data-abrir-acessibilidade]').click()  # botão do canto inferior direito
        pagina.locator('#rotulo-tema-flutuante').click()  # clicar no nome, não na chavinha
        expect(pagina.locator('html')).to_have_attribute('data-tema', 'escuro')
        expect(pagina.locator('#interruptor-tema-flutuante')).to_have_attribute('aria-checked', 'true')
        pagina.reload()
        expect(pagina.locator('html')).to_have_attribute('data-tema', 'escuro')

    def test_card_hoje_mostra_e_esconde_os_outros_turnos(self):
        pagina = self.abrir(self.professor)
        self.ir(pagina, '/')
        tarde = pagina.locator('.card-hoje .turno-VESPERTINO').first
        expect(tarde).to_be_hidden()
        botao = pagina.locator('[data-alternar-turnos]')
        botao.click()
        expect(tarde).to_be_visible()
        expect(botao).to_have_text('Só o turno atual')
        botao.click()
        expect(tarde).to_be_hidden()

    def test_no_celular_o_mais_da_barra_de_baixo_abre_a_nova_reserva(self):
        pagina = self.abrir(self.professor, tela=CELULAR)
        self.ir(pagina, '/')
        expect(pagina.locator('.botao-nova-topo')).to_be_hidden()
        pagina.locator('.barra-inferior-nova').click()
        expect(pagina.locator('#modal-novo.aberto')).to_be_visible()
        self.assertEqual(self.erros, [])

    def test_visitante_ve_os_horarios_e_e_levado_ao_login_para_reservar(self):
        Configuracao.objects.update_or_create(pk=1, defaults={'agenda_publica': True})
        Agendamento.objects.create(usuario=self.professor, professor='Ana', data=self.dia, ambiente=self.lab,
                                   horario=self.manha_1, turma=self.turma, aula='Segredo')
        pagina = self.abrir()
        self.ir(pagina, f'/agenda-publica/?data={self.dia.isoformat()}')
        conteudo = pagina.content()
        self.assertIn('Ocupado', conteudo)
        self.assertNotIn('Segredo', conteudo)
        pagina.locator('.celula-livre a').first.click()
        pagina.wait_for_url('**/login/**')
        expect(pagina.locator('input[name=username]')).to_be_visible()

    def test_trocar_a_data_para_outro_ano_troca_a_lista_de_turmas(self):
        proximo = Turma.objects.create(nome='9Z', segmento=Segmento.objects.get(codigo='EF_II'), ano=self.dia.year + 1)
        admin = User.objects.create_superuser('adm@example.com', 'adm@example.com', None, first_name='Adm')  # sem limite de data
        pagina = self.abrir(admin)
        self.ir(pagina, '/')
        pagina.locator('.botao-nova-topo').click()
        janela = pagina.locator('#modal-novo.aberto')
        turmas = janela.locator('select[name=turma] option')
        nomes = lambda: [t.strip() for t in turmas.all_text_contents()]  # noqa: E731
        self.assertIn('2B', nomes())
        self.assertNotIn(f'9Z ({proximo.ano})', nomes())
        self.escolher_turma(janela, '2B')
        janela.locator('input[name=data]').fill(f'{proximo.ano}-03-10')
        janela.locator('input[name=data]').dispatch_event('change')
        expect(turmas.filter(has_text='9Z')).to_have_count(1)
        self.assertNotIn('2B', nomes())
        # A turma escolhida era do outro ano: a escolha é desfeita
        expect(janela.locator('select[name=turma]')).to_have_value('')
        self.assertEqual(self.erros, [])

    def test_secao_turmas_some_com_o_papel_administrador(self):
        admin = User.objects.create_superuser('adm2@example.com', 'adm2@example.com', None, first_name='Adm')
        pagina = self.abrir(admin)
        self.ir(pagina, f'/usuarios/{self.professor.pk}/')
        secao = pagina.locator('[data-secao-turmas]')
        expect(secao).to_be_visible()
        pagina.locator('input[name=papel][value=administrador]').check()
        expect(secao).to_be_hidden()
        pagina.locator('input[name=papel][value=coordenacao]').check()
        expect(secao).to_be_visible()
        self.assertEqual(self.erros, [])

    # ----- Calendário -----

    def test_mes_da_agenda_abre_o_dia_e_volta(self):
        pagina = self.abrir(self.professor)
        self.ir(pagina, '/calendario/')
        pagina.wait_for_url('**/disponibilidade/?periodo=mes**')
        expect(pagina.locator('.seletor-periodo .ativo')).to_have_text('Mês')
        pagina.locator(f'td[aria-label^="Abrir o dia {self.dia.day} de "]').first.click()
        pagina.wait_for_url(f'**/disponibilidade/?data={self.dia.isoformat()}')
        expect(pagina.locator('.seletor-periodo .ativo')).to_have_text('Dia')
        # Da grade do dia, a Semana abre no mesmo mês
        pagina.locator('.seletor-periodo').get_by_role('link', name='Semana').click()
        pagina.wait_for_url(re.compile(r'periodo=semana'))
        expect(pagina.locator('#mes-atual')).not_to_be_empty()
        self.assertEqual(self.erros, [])


    # ----- Administrador -----

    def test_administrador_cadastra_turma_e_ela_aparece_destacada(self):
        admin = User.objects.create_superuser('adm3@example.com', 'adm3@example.com', None, first_name='Adm')
        pagina = self.abrir(admin)
        self.ir(pagina, '/turmas/nova/')
        formulario = pagina.locator('main form')
        formulario.locator('input[name=nome]').fill('QA-E2E')
        formulario.locator('select[name=segmento]').select_option(str(self.turma.segmento_id))
        formulario.get_by_role('button', name='Salvar turma').click()
        linha = pagina.locator('tr.linha-destaque')
        expect(linha).to_contain_text('QA-E2E')
        expect(linha).to_be_in_viewport()
        self.assertTrue(Turma.objects.filter(nome='QA-E2E').exists())
        self.assertEqual(self.erros, [])

    def test_administrador_bloqueia_um_ambiente_e_a_agenda_mostra_indisponivel(self):
        admin = User.objects.create_superuser('adm4@example.com', 'adm4@example.com', None, first_name='Adm')
        reserva = Agendamento.objects.create(usuario=self.professor, professor='Ana', data=self.dia, ambiente=self.lab,
                                             horario=self.manha_1, turma=self.turma, aula='Vai ser cancelada')
        pagina = self.abrir(admin)
        self.ir(pagina, '/dias-sem-aula/')
        formulario = pagina.locator('main form').first
        formulario.locator('input[name=inicio]').fill(self.dia.isoformat())
        formulario.locator('input[name=descricao]').fill('Manutenção')
        formulario.locator('select[name=ambiente]').select_option(str(self.lab.pk))
        formulario.locator('button[type=submit]').click()
        expect(pagina.locator('.mensagem', has_text='Bloqueio salvo')).to_be_visible()
        self.assertTrue(DiaSemAula.objects.filter(data=self.dia, ambiente=self.lab).exists())
        self.assertFalse(Agendamento.objects.filter(pk=reserva.pk).exists())  # cancelada, com aviso ao professor
        self.ir(pagina, f'/disponibilidade/?data={self.dia.isoformat()}&ambiente={self.lab.pk}')
        expect(pagina.locator('.mensagem-fechado')).to_contain_text('indisponível')
        self.assertEqual(self.erros, [])

    # ----- Observação da reserva -----

    def test_ambiente_em_botoes_no_celular_acompanha_a_agenda_e_troca_no_clique(self):
        """14/12/2026: no celular o ambiente vira botões com ícone; o que a Agenda escolhe vem marcado e o clique troca"""
        pagina = self.abrir(self.professor, CELULAR)
        self.ir(pagina, f'/disponibilidade/?data={self.dia.isoformat()}&ambiente={self.lab.pk}')
        pagina.click(f'a[data-reservar][data-ambiente="{self.lab.pk}"][data-horario="{self.manha_2.pk}"]')
        janela = pagina.locator('#modal-novo.aberto')
        expect(janela.locator('select[name=ambiente]')).to_be_hidden()
        expect(janela.locator('.chip-ambiente[aria-pressed="true"]')).to_have_text(self.lab.nome)
        janela.locator('.chip-ambiente', has_text=self.sala.nome).click()
        expect(janela.locator('.chip-ambiente[aria-pressed="true"]')).to_have_text(self.sala.nome)
        self.assertEqual(janela.locator('select[name=ambiente]').input_value(), str(self.sala.pk))
        expect(janela.locator('[data-resumo-reserva]')).to_contain_text(self.sala.nome)

    def test_ambiente_no_computador_e_a_lista_com_o_icone_do_escolhido(self):
        """14/12/2026: no computador fica a lista, com o ícone pequeno do ambiente escolhido dentro do campo"""
        pagina = self.abrir(self.professor)
        self.ir(pagina, f'/disponibilidade/?data={self.dia.isoformat()}')
        pagina.click(f'a[data-reservar][data-ambiente="{self.lab.pk}"][data-horario="{self.manha_2.pk}"]')
        janela = pagina.locator('#modal-novo.aberto')
        expect(janela.locator('.chips-ambiente')).to_be_hidden()
        lista = janela.locator('select[name=ambiente]')
        expect(lista).to_be_visible()
        icone = janela.locator('.select-icone svg rect')  # o computador do laboratório
        expect(icone).to_have_count(1)
        lista.select_option(str(self.sala.pk))
        expect(icone).to_have_count(0)  # trocou para a lâmpada da sala
        expect(janela.locator('.chip-ambiente[aria-pressed="true"]')).to_have_text(self.sala.nome)

    def test_reserva_com_observacao_e_arrastar_na_agenda_mantem(self):
        pagina = self.abrir(self.professor)
        self.ir(pagina, f'/disponibilidade/?data={self.dia.isoformat()}')
        pagina.click(f'a[data-reservar][data-ambiente="{self.lab.pk}"][data-horario="{self.manha_2.pk}"]')
        janela = pagina.locator('#modal-novo.aberto')
        self.escolher_turma(janela, '2B')
        janela.locator('input[name=aula]').fill('Robótica')
        janela.get_by_text('+ Adicionar observação').click()  # a observação vem recolhida (14/12/2026)
        janela.locator('textarea[name=observacao]').fill('Preciso do projetor')
        janela.get_by_role('button', name='Confirmar reserva').click()
        expect(pagina.locator('.mensagem', has_text='Reserva criada')).to_be_visible()
        reserva = Agendamento.objects.get()
        self.assertEqual(reserva.observacao, 'Preciso do projetor')
        expect(pagina.locator('a.celula-minha .celula-observacao')).to_have_text('Observação: Preciso do projetor')
        # Arrastar para outro horário: a observação não pode se perder
        manha_3 = Horario.objects.get(inicio=time(8, 40))
        # Soltar abre a janela "Mover a reserva?" do sistema (não a confirmação do navegador)
        pagina.locator('a.celula-minha').drag_to(
            pagina.locator(f'a[data-reservar][data-ambiente="{self.lab.pk}"][data-horario="{manha_3.pk}"]'))
        janela = pagina.locator('#modal-mover.aberto')
        expect(janela).to_contain_text('Mover a turma')
        with pagina.expect_navigation():
            janela.locator('[data-mover-confirmar]').click()
        reserva.refresh_from_db()
        self.assertEqual((reserva.horario, reserva.observacao), (manha_3, 'Preciso do projetor'))
        self.assertEqual(self.erros, [])


    # ----- Janela de nova reserva -----

    def _janela_nova(self, pagina, tela=COMPUTADOR):
        self.ir(pagina, '/')
        if tela is CELULAR:
            pagina.locator('.barra-inferior-nova').click()
        else:
            pagina.locator('.botao-nova-topo').click()
        janela = pagina.locator('#modal-novo.aberto')
        expect(janela).to_be_visible()
        return janela

    def _botao_confirmar_a_vista(self, pagina, janela, tela):
        caixa = janela.get_by_role('button', name='Confirmar reserva').bounding_box()
        self.assertIsNotNone(caixa)
        self.assertLessEqual(caixa['y'] + caixa['height'], tela['height'])
        self.assertGreaterEqual(caixa['y'], 0)

    def test_agenda_classica_copia_e_cola_como_celulas(self):
        """10/12/2026: Ctrl+C num horário ocupado, Ctrl+V num livre cria a reserva com a Turma e a Aula"""
        Agendamento.objects.create(usuario=self.professor, professor='Ana', data=self.dia, ambiente=self.lab,
                                   horario=self.manha_2, turma=self.turma, aula='Robótica')
        pagina = self.abrir(self.professor)
        self.ir(pagina, f'/disponibilidade/?visao=classica&ambiente={self.lab.pk}&data={self.dia.isoformat()}')
        origem = pagina.locator(f'[data-copiar][data-turma-id="{self.turma.pk}"]')
        origem.locator('.classica-hora').click()
        pagina.keyboard.press('Control+c')
        expect(origem).to_have_class(re.compile('classica-copiada'))
        pagina.locator(f'[data-celula-planilha][data-horario="{self.manha_1.pk}"] [data-campo=turma]').click()
        pagina.keyboard.press('Control+v')
        # Gravada, a célula deixa de ser "livre" (perde o data-celula-planilha): acha pelo horário
        livre = pagina.locator('.classica-bloco', has=pagina.locator('.classica-hora', has_text='07:00'))
        expect(livre).to_contain_text('Ocupado · você')
        expect(livre).to_contain_text('Robótica')
        colada = Agendamento.objects.get(horario=self.manha_1)
        self.assertEqual((colada.turma, colada.aula, colada.usuario), (self.turma, 'Robótica', self.professor))
        self.assertEqual(self.erros, [])

    def test_agenda_classica_muda_a_reserva_na_celula(self):
        """10/12/2026: clicar na Aula de uma reserva própria vira campo; Esc desfaz, Enter grava"""
        reserva = Agendamento.objects.create(usuario=self.professor, professor='Ana', data=self.dia, ambiente=self.lab,
                                             horario=self.manha_2, turma=self.turma, aula='Robótica')
        pagina = self.abrir(self.professor)
        self.ir(pagina, f'/disponibilidade/?visao=classica&ambiente={self.lab.pk}&data={self.dia.isoformat()}')
        bloco = pagina.locator('[data-edicao-rapida]')
        aula = bloco.locator('[data-campo=aula]')
        aula.click()
        campo = aula.locator('input')
        expect(campo).to_have_value('Robótica')
        pagina.keyboard.type('Xadrez')
        pagina.keyboard.press('Escape')
        expect(aula).to_have_text('Robótica')
        aula.click()
        pagina.keyboard.type('Xadrez')
        pagina.keyboard.press('Enter')
        expect(aula).to_have_text('Xadrez')
        reserva.refresh_from_db()
        self.assertEqual((reserva.aula, reserva.turma, reserva.usuario), ('Xadrez', self.turma, self.professor))
        self.assertEqual(self.erros, [])

    def test_agenda_classica_turma_primeiro_filtra_os_professores(self):
        """10/12/2026: o administrador digita a Turma antes; o Prof. sugere só os professores ligados a ela"""
        from ..models import PerfilUsuario
        admin = User.objects.create_superuser('admin@example.com', 'admin@example.com', 'x', first_name='Otávio')
        bruno = User.objects.create_user('bruno@example.com', 'bruno@example.com', first_name='Bruno')
        bruno.groups.add(Group.objects.get(name=settings.GRUPO_PROFESSORES))
        PerfilUsuario.objects.get_or_create(usuario=self.professor)[0].turmas.set([self.turma])
        pagina = self.abrir(admin)
        self.ir(pagina, f'/disponibilidade/?visao=classica&ambiente={self.lab.pk}&data={self.dia.isoformat()}')
        bloco = pagina.locator(f'[data-celula-planilha][data-horario="{self.manha_1.pk}"]')
        bloco.locator('[data-campo=turma]').click()
        pagina.keyboard.type('2B')
        bloco.locator('[data-campo=prof] input').click()
        sugestoes = pagina.locator('#classica-sugestoes li')
        expect(sugestoes).to_have_text(['Ana'])
        self.assertEqual(self.erros, [])

    def test_agenda_classica_ctrl_z_desfaz(self):
        """10/12/2026: Ctrl+Z desfaz a mudança na célula e depois a reserva criada"""
        reserva = Agendamento.objects.create(usuario=self.professor, professor='Ana', data=self.dia, ambiente=self.lab,
                                             horario=self.manha_2, turma=self.turma, aula='Robótica')
        pagina = self.abrir(self.professor)
        self.ir(pagina, f'/disponibilidade/?visao=classica&ambiente={self.lab.pk}&data={self.dia.isoformat()}')
        # Cria uma reserva às 07:00
        pagina.locator(f'[data-celula-planilha][data-horario="{self.manha_1.pk}"] [data-campo=turma]').click()
        pagina.keyboard.type('2B')
        pagina.keyboard.press('Enter')
        pagina.keyboard.type('Xadrez')
        pagina.keyboard.press('Enter')
        bloco_7 = pagina.locator('.classica-bloco', has=pagina.locator('.classica-hora', has_text='07:00'))
        expect(bloco_7).to_contain_text('Xadrez')
        # Muda a das 07:50
        aula = pagina.locator(f'[data-edicao-rapida="/agendamento/{reserva.pk}/edicao-rapida/"] [data-campo=aula]')
        aula.click()
        pagina.keyboard.type('Leitura')
        pagina.keyboard.press('Enter')
        expect(aula).to_have_text('Leitura')
        pagina.locator('h1').click()  # sai das células
        pagina.keyboard.press('Control+z')
        bloco_750 = pagina.locator('.classica-bloco', has=pagina.locator('.classica-hora span:first-child', has_text='07:50'))
        expect(bloco_750).to_contain_text('Robótica')
        reserva.refresh_from_db()
        self.assertEqual(reserva.aula, 'Robótica')
        pagina.keyboard.press('Control+z')
        expect(bloco_7).to_contain_text('Livre')
        self.assertFalse(Agendamento.objects.filter(horario=self.manha_1).exists())
        self.assertEqual(self.erros, [])

    def test_botao_de_confirmar_a_vista_no_computador_e_no_celular(self):
        for tela in (COMPUTADOR, CELULAR):
            with self.subTest(tela=tela):
                pagina = self.abrir(self.professor, tela=tela)
                janela = self._janela_nova(pagina, tela)
                self._botao_confirmar_a_vista(pagina, janela, tela)
                # Rolando até o fim da janela, continua à vista
                janela.locator('input[name=aula]').scroll_into_view_if_needed()
                self._botao_confirmar_a_vista(pagina, janela, tela)
                if tela is CELULAR:
                    # Horários com altura boa para o dedo
                    altura = janela.locator('.chip-horario').first.bounding_box()['height']
                    self.assertGreaterEqual(altura, 43)
                self.assertEqual(self.erros, [])
                self.contexto.close()
                self.contexto = None

    def test_resumo_atalho_de_data_e_filtro_de_turma(self):
        Turma.objects.create(nome='Ótica A', segmento=Segmento.objects.get(codigo='EF_II'), ano=self.hoje.year)
        Turma.objects.create(nome='Ótica B', segmento=Segmento.objects.get(codigo='EF_II'), ano=self.hoje.year)
        pagina = self.abrir(self.professor)
        janela = self._janela_nova(pagina)
        # "Amanhã": quinta-feira, dia escrito ao lado da data
        janela.locator('[data-atalho-data="amanha"]').click()
        amanha = self.hoje + timedelta(days=1)
        expect(janela.locator('input[name=data]')).to_have_value(amanha.isoformat())
        expect(janela.locator('[data-dia-semana]')).to_contain_text('quinta-feira')
        expect(janela.locator('[data-atalho-data="amanha"]')).to_have_attribute('aria-pressed', 'true')
        # Busca sem acento nem maiúscula: "otica" deixa só as duas; setas e Enter escolhem
        busca = janela.get_by_role('combobox', name='Turma')
        busca.fill('otica')
        expect(janela.get_by_role('listbox').get_by_role('option')).to_have_count(2)
        busca.press('ArrowDown')
        busca.press('Enter')
        expect(busca).to_have_value('Ótica B')
        expect(janela.get_by_role('listbox')).to_be_hidden()
        busca.fill('otica a')
        busca.press('Enter')
        expect(busca).to_have_value('Ótica A')
        expect(janela.locator('select[name=turma] option:checked')).to_have_text('Ótica A')
        # Resumo no rodapé acompanha o que foi escolhido
        janela.locator('.chip-horario').first.click()
        resumo = janela.locator('[data-resumo-reserva]')
        expect(resumo).to_contain_text(f'Quinta, {amanha:%d/%m}')
        expect(resumo).to_contain_text('Turma Ótica A')
        expect(resumo.locator('.resumo-falta')).to_have_text('Falta: aula')
        janela.locator('input[name=aula]').fill('Física')
        expect(resumo.locator('.resumo-falta')).to_have_count(0)
        self.assertEqual(self.erros, [])

    def test_tocar_num_horario_ocupado_diz_o_motivo(self):
        colega = User.objects.create_user('bia@example.com', 'bia@example.com', first_name='Bia')
        Agendamento.objects.create(usuario=colega, professor='Bia', data=self.dia, ambiente=self.lab,
                                   horario=self.manha_1, turma=self.turma, aula='Química')
        pagina = self.abrir(self.professor)
        self.ir(pagina, f'/disponibilidade/?data={self.dia.isoformat()}')
        pagina.click(f'a[data-reservar][data-ambiente="{self.lab.pk}"][data-horario="{self.manha_2.pk}"]')
        janela = pagina.locator('#modal-novo.aberto')
        ocupado = janela.locator('.chip-horario.chip-ocupado', has_text='07:00')
        expect(ocupado).to_have_attribute('aria-disabled', 'true')
        # aria-disabled: o Playwright não clica sozinho, mas a pessoa consegue tocar
        ocupado.click(force=True)
        # Para o professor, a reserva da colega é só "reservado"; e o toque não escolhe o horário
        expect(janela.locator('[data-motivo-horario]')).to_have_text('07:00: reservado.')
        expect(janela.locator('.chip-horario[aria-pressed="true"]')).to_have_text('07:50')
        self.assertEqual(self.erros, [])

    def test_administrador_escolhe_o_professor_e_abre_a_repeticao(self):
        admin = User.objects.create_superuser('adm3@example.com', 'adm3@example.com', None, first_name='Adm')
        pagina = self.abrir(admin)
        janela = self._janela_nova(pagina)
        repeticao = janela.locator('details.mais-opcoes')
        expect(janela.locator('select[name=recorrencia]')).to_be_hidden()
        repeticao.locator('summary').click()
        expect(janela.locator('select[name=recorrencia]')).to_be_visible()
        janela.locator('select[name=para]').select_option(str(self.professor.pk))
        expect(janela.locator('[data-resumo-reserva]')).to_contain_text('para Ana')
        self.assertEqual(self.erros, [])

    # ----- Configurações -----

    def test_abas_das_configuracoes_em_tela_estreita_mostram_a_vizinha(self):
        admin = User.objects.create_superuser('adm4@example.com', 'adm4@example.com', None, first_name='Adm')
        # Com 760 px, as 7 abas (nomes curtos: "Alterações", "Backup") cabem inteiras, sem rolar
        pagina = self.abrir(admin, tela={'width': 760, 'height': 800})
        self.ir(pagina, '/configuracoes/backup/')
        barra = pagina.locator('.seletor-abas')
        caixa_barra = barra.bounding_box()
        seguranca = barra.get_by_role('link', name='Segurança').bounding_box()
        self.assertLessEqual(seguranca['x'] + seguranca['width'], caixa_barra['x'] + caixa_barra['width'] + 1)
        expect(barra).not_to_have_class(re.compile('tem-mais'))
        # No celular, a barra rola de lado: a aba atual fica à vista, a vizinha aparece em parte e a borda esmaece
        pagina.set_viewport_size(CELULAR)
        self.ir(pagina, '/configuracoes/backup/')
        caixa_barra = barra.bounding_box()
        seguranca = barra.get_by_role('link', name='Segurança').bounding_box()
        self.assertLess(seguranca['x'], caixa_barra['x'] + caixa_barra['width'] - 20)
        expect(barra).to_have_class(re.compile('tem-mais'))
        self.assertEqual(self.erros, [])

    def test_limpar_aparece_e_some_com_a_busca_automatica(self):
        Agendamento.objects.create(usuario=self.professor, professor='Ana', data=self.dia, ambiente=self.lab,
                                   horario=self.manha_1, turma=self.turma, aula='Astronomia')
        pagina = self.abrir(self.professor)
        self.ir(pagina, '/reservas/')
        # Espera o sininho carregar: o servidor de teste (banco em memória) não atende dois pedidos juntos,
        # e a busca automática abaixo também consulta o servidor
        expect(pagina.locator('[data-sino-itens] li').first).not_to_have_text('Carregando…')
        limpar = pagina.locator('.busca-linha').get_by_role('link', name='Limpar')
        expect(limpar).to_have_count(0)
        pagina.locator('#busca').fill('Astronomia')
        expect(pagina.locator('#titulo-lista')).to_have_text(re.compile('Resultados'))
        expect(limpar).to_be_visible()
        pagina.locator('#busca').fill('')
        expect(pagina.locator('#titulo-lista')).not_to_have_text(re.compile('Resultados'))
        expect(limpar).to_have_count(0)
        self.assertEqual(self.erros, [])

    # ----- Chamados das salas de aula -----

    def test_no_celular_sem_login_abre_um_chamado_pelo_qr_da_sala(self):
        from ..models import Chamado, SalaDeAula
        sala = SalaDeAula.objects.create(nome='Sala 7')
        pagina = self.abrir(tela=CELULAR)
        self.ir(pagina, f'/s/{sala.codigo}/')
        expect(pagina.get_by_role('heading', name='Sala 7')).to_be_visible()
        # O campo isca contra robôs fica fora da tela
        self.assertFalse(pagina.locator('input[name=site]').is_visible() and pagina.locator('input[name=site]').bounding_box()['x'] >= 0)
        pagina.get_by_label('Professor').fill('Paula Teste')
        pagina.get_by_text('Projetor', exact=True).click()
        pagina.get_by_label('O que aconteceu').fill('A imagem não aparece.')
        pagina.get_by_text('Sim, a aula parou').click()
        pagina.get_by_role('button', name='Enviar chamado').click()
        chamado = Chamado.objects.get()
        expect(pagina.get_by_text(f'Chamado nº {chamado.pk} aberto para a Sala 7')).to_be_visible()
        self.assertEqual((chamado.tipo, chamado.impede_aula, chamado.aberto_por), ('projetor', True, None))
        self.assertEqual(self.erros, [])

    def test_painel_de_controle_mostra_chamado_novo_sem_recarregar(self):
        from ..models import Chamado, SalaDeAula
        sala = SalaDeAula.objects.create(nome='Sala 3')
        tecnico = User.objects.create_user('tec@example.com', 'tec@example.com', first_name='Tiago')
        tecnico.groups.add(Group.objects.get(name=settings.GRUPO_TECNOLOGIA))
        pagina = self.abrir(tecnico)
        self.ir(pagina, '/painel-de-controle/')
        expect(pagina.locator('#menu-principal a.menu-destaque')).to_contain_text('Painel')
        expect(pagina.get_by_text('Nenhum chamado em aberto')).to_be_visible()
        expect(pagina.locator('#menu-principal [data-contador-chamados]')).to_be_hidden()
        # Notificação do computador de mentira, para conferir o que seria mostrado
        pagina.evaluate("""() => {
            window.__notificacoes = [];
            window.Notification = function (titulo, opcoes) { window.__notificacoes.push([titulo, opcoes.body]); };
            window.Notification.permission = 'granted';
            window.Notification.requestPermission = () => Promise.resolve('granted');
        }""")
        botao = pagina.get_by_role('button', name=re.compile('Ativar som e notificação'))
        botao.click()
        expect(pagina.get_by_role('button', name=re.compile('Avisos ligados'))).to_have_attribute('aria-pressed', 'true')
        chamado = Chamado.objects.create(sala=sala, tipo='som', descricao='Caixa de som muda.', professor='Paula Teste')
        pagina.clock.run_for(21000)
        linha = pagina.locator(f'tr[data-chamado="{chamado.pk}"]')
        expect(linha).to_be_visible()
        expect(linha).to_have_class(re.compile('linha-nova'))
        expect(pagina.get_by_text('Chegou 1 chamado novo.')).to_be_visible()
        expect(pagina.locator('#menu-principal [data-contador-chamados]')).to_have_text('1')
        self.assertEqual(pagina.evaluate('window.__notificacoes'), [['Chamado novo', f'nº {chamado.pk} · Sala 3 · Som']])
        # A escolha fica guardada neste navegador
        pagina.reload()
        expect(pagina.get_by_role('button', name=re.compile('Avisos ligados|Som ligado'))).to_have_attribute('aria-pressed', 'true')
        self.assertEqual(pagina.url, self.live_server_url + '/painel-de-controle/')
        self.assertEqual(self.erros, [])

    def test_chamado_novo_toca_e_notifica_em_outra_pagina(self):
        from ..models import Chamado, SalaDeAula
        sala = SalaDeAula.objects.create(nome='Sala 4')
        # Só da equipe (sem o sino de avisos, que também consultaria o servidor ao mesmo tempo: o servidor
        # de teste, com o banco em memória, não atende dois pedidos juntos)
        tecnica = User.objects.create_user('tec2@example.com', 'tec2@example.com', first_name='Clara')
        tecnica.groups.add(Group.objects.get(name=settings.GRUPO_TECNOLOGIA))
        pagina = self.abrir(tecnica)
        # Som e notificação já ligados neste navegador, com uma notificação de mentira para conferir
        pagina.add_init_script("""
            localStorage.setItem('alertas-chamados', '1');
            window.__notificacoes = [];
            window.Notification = function (titulo, opcoes) { window.__notificacoes.push([titulo, opcoes.body]); };
            window.Notification.permission = 'granted';
        """)
        self.ir(pagina, '/perfil/')
        expect(pagina.locator('#menu-principal [data-contador-chamados]')).to_be_hidden()
        pagina.wait_for_function("localStorage.getItem('chamados-maior-visto') !== null")
        chamado = Chamado.objects.create(sala=sala, tipo='internet', descricao='Sem internet.', professor='Paula Teste')
        pagina.clock.run_for(21000)
        expect(pagina.locator('#menu-principal [data-contador-chamados]')).to_have_text('1')
        self.esperar_notificacao(pagina)
        self.assertEqual(pagina.evaluate('window.__notificacoes'), [['Chamado novo', f'nº {chamado.pk} · Sala 4 · Internet']])
        # Trocar de página não avisa de novo o mesmo chamado
        self.ir(pagina, '/')
        pagina.clock.run_for(21000)
        expect(pagina.locator('#menu-principal [data-contador-chamados]')).to_have_text('1')
        self.assertEqual(pagina.evaluate('window.__notificacoes'), [])
        # Quando o prazo de assumir vence, chega o aviso de atraso (uma vez)
        Chamado.objects.filter(pk=chamado.pk).update(prazo_assumir=timezone.now() - timedelta(minutes=1))
        pagina.clock.run_for(21000)
        self.esperar_notificacao(pagina)
        self.assertEqual(pagina.evaluate('window.__notificacoes'), [['Chamado atrasado', f'nº {chamado.pk} · Sala 4 · Internet']])
        pagina.clock.run_for(21000)
        self.assertEqual(len(pagina.evaluate('window.__notificacoes')), 1)
        self.assertEqual(self.erros, [])

    def test_contador_do_sino_nao_pisca_ao_trocar_de_pagina(self):
        # Uma aula de ontem sem check-in: 1 aviso no sininho
        ontem = self.hoje - timedelta(days=1)
        Agendamento.objects.create(usuario=self.professor, professor='Ana', data=ontem, ambiente=self.lab,
                                   horario=self.manha_1, turma=self.turma, aula='Ciências')
        pagina = self.abrir(self.professor)
        self.ir(pagina, '/historico/')
        contador = pagina.locator('[data-sino-contador]')
        expect(contador).to_have_text('1')
        # Na página seguinte, mesmo com a busca dos avisos ainda sem resposta, o número já está lá
        pagina.route('**/api/pendencias/**', lambda rota: None)
        self.ir(pagina, '/relatorios/')
        expect(contador).to_be_visible()
        expect(contador).to_have_text('1')

    # ----- Celular -----

    def test_celular_historico_em_cartao_e_filtros_recolhidos(self):
        Agendamento.objects.create(usuario=self.professor, professor='Ana', data=self.hoje - timedelta(days=1), ambiente=self.lab,
                                   horario=self.manha_1, turma=self.turma, aula='Ciências')
        pagina = self.abrir(self.professor, tela=CELULAR)
        self.ir(pagina, '/historico/')
        linha = pagina.locator('table.tabela-historico tbody tr').first
        expect(linha).to_have_css('display', 'grid')
        # Os botões de uso cabem na tela
        caixa = pagina.locator('.hc-uso .botao').last.bounding_box()
        self.assertLessEqual(caixa['x'] + caixa['width'], CELULAR['width'])
        # Sem rolagem para o lado
        self.assertLessEqual(pagina.evaluate('document.documentElement.scrollWidth'), CELULAR['width'])
        # Relatórios: os filtros começam recolhidos no celular
        self.ir(pagina, '/relatorios/')
        filtros = pagina.locator('details.filtros-celular')
        expect(filtros).not_to_have_attribute('open', '')
        pagina.get_by_text('Filtrar período, ambiente e turma').click()
        expect(filtros.get_by_label('Ambiente')).to_be_visible()
        self.assertEqual(self.erros, [])

    def test_celular_atalho_do_painel_no_topo(self):
        tecnico = User.objects.create_user('tec3@example.com', 'tec3@example.com', first_name='Tiago')
        tecnico.groups.add(Group.objects.get(name=settings.GRUPO_TECNOLOGIA))
        pagina = self.abrir(tecnico, tela=CELULAR)
        self.ir(pagina, '/perfil/')
        atalho = pagina.locator('.usuario a.painel-atalho')
        expect(atalho).to_be_visible()
        atalho.click()
        expect(pagina).to_have_url(re.compile('/painel-de-controle/'))
