"""Revisão de UX (0.89.7): próxima aula no topo, "Próximo livre" sem horário já começado, chamado com
"A aula parou?" (Sim / Não) e ícones, semana do celular em hoje e o botão de acessibilidade que sai da frente"""
from datetime import datetime, timedelta
from unittest import mock

from django.urls import reverse
from django.utils import timezone

from ..models import Chamado, SalaDeAula
from .base import BaseTestCase, css_completo


class ProximaAulaNoTopoTest(BaseTestCase):
    def test_professor_ve_a_propria_proxima_aula(self):
        reserva = self.criar_agendamento(data=self.amanha, aula='Robótica')
        self.criar_agendamento(data=self.daqui_5, usuario=self.outro_professor, professor='Bruno', aula='Física')
        self.entrar(self.professor)
        resposta = self.client.get(reverse('home'))
        self.assertEqual(resposta.context['minha_proxima'], reserva)
        cartao = resposta.content.decode().split('class="cartao sua-proxima so-celular"')[1].split('</a>')[0]
        self.assertIn('Sua próxima aula', cartao)
        self.assertIn('Robótica', cartao)
        self.assertIn(reverse('editar_agendamento', args=[reserva.pk]), resposta.content.decode())

    def test_sem_reserva_ou_sem_poder_reservar_nao_aparece(self):
        self.entrar(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), 'sua-proxima')
        self.entrar(self.sem_permissao)
        self.assertIsNone(self.client.get(reverse('home')).context['minha_proxima'])

    def test_estilo_so_no_celular(self):
        self.assertIn('@media (min-width: 641px) { .so-celular { display: none !important; } }', css_completo())


class ProximoLivreTest(BaseTestCase):
    def as_14h(self):
        return timezone.make_aware(datetime.combine(timezone.localdate(), self.tarde_1.inicio)) + timedelta(hours=1)

    def test_proximo_livre_nao_e_um_horario_que_ja_comecou(self):
        self.entrar(self.professor)
        with mock.patch('django.utils.timezone.now', return_value=self.as_14h()):
            html = self.client.get(reverse('disponibilidade')).content.decode()
            card = self.client.get(reverse('home')).context['card_hoje']['proximo_livre']
        # 14:00: o horário das 13:50 já começou; o próximo livre é o das 14:40
        self.assertIn('Próximo livre: 14:40', html)
        self.assertNotIn('Próximo livre: 13:50', html)
        self.assertEqual(card['horario'].inicio.strftime('%H:%M'), '14:40')
        self.assertFalse(card['em_andamento'])


class ChamadoMaisClaroTest(BaseTestCase):
    def setUp(self):
        self.sala = SalaDeAula.objects.create(nome='Sala 9')
        self.endereco = reverse('abrir_chamado', args=[self.sala.codigo])

    def enviar(self, **campos):
        dados = {'professor': 'Paula Teste', 'tipo': 'amplificador', 'descricao': 'Sem som.'}
        dados.update(campos)
        return self.client.post(self.endereco, dados)

    def test_a_aula_parou_e_uma_escolha_obrigatoria(self):
        resposta = self.enviar()
        self.assertContains(resposta, 'Diga se o problema impede a aula.')
        self.assertFalse(Chamado.objects.exists())
        self.enviar(impede_aula='sim')
        self.assertTrue(Chamado.objects.get().impede_aula)
        self.enviar(impede_aula='nao', tipo='webcam')
        self.assertFalse(Chamado.objects.get(tipo='webcam').impede_aula)

    def test_formulario_tem_icones_e_sim_nao(self):
        html = self.client.get(self.endereco).content.decode()
        self.assertEqual(html.count('class="icone-chamado"'), len(Chamado.TIPOS_ATUAIS))
        self.assertIn('Sim, a aula parou', html)
        self.assertIn('Não, dá para continuar', html)


class CelularTest(BaseTestCase):
    def test_semana_comeca_perto_de_hoje_e_acessibilidade_sai_da_frente(self):
        from pathlib import Path

        from django.conf import settings
        js = Path(settings.BASE_DIR) / 'agendamentos' / 'static' / 'agendamentos' / 'js'
        # Semana no celular: os dias que já passaram viram uma linha só, e hoje fica perto do topo
        self.assertIn('.calendario-semana:not(.semana-lista) td.passou .mini-dia { display: none; }', css_completo())
        self.assertIn("acessibilidade.classList.toggle('recolhido', recolher);", (js / 'base.js').read_text(encoding='utf-8'))
        self.assertIn('.acessibilidade-flutuante.recolhido { transform: translateY(160%);', css_completo())
        # 16/12/2026: no celular, o botão vai para o topo (no canto, cobria botões e o link do rodapé)
        base_js = (js / 'base.js').read_text(encoding='utf-8')
        self.assertIn("acessibilidade.classList.toggle('acessibilidade-no-topo', noTopo);", base_js)
        self.assertIn('html body .acessibilidade-flutuante.acessibilidade-no-topo { position: relative;', css_completo())

    def test_nova_reserva_esconde_os_horarios_que_ja_passaram(self):
        from pathlib import Path

        from django.conf import settings
        js = (Path(settings.BASE_DIR) / 'agendamentos' / 'static' / 'agendamentos' / 'js' / 'agendamento_form.js').read_text(encoding='utf-8')
        self.assertIn("return !encerrado(item) || marcados.indexOf(String(item.id)) !== -1;", js)
        self.assertIn("botao.classList.add(passou ? 'chip-passou' : 'chip-ocupado');", js)


