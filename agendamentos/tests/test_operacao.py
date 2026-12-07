"""Operação: aviso de erro por e-mail, teste do backup, aviso de chamado atrasado e notificação push"""

import json
import logging
import os
import sqlite3
import sys
import tempfile
from datetime import timedelta
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth.models import Group
from django.core import mail
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from ..avisos_de_erro import AvisoDeErroHandler, chave_do_erro
from ..models import Chamado, InscricaoPush, SalaDeAula
from ..services import chamados as servico
from .base import BaseTestCase

CHAVES_TESTE = {'WEBPUSH_CHAVE_PUBLICA': 'BPublicaDeTeste', 'WEBPUSH_CHAVE_PRIVADA': 'privada-de-teste'}


def registro_de_erro():
    try:
        raise ValueError('falhou')
    except ValueError:
        return logging.LogRecord('django.request', logging.ERROR, __file__, 1, 'Erro interno: %s', ('/x/',), sys.exc_info())


class AvisoDeErroTest(BaseTestCase):
    def setUp(self):
        cache.clear()

    @override_settings(ADMINS=[])
    def test_sem_admins_vai_para_os_administradores_do_sistema(self):
        AvisoDeErroHandler().emit(registro_de_erro())
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.admin.email])

    @override_settings(ADMINS=['ti@example.com'])
    def test_com_admins_vai_para_eles(self):
        AvisoDeErroHandler().emit(registro_de_erro())
        self.assertEqual(mail.outbox[0].to, ['ti@example.com'])

    @override_settings(ADMINS=[])
    def test_o_mesmo_erro_so_e_avisado_de_novo_depois_de_30_minutos(self):
        manipulador = AvisoDeErroHandler()
        manipulador.emit(registro_de_erro())
        manipulador.emit(registro_de_erro())
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(chave_do_erro(registro_de_erro()), chave_do_erro(registro_de_erro()))


