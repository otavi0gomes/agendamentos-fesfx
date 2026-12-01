"""Agenda clássica "como numa planilha": Turma e Aula preenchidas na própria célula (reserva_rapida)"""
from datetime import timedelta

from django.urls import reverse

from ..models import Agendamento, HistoricoReserva
from .base import BaseTestCase


class ReservaRapidaTests(BaseTestCase):
    def enviar(self, usuario=None, **campos):
        if usuario is not None:
            self.entrar(usuario)
        dados = {'data': self.daqui_5.isoformat(), 'ambiente': self.lab.pk, 'horario': self.manha_2.pk,
                 'turma': self.turma_ef2.pk, 'aula': 'Robótica'}
        dados.update(campos)
        return self.client.post(reverse('reserva_rapida'), dados, HTTP_X_REQUESTED_WITH='XMLHttpRequest')

    def test_grava_em_nome_de_quem_digita(self):
        resposta = self.enviar(self.professor)
        self.assertEqual(resposta.status_code, 200)
        j = resposta.json()
        self.assertTrue(j['ok'])
        reserva = Agendamento.objects.get(pk=j['id'])
        self.assertEqual((reserva.usuario, reserva.ambiente, reserva.horario, reserva.aula),
                         (self.professor, self.lab, self.manha_2, 'Robótica'))
        self.assertEqual(j['turma'], str(self.turma_ef2))
        self.assertEqual(j['editar'], reverse('editar_agendamento', args=[reserva.pk]))
        self.assertTrue(HistoricoReserva.objects.filter(agendamento=reserva, acao=HistoricoReserva.CRIADA).exists())

    def test_administrador_digita_o_professor(self):
        from django.core import mail
        j = self.enviar(self.admin, para=self.professor.pk).json()
        self.assertTrue(j['ok'])
        self.assertFalse(j['minha'])
        reserva = Agendamento.objects.get(pk=j['id'])
        self.assertEqual(reserva.usuario, self.professor)
        self.assertIn('em nome de', j['mensagem'])
        self.assertTrue(HistoricoReserva.objects.filter(agendamento=reserva, detalhes__startswith='Em nome de').exists())
        self.assertTrue(any(self.professor.email in m.to for m in mail.outbox))

    def test_administrador_sem_professor_fica_no_proprio_nome(self):
        j = self.enviar(self.admin).json()
        self.assertTrue(j['minha'])
        self.assertEqual(Agendamento.objects.get(pk=j['id']).usuario, self.admin)

    def test_professor_nao_reserva_em_nome_de_outro(self):
        j = self.enviar(self.professor, para=self.outro_professor.pk).json()
        self.assertTrue(j['ok'])
        self.assertEqual(Agendamento.objects.get(pk=j['id']).usuario, self.professor)

    def test_horario_ocupado_volta_o_motivo(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.lab, horario=self.manha_2, usuario=self.outro_professor)
        resposta = self.enviar(self.professor)
        self.assertIn(resposta.status_code, (400, 409))
        self.assertFalse(resposta.json()['ok'])
        self.assertTrue(resposta.json()['erro'])
        self.assertEqual(Agendamento.objects.filter(data=self.daqui_5, horario=self.manha_2, ambiente=self.lab).count(), 1)

    def test_sem_aula_ou_no_passado_nao_grava(self):
        self.assertEqual(self.enviar(self.professor, aula='').status_code, 400)
        ontem = self.hoje - timedelta(days=1)
        self.assertEqual(self.enviar(self.professor, data=ontem.isoformat()).status_code, 400)
        self.assertFalse(Agendamento.objects.exists())

    def test_turma_em_outro_ambiente_no_mesmo_horario_pede_a_janela(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.sala, horario=self.manha_2,
                               usuario=self.outro_professor, turma=self.turma_ef2)
        resposta = self.enviar(self.professor)
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('Livre', resposta.json()['erro'])

    def test_quem_nao_reserva_e_get_sao_recusados(self):
        self.assertEqual(self.enviar(self.sem_permissao).status_code, 403)
        self.entrar(self.professor)
        self.assertEqual(self.client.get(reverse('reserva_rapida')).status_code, 405)
        self.client.logout()
        self.assertEqual(self.enviar().status_code, 302)  # sem login, vai para o login


class CelulasDaClassicaTests(BaseTestCase):
    def classica(self, usuario):
        self.entrar(usuario)
        return self.client.get(reverse('disponibilidade'), {
            'visao': 'classica', 'ambiente': self.lab.pk, 'data': self.daqui_5.isoformat()})

    def test_horario_livre_vira_celula_de_planilha(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.lab, horario=self.manha_1)
        resposta = self.classica(self.professor)
        self.assertContains(resposta, 'data-celula-planilha')
        self.assertContains(resposta, 'class="classica-campo" data-campo="turma"')
        self.assertContains(resposta, reverse('reserva_rapida'))
        self.assertContains(resposta, 'js/agenda_classica.js')
        # O horário ocupado não vira célula de planilha (uma a menos que o total de horários do dia)
        html = resposta.content.decode()
        self.assertEqual(html.count('data-celula-planilha'), html.count('classica-bloco') - 1)

    def test_so_o_administrador_digita_o_professor_com_sugestoes(self):
        resposta = self.classica(self.admin)
        self.assertContains(resposta, 'id="professores-classica"')
        self.assertContains(resposta, 'data-campo="prof"')
        self.assertIn({'id': self.professor.pk, 'nome': 'Ana'}, resposta.context['professores_classica'])
        resposta = self.classica(self.professor)
        self.assertNotContains(resposta, 'id="professores-classica"')
        self.assertNotContains(resposta, 'data-campo="prof"')

    def test_turma_da_ultima_reserva_vira_sugestao(self):
        self.criar_agendamento(data=self.amanha, turma=self.turma_ef2)
        resposta = self.classica(self.professor)
        self.assertContains(resposta, f'data-turma-sugerida="{self.turma_ef2.pk}"')

    def test_quem_nao_reserva_nao_ve_celulas_editaveis(self):
        resposta = self.classica(self.sem_permissao)
        self.assertNotContains(resposta, 'data-celula-planilha')
        self.assertNotContains(resposta, 'classica-campo')