class PainelSemTextoDeAtualizacaoTest(BaseTestCase):
    def test_painel_nao_fala_dos_20_segundos(self):
        self.entrar(self.admin)
        resposta = self.client.get(reverse('painel_controle'))
        self.assertContains(resposta, 'Atualizado às')
        self.assertNotContains(resposta, 'atualiza sozinho a cada 20 segundos')


class TurmasDisposicaoTest(BaseTestCase):
    def test_abas_e_botoes_na_mesma_linha_e_editar_antes_de_desativar(self):
        self.turma('Grupo 1')
        self.entrar(self.admin)
        html = self.client.get(reverse('lista_turmas')).content.decode()
        barra = html.split('class="barra-abas-acoes"')[1].split('<section')[0]
        self.assertIn('aria-label="Turmas e segmentos"', barra)  # as abas
        self.assertIn('+ Nova turma', barra)
        self.assertIn('Cadastrar várias', barra)
        acoes = html.split('class="celula-acoes"')[1].split('</td>')[0]
        self.assertLess(acoes.index('Editar'), acoes.index('Desativar'))
        self.assertIn('class="tabela tabela-turmas"', html)
        segmentos = self.client.get(reverse('lista_segmentos')).content.decode()
        self.assertIn('+ Novo segmento', segmentos.split('class="barra-abas-acoes"')[1].split('<section')[0])
        css = css_completo()
        self.assertIn('.filtros-turmas { grid-template-columns: minmax(12rem, 2fr) repeat(3, minmax(8rem, 1fr)) auto; align-items: end; }', css)
        self.assertIn('grid-template-areas: "nome seg sit" "sala fut tot" "acoes acoes acoes";', css)  # 10/12/2026: a sala da turma na segunda linha


class AdministracaoDisposicaoTest(BaseTestCase):
    def test_abas_das_configuracoes_com_nomes_curtos_e_salvar_preso(self):
        self.entrar(self.admin)
        html = self.client.get(reverse('configuracoes')).content.decode()
        abas = html.split('aria-label="Configurações"')[1].split('</nav>')[0]
        self.assertIn('title="Alterações de reservas">Alterações</a>', abas)
        self.assertIn('title="Backup e administração">Backup</a>', abas)
        self.assertIn('class="acoes barra-salvar-config"', html)
        self.assertIn('.barra-salvar-config {\n   position: sticky; bottom: 0;', css_completo())

    def test_usuarios_com_abas_e_botao_na_linha_e_data_curta(self):
        from datetime import timedelta
        User = type(self.professor)
        User.objects.filter(pk=self.professor.pk).update(last_login=timezone.now() - timedelta(days=1))
        self.entrar(self.admin)
        html = self.client.get(reverse('lista_usuarios')).content.decode()
        self.assertIn('+ Novo usuário', html.split('class="barra-abas-acoes"')[1].split('<section')[0])
        self.assertIn('class="tabela tabela-usuarios" data-ordenavel', html)
        ontem = timezone.localtime(timezone.now() - timedelta(days=1))
        if ontem.year == timezone.localdate().year:
            self.assertIn(f'>{ontem:%d/%m %H:%M}</td>', html)
        self.assertRegex(html, r'data-ordem="\d{12}" title="\d{2}/\d{2}/\d{4} \d{2}:\d{2}"')
        self.assertIn('+ Novo grupo', self.client.get(reverse('lista_grupos')).content.decode()
                      .split('class="barra-abas-acoes"')[1].split('<section')[0])

    def test_salas_o_nome_abre_renomear(self):
        sala = SalaDeAula.objects.create(nome='Sala 3')
        self.entrar(self.admin)
        html = self.client.get(reverse('lista_salas')).content.decode()
        self.assertIn(f'href="{reverse("editar_sala", args=[sala.pk])}" title="Editar Sala 3">Sala 3</a>', html)
        self.assertNotIn('>Renomear</a>', html)


