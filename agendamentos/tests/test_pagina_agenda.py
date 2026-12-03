"""Página Agenda: cabeçalho curto, horários passados recolhidos, "já começou" e ajustes do celular"""
from datetime import datetime, timedelta
from unittest import mock

from django.urls import reverse
from django.utils import timezone

from .base import BaseTestCase


class PaginaAgendaTests(BaseTestCase):
    def abrir(self, usuario, quando=None, **parametros):
        self.client.force_login(usuario)
        if quando is None:
            return self.client.get(reverse('disponibilidade'), parametros).content.decode()
        with mock.patch('django.utils.timezone.now', return_value=quando):
            return self.client.get(reverse('disponibilidade'), parametros).content.decode()

    def as_14h(self):
        return timezone.make_aware(datetime.combine(timezone.localdate(), self.tarde_1.inicio)) + timedelta(hours=1)

    def test_cabecalho_curto_e_dicas_na_legenda(self):
        html = self.abrir(self.professor)
        cabecalho = html.split('<div class="cabecalho-pagina">')[1].split('</form>')[0]
        self.assertNotIn('Clique em um horário livre', cabecalho)
        self.assertIn('todos os ambientes', cabecalho)
        legenda = html.split('aria-label="Legenda da Agenda"')[1].split('</div>')[0]
        self.assertIn('Clique em um horário livre para reservar.', legenda)
        self.assertIn('aparecem só como "Reservado"', legenda)
        # A coordenação vê tudo: a dica do "Reservado" não vale para ela
        self.assertNotIn('aparecem só como "Reservado"', self.abrir(self.coordenador))

    def test_horarios_que_passaram_ficam_recolhidos_hoje(self):
        html = self.abrir(self.professor, self.as_14h())
        self.assertIn('ocultar-passados', html)
        self.assertRegex(html, r'Mostrar passados \(\d+\)')
        self.assertIn('data-texto-ocultar="Ocultar passados"', html)
        self.assertIn('linha-turno turno-encerrado', html)  # a manhã inteira já passou
        self.assertIn('data-mostrar-passados', html)

    def test_no_celular_mostrar_passados_fica_so_com_o_icone(self):
        import re
        from .base import css_completo
        html = self.abrir(self.professor, self.as_14h())
        botao = re.search(r'<button[^>]*data-mostrar-passados[^>]*>(.*?)</button>', html, re.S).group(1)
        # O ícone e o texto (que o leitor de tela continua lendo) estão no botão
        self.assertIn('<svg', botao)
        self.assertRegex(botao, r'<span data-texto-passados>Mostrar passados \(\d+\)</span>')
        # No celular, o texto some só da tela, e o botão vai para o canto, ao lado da lotação do dia
        celular = re.findall(r'@media \(max-width: 640px\) \{(.*?)\n\}', css_completo(), re.S)
        regras = '\n'.join(celular)
        self.assertRegex(regras, r'\.botao-passados \[data-texto-passados\] \{[^}]*clip: rect\(0, 0, 0, 0\)')
        self.assertIn('.topo-grade > .barra-grade:has(.botao-passados) { margin-left: auto;', regras)
        self.assertIn('.botao-passados[aria-pressed="true"]', regras)

    def test_cedo_ou_em_outro_dia_nada_e_recolhido(self):
        self.assertNotIn('data-mostrar-passados', self.abrir(self.professor))  # 06:30: nada passou
        ontem = (timezone.localdate() - timedelta(days=1)).isoformat()
        html = self.abrir(self.professor, self.as_14h(), data=ontem)
        self.assertNotIn('data-mostrar-passados', html)
        self.assertNotIn('turno-encerrado', html)

    def test_coluna_de_horario_separa_inicio_e_fim(self):
        html = self.abrir(self.professor)
        self.assertIn('<span class="hora-inicio">07:00</span><span class="hora-fim"> às 07:50</span>', html)

    def test_marcas_do_celular(self):
        html = self.abrir(self.professor)
        # Grade e Clássica não ficam mais à vista: a clássica está no menu de três pontos
        self.assertNotIn('seletor-visao-agenda', html)
        self.assertIn('>Visão clássica (planilha)</a>', html.split('class="menu-mais atalhos-agenda"')[1].split('</details>')[0])
        classica = self.abrir(self.professor, visao='classica', ambiente=self.lab.pk)
        self.assertIn('← Voltar à grade', classica)
        self.assertIn('so-computador-agenda', html)
