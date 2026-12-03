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
        dados = {'professor': 'Paula Teste', 'tipo': 'som', 'descricao': 'Sem som.'}
        dados.update(campos)
        return self.client.post(self.endereco, dados)

    def test_a_aula_parou_e_uma_escolha_obrigatoria(self):
        resposta = self.enviar()
        self.assertContains(resposta, 'Diga se o problema impede a aula.')
        self.assertFalse(Chamado.objects.exists())
        self.enviar(impede_aula='sim')
        self.assertTrue(Chamado.objects.get().impede_aula)
        self.enviar(impede_aula='nao', tipo='ar')
        self.assertFalse(Chamado.objects.get(tipo='ar').impede_aula)

    def test_formulario_tem_icones_e_sim_nao(self):
        html = self.client.get(self.endereco).content.decode()
        self.assertEqual(html.count('class="icone-chamado"'), len(Chamado.TIPOS))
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
        self.assertIn('grid-template-areas: "nome seg sit" "fut tot tot" "acoes acoes acoes";', css)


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
        self.assertIn(f'href="{reverse("editar_sala", args=[sala.pk])}" title="Renomear Sala 3">Sala 3</a>', html)
        self.assertNotIn('>Renomear</a>', html)
