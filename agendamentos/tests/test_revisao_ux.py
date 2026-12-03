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