class TestarBackupTest(BaseTestCase):
    """O backup de teste é um arquivo SQLite pequeno à parte; o "banco em uso" é simulado (o banco dos
    testes fica com uma gravação aberta durante cada teste e não pode ser copiado)"""

    ATUAIS = {'auth_user': 10, 'agendamentos_agendamento': 100}
    MIGRACOES = {('agendamentos', '0001_initial'), ('agendamentos', '0042_push_e_aviso_de_atraso')}

    def criar_backup(self, pasta, registros=None, migracoes=None):
        arquivo = Path(pasta) / 'agendamentos-20261201-120000.sqlite3'
        banco = sqlite3.connect(str(arquivo))
        for tabela, total in (registros or self.ATUAIS).items():
            banco.execute(f'CREATE TABLE "{tabela}" (id integer primary key)')
            banco.executemany(f'INSERT INTO "{tabela}" (id) VALUES (?)', [(n,) for n in range(total)])
        banco.execute('CREATE TABLE django_migrations (app text, name text)')
        banco.executemany('INSERT INTO django_migrations VALUES (?, ?)', sorted(migracoes or self.MIGRACOES))
        banco.commit()
        banco.close()
        return arquivo

    def rodar(self, arquivo, *extra):
        with mock.patch('agendamentos.management.commands.testar_backup._contagens_atuais',
                        return_value=(self.ATUAIS, set(self.ATUAIS) | {'django_migrations'})),              mock.patch('agendamentos.management.commands.testar_backup._migracoes_atuais', return_value=self.MIGRACOES):
            saida = StringIO()
            call_command('testar_backup', str(arquivo), *extra, stdout=saida)
            return saida.getvalue()

    def test_backup_em_ordem(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.assertIn('Backup em ordem', self.rodar(self.criar_backup(pasta)))

    def test_backup_com_registros_faltando_avisa_os_administradores(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = self.criar_backup(pasta, registros={'auth_user': 10, 'agendamentos_agendamento': 3})
            with self.assertRaisesMessage(CommandError, 'agendamentos_agendamento: o backup tem 3 registros'):
                self.rodar(arquivo, '--email')
        self.assertIn('Backup com problema', mail.outbox[-1].subject)
        self.assertEqual(mail.outbox[-1].to, [self.admin.email])

    def test_backup_anterior_a_ultima_migracao(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = self.criar_backup(pasta, migracoes={('agendamentos', '0001_initial')})
            with self.assertRaisesMessage(CommandError, 'migração(ões) do banco em uso não estão no backup'):
                self.rodar(arquivo)

    def test_arquivo_que_nao_e_banco(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / 'agendamentos-20261201-120000.sqlite3'
            arquivo.write_bytes(b'isto nao e um banco' * 100)
            with self.assertRaises(Exception):
                self.rodar(arquivo)

    def test_dump_do_mysql_incompleto(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / 'agendamentos-20261201-120000.sql'
            arquivo.write_text('-- MySQL dump 10.13\nCREATE TABLE x (id int);\n' + 'x' * 2000, encoding='utf-8')
            with self.assertRaisesMessage(CommandError, 'terminou pela metade'):
                call_command('testar_backup', str(arquivo), stdout=StringIO())

    def test_sem_backup_na_pasta(self):
        with tempfile.TemporaryDirectory() as pasta, mock.patch.dict('os.environ', {'BACKUP_PASTA': pasta}):
            with self.assertRaisesMessage(CommandError, 'Nenhum backup'):
                call_command('testar_backup', stdout=StringIO())


class AvisoDeAtrasoTest(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.tecnico = cls.criar_usuario('tec', first_name='Tiago')
        cls.tecnico.groups.add(Group.objects.get(name=settings.GRUPO_TECNOLOGIA))
        cls.sala = SalaDeAula.objects.create(nome='Sala 5')

    def atrasado(self, **campos):
        dados = {'sala': self.sala, 'tipo': 'projetor', 'descricao': 'Não liga', 'professor': 'Paula Teste',
                 'prazo_assumir': timezone.now() - timedelta(minutes=5), 'prazo_resolver': timezone.now() + timedelta(days=1)}
        dados.update(campos)
        return Chamado.objects.create(**dados)

    def test_avisa_por_email_uma_vez_por_prazo(self):
        chamado = self.atrasado(impede_aula=True)
        self.assertEqual(servico.avisar_atrasos(), 1)
        self.assertEqual(servico.avisar_atrasos(), 0)  # o mesmo prazo não é avisado de novo
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.tecnico.email])
        self.assertIn(f'URGENTE · Chamado nº {chamado.pk} atrasado', mail.outbox[0].subject)
        self.assertIn('prazo para assumir vencido', mail.outbox[0].body)
        # Venceu outro prazo (resolver): avisa de novo
        Chamado.objects.filter(pk=chamado.pk).update(assumido_em=timezone.now(), prazo_resolver=timezone.now() - timedelta(minutes=1))
        self.assertEqual(servico.avisar_atrasos(), 1)
        self.assertIn('prazo para resolver vencido', mail.outbox[-1].body)

    def test_varios_atrasados_num_email_so(self):
        self.atrasado()
        self.atrasado(sala=SalaDeAula.objects.create(nome='Sala 6'))
        self.assertEqual(servico.avisar_atrasos(), 2)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('2 chamados atrasados', mail.outbox[0].subject)

    def test_aguardando_e_no_prazo_nao_sao_avisados(self):
        self.atrasado(situacao=Chamado.AGUARDANDO)
        Chamado.objects.create(sala=self.sala, tipo='som', descricao='Ok', professor='Paula Teste')
        self.assertEqual(servico.avisar_atrasos(), 0)

    def test_comando_de_hora_em_hora(self):
        self.atrasado()
        saida = StringIO()
        call_command('verificar_chamados', stdout=saida)
        self.assertIn('avisados agora: 1', saida.getvalue())

    def test_consulta_da_equipe_tambem_verifica_no_maximo_a_cada_2_minutos(self):
        cache.clear()
        self.atrasado()
        self.entrar(self.tecnico)
        dados = self.client.get(reverse('api_chamados_novos')).json()
        self.assertEqual(len(dados['atrasados']), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.atrasado(sala=SalaDeAula.objects.create(nome='Sala 7'))
        self.client.get(reverse('api_chamados_novos'))
        self.assertEqual(len(mail.outbox), 1)  # dentro dos 2 minutos, espera a próxima verificação


class NotificacaoPushTest(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.tecnico = cls.criar_usuario('tec', first_name='Tiago')
        cls.tecnico.groups.add(Group.objects.get(name=settings.GRUPO_TECNOLOGIA))
        cls.sala = SalaDeAula.objects.create(nome='Sala 5')

    def inscrever(self, usuario, endpoint='https://push.example.com/abc'):
        return InscricaoPush.objects.create(usuario=usuario, endpoint=endpoint, p256dh='chave', auth='segredo')

    def test_service_worker_na_raiz_do_site(self):
        resposta = self.client.get('/sw.js')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta['Service-Worker-Allowed'], '/')
        self.assertIn("addEventListener('push'", resposta.content.decode())

    def test_inscrever_e_cancelar_um_aparelho(self):
        self.entrar(self.tecnico)
        dados = {'endpoint': 'https://push.example.com/xyz', 'keys': {'p256dh': 'chave', 'auth': 'segredo'}}
        resposta = self.client.post(reverse('push_inscrever'), dados, content_type='application/json')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(InscricaoPush.objects.get().usuario, self.tecnico)
        self.client.post(reverse('push_cancelar'), {'endpoint': dados['endpoint']}, content_type='application/json')
        self.assertFalse(InscricaoPush.objects.exists())

    def test_professor_nao_se_inscreve_e_endereco_tem_de_ser_https(self):
        self.entrar(self.professor)
        dados = {'endpoint': 'https://push.example.com/xyz', 'keys': {'p256dh': 'c', 'auth': 's'}}
        self.assertEqual(self.client.post(reverse('push_inscrever'), dados, content_type='application/json').status_code, 403)
        self.entrar(self.tecnico)
        dados['endpoint'] = 'http://inseguro.example.com/x'
        self.assertEqual(self.client.post(reverse('push_inscrever'), dados, content_type='application/json').status_code, 400)

    @override_settings(**CHAVES_TESTE)
    def test_chamado_novo_e_atraso_mandam_push_e_aparelho_sumido_e_apagado(self):
        valido = self.inscrever(self.tecnico)
        sumido = self.inscrever(self.admin, 'https://push.example.com/sumido')
        self.inscrever(self.professor, 'https://push.example.com/professor')  # professor não recebe
        enviados = []

        def falso_webpush(info, dados, **kwargs):
            from pywebpush import WebPushException
            if info['endpoint'].endswith('sumido'):
                raise WebPushException('sumiu', response=mock.Mock(status_code=410))
            enviados.append((info['endpoint'], dados))

        with mock.patch('pywebpush.webpush', falso_webpush):
            chamado = Chamado.objects.create(sala=self.sala, tipo='internet', descricao='Caiu', professor='Paula Teste',
                                             impede_aula=True)
            servico.avisar_novo(chamado)
        self.assertEqual([e for e, _ in enviados], [valido.endpoint])
        mensagem = json.loads(enviados[0][1])
        self.assertEqual(mensagem['texto'], f'nº {chamado.pk} · Sala 5 · Internet · impede a aula')
        self.assertNotIn('Caiu', enviados[0][1])  # o texto do professor não vai no push
        self.assertFalse(InscricaoPush.objects.filter(pk=sumido.pk).exists())

    def test_sem_chaves_nao_envia_nada(self):
        self.inscrever(self.tecnico)
        with mock.patch('pywebpush.webpush') as falso:
            servico.avisar_novo(Chamado.objects.create(sala=self.sala, tipo='som', descricao='x', professor='Paula Teste'))
        falso.assert_not_called()

    @override_settings(**CHAVES_TESTE)
    def test_pagina_leva_a_chave_publica_so_para_quem_acompanha(self):
        self.entrar(self.tecnico)
        self.assertContains(self.client.get(reverse('home')), 'data-push-chave="BPublicaDeTeste"')
        self.entrar(self.professor)
        self.assertNotContains(self.client.get(reverse('home')), 'data-push-chave')

    def test_gerar_chaves(self):
        saida = StringIO()
        call_command('gerar_chaves_push', stdout=saida)
        texto = saida.getvalue()
        self.assertRegex(texto, r'WEBPUSH_CHAVE_PUBLICA=[A-Za-z0-9_-]{87}')
        self.assertRegex(texto, r'WEBPUSH_CHAVE_PRIVADA=[A-Za-z0-9_-]{43}')


class AvisoDeHomologacaoTest(BaseTestCase):
    @override_settings(AMBIENTE_AVISO='HOMOLOGAÇÃO')
    def test_faixa_e_titulo_na_copia_de_teste(self):
        for resposta in (self.client.get(reverse('login')), self.client.get(reverse('agenda_publica'))):
            self.assertContains(resposta, '<div class="faixa-ambiente" role="note">HOMOLOGAÇÃO: cópia de teste.')
            self.assertContains(resposta, '<title>[HOMOLOGAÇÃO] ')

    def test_site_de_verdade_sem_faixa(self):
        self.assertNotContains(self.client.get(reverse('login')), 'faixa-ambiente')


def _script_atualizar():
    import importlib.util
    caminho = Path(__file__).resolve().parents[2] / 'scripts' / 'atualizar_servidor.py'
    spec = importlib.util.spec_from_file_location('atualizar_servidor', caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class AtualizarServidorTest(BaseTestCase):
    def test_simulacao_mostra_os_passos_na_ordem(self):
        script = _script_atualizar()
        with tempfile.TemporaryDirectory() as pasta:
            projeto = Path(pasta) / 'agendamentos'
            projeto.mkdir()
            (projeto / '.env').write_text('SITE_URL=https://exemplo.pythonanywhere.com\n', encoding='utf-8')
            (projeto / 'requirements.txt').write_text('Django==6.0.9\nmysqlclient==2.3.0\n', encoding='utf-8')
            pacote = Path(pasta) / 'pacote.zip'
            import zipfile
            with zipfile.ZipFile(pacote, 'w') as z:
                z.writestr('agendamentos/manage.py', '')
            linhas = []
            sem_token = {k: v for k, v in os.environ.items() if k != 'API_TOKEN'}
            with mock.patch.object(script, 'PROJETO', projeto), mock.patch.dict('os.environ', sem_token, clear=True):
                codigo = script.main([str(pacote), '--simular', '--wsgi', str(Path(pasta) / 'site_wsgi.py')], saida=linhas.append)
        texto = '\n'.join(linhas)
        self.assertEqual(codigo, 0)
        ordem = ['backup_banco', 'testar_backup', 'descompactar', 'pip install', 'migrate --noinput', 'createcachetable',
                 'collectstatic --noinput', 'tocar', '/saude/', 'simulação: nada foi mudado']
        posicoes = [texto.index(trecho) for trecho in ordem]
        self.assertEqual(posicoes, sorted(posicoes))

    def test_para_sem_env_e_com_pacote_errado(self):
        script = _script_atualizar()
        with tempfile.TemporaryDirectory() as pasta:
            linhas = []
            with mock.patch.object(script, 'PROJETO', Path(pasta)):
                self.assertEqual(script.main(['pacote.zip', '--simular'], saida=linhas.append), 1)
            self.assertIn('Não achei o .env', '\n'.join(linhas))


class _Resposta:
    """Resposta falsa do urlopen (com o bloco with)"""
    def __init__(self, corpo, status=200):
        self.corpo, self.status = corpo, status

    def __enter__(self):
        return self

    def __exit__(self, *erro):
        return False

    def read(self):
        return self.corpo.encode('utf-8')


class ConferirVersaoPublicadaTest(BaseTestCase):
    """07/12/2026: o toque no WSGI não recarregou e o site ficou na 0.89.14 depois de "publicar" a 0.89.15.
    Agora o /saude/ informa a versão, o script recarrega pela API e confere se a versão nova está no ar."""

    def test_saude_informa_a_versao(self):
        self.assertEqual(self.client.get(reverse('saude')).json()['versao'], settings.VERSAO)

    def test_versao_do_codigo_vem_do_settings(self):
        script = _script_atualizar()
        self.assertEqual(script.versao_do_codigo(), settings.VERSAO)

    def conferir(self, respostas, recarregar=None):
        script = _script_atualizar()
        linhas = []
        atualizacao = script.Atualizacao(saida=linhas.append)
        fila = iter(respostas)
        abrir = mock.patch.object(script.urllib.request, 'urlopen', side_effect=lambda *a, **k: next(fila))
        with abrir, mock.patch.object(script.time, 'sleep'):
            try:
                atualizacao.conferir_site('https://exemplo.pythonanywhere.com', '0.90.0-beta',
                                          recarregar_de_novo=recarregar, tentativas=6, espera=0)
                erro = None
            except script.Falha as falha:
                erro = str(falha)
        return '\n'.join(linhas), erro

    def test_espera_a_versao_nova(self):
        antiga = _Resposta('{"situacao": "ok"}')  # versão de antes do /saude/ informar a versão
        nova = _Resposta('{"situacao": "ok", "versao": "0.90.0-beta"}')
        texto, erro = self.conferir([antiga, antiga, nova])
        self.assertIsNone(erro)
        self.assertIn('Site no ar, na versão 0.90.0-beta.', texto)

    def test_continua_na_antiga_recarrega_de_novo_e_para(self):
        antiga = _Resposta('{"situacao": "ok", "versao": "0.89.16-alfa"}')
        recarregou = mock.Mock()
        texto, erro = self.conferir([antiga] * 6, recarregar=recarregou)
        recarregou.assert_called_once()
        self.assertIn('recarregando de novo', texto)
        self.assertIn('ainda na versão 0.89.16-alfa (esperada 0.90.0-beta)', erro)
        self.assertIn('Reload', erro)

    def test_recarrega_pela_api_com_o_token_do_console(self):
        script = _script_atualizar()
        linhas, pedidos = [], []
        atualizacao = script.Atualizacao(saida=linhas.append)
        ambiente = {'API_TOKEN': 'token-de-teste', 'USER': 'escola', 'PYTHONANYWHERE_SITE': 'www.pythonanywhere.com'}
        abrir = mock.patch.object(script.urllib.request, 'urlopen',
                                  side_effect=lambda p, **k: pedidos.append(p) or _Resposta('{}'))
        with mock.patch.dict('os.environ', ambiente), abrir:
            atualizacao.recarregar('/nao/existe_wsgi.py', 'https://escola.pythonanywhere.com/')
        self.assertEqual(len(pedidos), 1)
        self.assertEqual(pedidos[0].get_method(), 'POST')
        self.assertEqual(pedidos[0].full_url,
                         'https://www.pythonanywhere.com/api/v0/user/escola/webapps/escola.pythonanywhere.com/reload/')
        self.assertEqual(pedidos[0].get_header('Authorization'), 'Token token-de-teste')
        self.assertNotIn('tocar', '\n'.join(linhas))

    def test_sem_token_toca_o_wsgi(self):
        import os
        script = _script_atualizar()
        linhas = []
        with tempfile.TemporaryDirectory() as pasta:
            wsgi = Path(pasta) / 'site_wsgi.py'
            wsgi.write_text('', encoding='utf-8')
            sem_token = {k: v for k, v in os.environ.items() if k != 'API_TOKEN'}
            with mock.patch.dict('os.environ', sem_token, clear=True):
                script.Atualizacao(saida=linhas.append).recarregar(str(wsgi), 'https://escola.pythonanywhere.com/')
        self.assertIn(f'> tocar {wsgi}', '\n'.join(linhas))