class CelulaNaoCresceTests(BaseTestCase):
    def test_campo_da_celula_nao_tem_altura_nem_borda_propria(self):
        from pathlib import Path

        from django.conf import settings
        css = (Path(settings.BASE_DIR) / 'agendamentos/static/agendamentos/css/app.css').read_text(encoding='utf-8')
        self.assertIn('.classica-dados input.classica-entrada {', css)
        regra = css.split('.classica-dados input.classica-entrada {', 1)[1].split('}', 1)[0]
        for parte in ('height: auto', 'min-height: 0', 'padding: 0', 'border: 0', 'line-height: inherit'):
            self.assertIn(parte, regra)
        self.assertNotIn('.classica-editando .classica-dados dd { padding: 0; }', css)

    def test_sugestoes_em_lista_propria_logo_abaixo_da_celula(self):
        from pathlib import Path

        from django.conf import settings
        pasta = Path(settings.BASE_DIR) / 'agendamentos/static/agendamentos'
        js = (pasta / 'js/agenda_classica.js').read_text(encoding='utf-8')
        self.assertNotIn("setAttribute('list'", js)  # a datalist do navegador abria fora do lugar
        self.assertIn("caixa.className = 'classica-sugestoes'", js)
        self.assertIn('getBoundingClientRect', js)
        css = (pasta / 'css/app.css').read_text(encoding='utf-8')
        self.assertIn('.classica-sugestoes {', css)


class NaoUsouNaClassicaTests(BaseTestCase):
    def classica(self, usuario):
        self.entrar(usuario)
        return self.client.get(reverse('disponibilidade'), {
            'visao': 'classica', 'ambiente': self.lab.pk, 'data': self.daqui_5.isoformat()})

    def test_coordenacao_ve_nao_usou_em_vermelho(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.lab, horario=self.manha_1, uso=Agendamento.NAO_USOU)
        resposta = self.classica(self.coordenador)
        self.assertContains(resposta, 'classica-nao-usou')
        self.assertContains(resposta, 'Não utilizado')

    def test_dono_ve_o_proprio_nao_usou(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.lab, horario=self.manha_1, uso=Agendamento.NAO_USOU)
        resposta = self.classica(self.professor)
        self.assertContains(resposta, 'classica-nao-usou')
        self.assertContains(resposta, 'Não utilizado · você')

    def test_professor_nao_ve_o_nao_usou_do_colega(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.lab, horario=self.manha_1, uso=Agendamento.NAO_USOU,
                               usuario=self.outro_professor)
        resposta = self.classica(self.professor)
        self.assertNotContains(resposta, 'classica-nao-usou')
        self.assertNotContains(resposta, 'Não utilizado')

    def test_usei_continua_ocupado(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.lab, horario=self.manha_1, uso=Agendamento.USOU)
        resposta = self.classica(self.coordenador)
        self.assertNotContains(resposta, 'classica-nao-usou')


class EncerradoNaClassicaTests(BaseTestCase):
    def classica(self, usuario, data):
        self.entrar(usuario)
        return self.client.get(reverse('disponibilidade'), {
            'visao': 'classica', 'ambiente': self.lab.pk, 'data': data.isoformat()})

    def passada(self, **campos):
        from datetime import timedelta
        return self.criar_agendamento(data=self.hoje - timedelta(days=1), ambiente=self.lab, horario=self.manha_1, **campos)

    def test_aula_usada_que_terminou_fica_encerrado(self):
        reserva = self.passada(uso=Agendamento.USOU, aula='Robótica usada')
        resposta = self.classica(self.coordenador, reserva.data)
        self.assertContains(resposta, 'classica-usou')
        self.assertContains(resposta, '>Encerrado</div>')
        self.assertContains(resposta, 'Robótica usada')  # os dados continuam à vista

    def test_sem_resposta_continua_ocupado(self):
        reserva = self.passada()
        resposta = self.classica(self.coordenador, reserva.data)
        self.assertNotContains(resposta, 'classica-usou')
        self.assertContains(resposta, '>Ocupado</div>')

    def test_colega_tambem_ve_encerrado(self):
        reserva = self.passada(uso=Agendamento.USOU, usuario=self.outro_professor)
        resposta = self.classica(self.professor, reserva.data)
        self.assertContains(resposta, 'classica-usou')
        self.assertContains(resposta, '>Encerrado</div>')

    def test_usei_numa_aula_futura_nao_e_encerrado(self):
        self.criar_agendamento(data=self.daqui_5, ambiente=self.lab, horario=self.manha_1, uso=Agendamento.USOU)
        resposta = self.classica(self.coordenador, self.daqui_5)
        self.assertNotContains(resposta, 'classica-usou')