class ChamadoSalaDentroDoCartaoTest(BaseTestCase):
    def test_sala_ao_lado_do_relate_o_problema_dentro_do_cartao(self):
        sala = SalaDeAula.objects.create(nome='Sala 12')
        html = self.client.get(reverse('abrir_chamado', args=[sala.codigo])).content.decode()
        cartao = html.split('<div class="cartao">')[1]
        self.assertIn('<div class="chamado-topo">\n   <h1>Sala 12</h1>', cartao)
        self.assertIn('>Relate o problema</p>', cartao)
        # Em cima, fora do cartão, fica só o logo (sem título repetido) e a tela é a compacta
        marca = html.split('class="acesso-marca"')[1].split('<div class="cartao">')[0]
        self.assertNotIn('<h1>', marca)
        self.assertIn('class="acesso acesso-compacto"', html)


class EquipamentosDoChamadoTest(BaseTestCase):
    def test_formulario_mostra_os_equipamentos_e_os_antigos_continuam_com_o_nome(self):
        sala = SalaDeAula.objects.create(nome='Sala 2')
        html = self.client.get(reverse('abrir_chamado', args=[sala.codigo])).content.decode()
        rotulos = ['Cabo HDMI', 'Notebook', 'Projetor', 'Internet', 'Lousa Digital', 'Amplificador de Áudio',
                   'Interface de áudio', 'Extensor USB', 'Webcam', 'Programas', 'Outro']
        posicoes = [html.index(f'<span>{rotulo}</span>') for rotulo in rotulos]
        self.assertEqual(posicoes, sorted(posicoes))  # nessa ordem: os mais usados primeiro
        self.assertNotIn('Software', html)
        for antigo in ('Ar-condicionado', 'Mobília', '>Som<', 'Computador'):
            self.assertNotIn(antigo, html)
        # Um tipo antigo não é mais aceito no formulário...
        self.client.post(reverse('abrir_chamado', args=[sala.codigo]),
                         {'professor': 'Paula', 'tipo': 'ar', 'descricao': 'Quente.', 'impede_aula': 'nao'})
        self.assertFalse(Chamado.objects.exists())
        # ...mas o chamado antigo mostra o nome, e o filtro do Painel inclui o tipo enquanto houver chamado com ele
        antigo = Chamado.objects.create(sala=sala, tipo='ar', descricao='Quente.', professor='Paula')
        self.assertEqual(antigo.get_tipo_display(), 'Ar-condicionado')
        self.entrar(self.admin)
        painel = self.client.get(reverse('painel_controle')).content.decode()
        self.assertIn('value="ar"', painel)
        self.assertIn('value="lousa"', painel)
        self.assertNotIn('value="mobilia"', painel)


class SalaComSegmentoTest(BaseTestCase):
    def test_criar_editar_mostrar_e_filtrar_pelo_segmento(self):
        self.entrar(self.admin)
        # Várias salas de uma vez, já com o segmento
        self.client.post(reverse('lista_salas'), {'nomes': 'Sala 21\nSala 22', 'segmento': self.ef2.pk})
        self.assertEqual(set(SalaDeAula.objects.filter(segmento=self.ef2).values_list('nome', flat=True)), {'Sala 21', 'Sala 22'})
        # Editar uma sala: nome e segmento
        sala = SalaDeAula.objects.get(nome='Sala 21')
        self.client.post(reverse('editar_sala', args=[sala.pk]), {'nome': 'Sala 21', 'segmento': self.em.pk})
        sala.refresh_from_db()
        self.assertEqual(sala.segmento, self.em)
        # A lista mostra o segmento
        html = self.client.get(reverse('lista_salas')).content.decode()
        self.assertIn(f'etiqueta-cor-{self.em.cor}">{self.em.nome}</span>', html)
        # Painel: o filtro "Segmento" mostra só os segmentos com sala e filtra os chamados
        Chamado.objects.create(sala=sala, tipo='projetor', descricao='Não liga.', professor='Paula')
        Chamado.objects.create(sala=SalaDeAula.objects.get(nome='Sala 22'), tipo='webcam', descricao='Sem imagem.', professor='Paula')
        painel = self.client.get(reverse('painel_controle'))
        self.assertContains(painel, '<label for="segmento">Segmento</label>')
        filtro_segmento = painel.content.decode().split('<select id="segmento"')[1].split('</select>')[0]
        self.assertNotIn(f'<option value="{self.ef1.pk}">', filtro_segmento)
        self.assertIn(f'<option value="{self.em.pk}">', filtro_segmento)
        filtrado = self.client.get(reverse('painel_controle'), {'segmento': self.em.pk}).content.decode()
        self.assertIn('Não liga.', filtrado)
        self.assertNotIn('Sem imagem.', filtrado)

    def test_sem_salas_com_segmento_o_filtro_nao_aparece(self):
        SalaDeAula.objects.create(nome='Sala 1')
        self.entrar(self.admin)
        self.assertNotContains(self.client.get(reverse('painel_controle')), 'name="segmento"')


class DetalheDoChamadoTest(BaseTestCase):
    def test_segmento_ao_lado_da_sala_e_prazos_so_com_a_etiqueta(self):
        from datetime import timedelta
        sala = SalaDeAula.objects.create(nome='Sala 30', segmento=self.ef2)
        agora = timezone.now()
        chamado = Chamado.objects.create(sala=sala, tipo='hdmi', descricao='Sem imagem.', professor='Paula',
                                         prazo_assumir=agora + timedelta(minutes=20), prazo_resolver=agora + timedelta(days=2))
        self.entrar(self.admin)
        html = self.client.get(reverse('detalhe_chamado', args=[chamado.pk])).content.decode()
        self.assertIn(f'<dt>Sala</dt><dd>Sala 30 <span class="etiqueta etiqueta-cor-{self.ef2.cor}" title="Segmento da sala">EF II</span></dd>', html)
        # Assumir: a 20 minutos, a etiqueta amarela ("perto"), sem a data escrita ao lado
        assumir = html.split('<dt>Prazo para assumir</dt><dd>')[1].split('</dd>')[0]
        self.assertTrue(assumir.startswith('<span class="prazo prazo-perto"'), assumir)
        self.assertIn('>Até ', assumir)
        resolver = html.split('<dt>Prazo para resolver</dt><dd>')[1].split('</dd>')[0]
        self.assertTrue(resolver.startswith('<span class="prazo prazo-ok"'), resolver)
        # Depois de assumido no prazo e resolvido fora dele
        Chamado.objects.filter(pk=chamado.pk).update(
            assumido_em=agora, situacao=Chamado.RESOLVIDO, concluido_em=agora + timedelta(days=3))
        html = self.client.get(reverse('detalhe_chamado', args=[chamado.pk])).content.decode()
        self.assertIn('>Assumido no prazo</span>', html)
        self.assertIn('prazo-fora', html)
        self.assertIn('>Resolvido fora do prazo</span>', html)


class AtenderChamadoTest(BaseTestCase):
    def test_caixa_atender_com_solucao_e_excluir_pede_o_motivo_numa_janela(self):
        sala = SalaDeAula.objects.create(nome='Sala 31')
        chamado = Chamado.objects.create(sala=sala, tipo='notebook', descricao='Não liga.', professor='Paula')
        self.entrar(self.admin)
        html = self.client.get(reverse('detalhe_chamado', args=[chamado.pk])).content.decode()
        self.assertIn('<label for="texto-conclusao">Solução</label>', html)
        self.assertNotIn('O que foi feito', html)
        self.assertIn('Para fechar sem resolver, escreva aqui o motivo.', html)
        # Excluir abre a janela com o motivo (obrigatório)
        self.assertIn('data-abrir-modal="modal-excluir-chamado"', html)
        janela = html.split('id="modal-excluir-chamado"')[1].split('</form>')[0]
        self.assertIn('name="motivo"', janela)
        self.assertIn('required', janela)
        # Resolvido: aparece como "Solução" nos dados do chamado
        self.client.post(reverse('detalhe_chamado', args=[chamado.pk]), {'acao': 'resolver', 'texto': 'Troquei a fonte.'})
        html = self.client.get(reverse('detalhe_chamado', args=[chamado.pk])).content.decode()
        self.assertIn('<dt>Solução</dt>', html)


class TermoTecnologiaEducacionalTest(BaseTestCase):
    """O papel de acesso total aparece nas telas como "Tecnologia Educacional", não como "administrador"
    (o código e os comentários continuam com o nome técnico)"""

    def test_telas_principais_sem_o_termo_administrador(self):
        import re
        self.entrar(self.admin)
        for nome in ('home', 'reservas', 'disponibilidade', 'perfil', 'lista_usuarios', 'configuracoes', 'novidades'):
            html = self.client.get(reverse(nome)).content.decode()
            # Só o texto que se vê: sem scripts e sem as marcações (classes e valores internos ficam de fora),
            # mas com os títulos e rótulos de acessibilidade, que também aparecem
            sem_scripts = re.sub(r'(?s)<script.*?</script>', '', html)
            rotulos = ' '.join(re.findall(r'(?:title|aria-label|placeholder)="([^"]*)"', sem_scripts))
            visivel = re.sub(r'<[^>]+>', ' ', sem_scripts) + ' ' + rotulos
            self.assertNotRegex(visivel, r'(?i)\badministrador(es)?\b', nome)
        self.assertIn('Tecnologia Educacional', self.client.get(reverse('home')).content.decode())
