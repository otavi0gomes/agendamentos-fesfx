"""Assistente de instalação no PythonAnywhere (scripts/instalar_pythonanywhere.py)"""
import importlib.util
import io
import json
import tempfile
import urllib.error
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase

CAMINHO = Path(__file__).resolve().parents[2] / 'scripts' / 'instalar_pythonanywhere.py'
_spec = importlib.util.spec_from_file_location('instalar_pythonanywhere', CAMINHO)
inst = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inst)


class RespostaFalsa(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class AbridorFalso:
    """Guarda os pedidos feitos à API e devolve respostas prontas, na ordem."""

    def __init__(self, *respostas):
        self.respostas = list(respostas)
        self.pedidos = []

    def __call__(self, pedido, timeout=None):
        self.pedidos.append(pedido)
        resposta = self.respostas.pop(0) if self.respostas else {}
        if isinstance(resposta, Exception):
            raise resposta
        return RespostaFalsa(json.dumps(resposta).encode())


class PartesSemEfeitoTests(SimpleTestCase):
    def test_chave_longa_e_segura_para_o_env(self):
        chave = inst.gerar_chave()
        self.assertGreaterEqual(len(chave), 50)
        self.assertRegex(chave, r'^[A-Za-z0-9_-]+$')
        self.assertNotEqual(chave, inst.gerar_chave())

    def test_env_com_gmail(self):
        email = {'provedor': 'smtp', 'host': 'smtp.gmail.com', 'porta': '587', 'usuario': 'a@gmail.com',
                 'senha': 'abcdabcdabcdabcd', 'remetente': 'a@gmail.com'}
        env = inst.montar_env('/home/u/agendamentos', 'agendamentos.fsfx.com.br', email, 'ti@fsfx.com.br', '/home/u/backups')
        valores = self._ler(env)
        self.assertEqual(valores['DJANGO_SETTINGS_MODULE'], 'core.settings.prod')
        self.assertEqual(valores['ALLOWED_HOSTS'], 'agendamentos.fsfx.com.br')
        self.assertEqual(valores['SITE_URL'], 'https://agendamentos.fsfx.com.br')
        self.assertEqual(valores['DB_ENGINE'], 'django.db.backends.sqlite3')
        self.assertEqual(valores['DB_NAME'], '/home/u/agendamentos/db.sqlite3')
        self.assertEqual(valores['EMAIL_HOST_PASSWORD'], 'abcdabcdabcdabcd')
        self.assertEqual(valores['ADMINS'], 'ti@fsfx.com.br')
        self.assertGreaterEqual(len(valores['DJANGO_SECRET_KEY']), 50)

    def test_env_com_brevo_e_sem_email(self):
        brevo = self._ler(inst.montar_env('/p', 'u.pythonanywhere.com', {'provedor': 'brevo', 'chave': 'xkeysib-1', 'remetente': 'r@x.com'}, '', '/b'))
        self.assertEqual((brevo['EMAIL_PROVEDOR'], brevo['BREVO_API_KEY']), ('brevo', 'xkeysib-1'))
        sem = self._ler(inst.montar_env('/p', 'u.pythonanywhere.com', {'provedor': None}, '', '/b'))
        self.assertNotIn('EMAIL_PROVEDOR', sem)

    def _ler(self, conteudo):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / '.env'
            arquivo.write_text(conteudo, encoding='utf-8')
            return inst.ler_env(arquivo)

    def test_ler_env_ignora_comentarios_e_aspas(self):
        valores = self._ler('# comentário\nA=1\nB="dois"\n\nC=x=y\n')
        self.assertEqual(valores, {'A': '1', 'B': 'dois', 'C': 'x=y'})

    def test_arquivo_e_conteudo_do_wsgi(self):
        self.assertEqual(inst.nome_wsgi('Agendamentos.FSFX.com.br'), '/var/www/agendamentos_fsfx_com_br_wsgi.py')
        codigo = inst.conteudo_wsgi('/home/u/agendamentos')
        compile(codigo, 'wsgi.py', 'exec')
        self.assertIn("caminho = '/home/u/agendamentos'", codigo)
        self.assertIn('core.settings.prod', codigo)

    def test_versao_python_segue_a_preferencia(self):
        existentes = {'python3.12': '/usr/bin/python3.12', 'python3.13': '/usr/bin/python3.13'}
        self.assertEqual(inst.versao_python(existentes.get), ('3.13', '/usr/bin/python3.13'))
        self.assertEqual(inst.versao_python({}.get), (None, None))

    def test_dominio_proprio_e_dns(self):
        self.assertFalse(inst.dominio_proprio('usuario.pythonanywhere.com'))
        self.assertTrue(inst.dominio_proprio('agendamentos.fsfx.com.br'))
        cname = lambda d: (d, ['webapp-123.pythonanywhere.com'], ['1.2.3.4'])  # noqa: E731
        self.assertTrue(inst.aponta_para_pythonanywhere('agendamentos.fsfx.com.br', cname))

        def sem_registro(_):
            raise OSError('não existe')
        self.assertFalse(inst.aponta_para_pythonanywhere('agendamentos.fsfx.com.br', sem_registro))
        outro = lambda d: (d, [], ['9.9.9.9'])  # noqa: E731
        self.assertFalse(inst.aponta_para_pythonanywhere('agendamentos.fsfx.com.br', outro))


class ApiTests(SimpleTestCase):
    def test_pedido_leva_token_metodo_e_dados(self):
        abrir = AbridorFalso({'id': 1})
        api = inst.Api('professor', 'tok', 'eu.pythonanywhere.com', abrir)
        api.criar_webapp('agendamentos.fsfx.com.br', '3.13')
        pedido = abrir.pedidos[0]
        self.assertEqual(pedido.full_url, 'https://eu.pythonanywhere.com/api/v0/user/professor/webapps/')
        self.assertEqual(pedido.get_method(), 'POST')
        self.assertEqual(pedido.get_header('Authorization'), 'Token tok')
        self.assertIn(b'python_version=python313', pedido.data)
        self.assertIn(b'domain_name=agendamentos.fsfx.com.br', pedido.data)

    def test_valores_logicos_vao_em_minusculas(self):
        abrir = AbridorFalso({})
        inst.Api('u', 't', abrir=abrir).configurar_webapp('d.com', force_https=True)
        self.assertEqual(abrir.pedidos[0].get_method(), 'PATCH')
        self.assertEqual(abrir.pedidos[0].data, b'force_https=true')

    def test_token_recusado_vira_erro_explicado(self):
        erro = urllib.error.HTTPError('url', 401, 'Unauthorized', {}, io.BytesIO(b'{"detail": "Invalid token."}'))
        api = inst.Api('u', 't', abrir=AbridorFalso(erro))
        with self.assertRaisesRegex(inst.ErroApi, 'token recusado'):
            api.webapps()


class EtapasTests(SimpleTestCase):
    def test_tarefa_diaria_nao_e_duplicada(self):
        pasta, venv = Path('/home/u/agendamentos'), Path('/home/u/.virtualenvs/agendamentos')
        comando = inst.comando_tarefa(pasta, venv)
        abrir = AbridorFalso([{'id': 7, 'command': comando}])
        with mock.patch('builtins.print'):
            inst.etapa_tarefa(inst.Api('u', 't', abrir=abrir), pasta, venv)
        self.assertEqual([p.get_method() for p in abrir.pedidos], ['GET'])

    def test_tarefa_diaria_criada_as_18h_de_brasilia(self):
        abrir = AbridorFalso([], {'id': 8})
        with mock.patch('builtins.print'):
            inst.etapa_tarefa(inst.Api('u', 't', abrir=abrir), Path('/p'), Path('/v'))
        criar = abrir.pedidos[1]
        self.assertEqual(criar.get_method(), 'POST')
        self.assertIn(b'hour=21', criar.data)
        self.assertIn(b'interval=daily', criar.data)

    def test_conta_sem_tarefa_agendada_nao_interrompe(self):
        erro = urllib.error.HTTPError('url', 403, 'Forbidden', {}, io.BytesIO(b'{}'))
        abrir = AbridorFalso([], erro)
        with mock.patch('builtins.print') as saida:
            inst.etapa_tarefa(inst.Api('u', 't', abrir=abrir), Path('/p'), Path('/v'))
        self.assertTrue(any('TAREFA_DIARIA_REMOTA' in str(c) for c in saida.call_args_list))

    def test_https_espera_o_cname(self):
        abrir = AbridorFalso()
        with mock.patch('builtins.print'):
            pronto = inst.etapa_https(inst.Api('u', 't', abrir=abrir), 'agendamentos.fsfx.com.br', lambda d: (d, [], ['9.9.9.9']))
        self.assertFalse(pronto)
        self.assertEqual(abrir.pedidos, [])

    def test_https_ativado_quando_o_cname_existe(self):
        abrir = AbridorFalso({}, {}, {})
        resolver = lambda d: (d, ['webapp-1.pythonanywhere.com'], [])  # noqa: E731
        with mock.patch('builtins.print'):
            pronto = inst.etapa_https(inst.Api('u', 't', abrir=abrir), 'agendamentos.fsfx.com.br', resolver)
        self.assertTrue(pronto)
        caminhos = [p.full_url.rsplit('/user/u/', 1)[1] for p in abrir.pedidos]
        self.assertEqual(caminhos, ['webapps/agendamentos.fsfx.com.br/ssl/',
                                    'webapps/agendamentos.fsfx.com.br/',
                                    'webapps/agendamentos.fsfx.com.br/reload/'])
        self.assertIn(b'letsencrypt-auto-renew', abrir.pedidos[0].data)

    def _etapa_web(self, apps, dominio):
        abrir = AbridorFalso(apps, {}, {}, {}, {}, {})
        with tempfile.TemporaryDirectory() as www, mock.patch.object(inst, 'PASTA_WSGI', www), mock.patch('builtins.print'):
            nova = inst.etapa_web(inst.Api('u', 't', abrir=abrir), dominio, '3.13', Path('/home/u/agendamentos'), Path('/v'))
            wsgi = Path(inst.nome_wsgi(dominio)).read_text(encoding='utf-8')
        patch = next(p for p in abrir.pedidos if p.get_method() == 'PATCH')
        return nova, patch.data.decode(), wsgi

    def test_app_nova_com_dominio_proprio_comeca_sem_forcar_https(self):
        nova, patch, wsgi = self._etapa_web([], 'agendamentos.fsfx.com.br')
        self.assertTrue(nova)
        self.assertIn('force_https=false', patch)
        self.assertIn('core.settings.prod', wsgi)

    def test_app_existente_com_dominio_proprio_mantem_o_https(self):
        nova, patch, _ = self._etapa_web([{'domain_name': 'agendamentos.fsfx.com.br'}], 'agendamentos.fsfx.com.br')
        self.assertFalse(nova)
        self.assertNotIn('force_https', patch)

    def test_endereco_pythonanywhere_sempre_forca_https(self):
        _, patch, _ = self._etapa_web([{'domain_name': 'u.pythonanywhere.com'}], 'u.pythonanywhere.com')
        self.assertIn('force_https=true', patch)

    def test_perguntas_aceitam_o_padrao_e_insistem_no_obrigatorio(self):
        respostas = iter(['', '', 'valor', 'x', 'n'])
        with mock.patch.object(inst, 'entrada', lambda _: next(respostas)), mock.patch('builtins.print'):
            self.assertEqual(inst.perguntar('Porta', '587'), '587')
            self.assertEqual(inst.perguntar('Servidor'), 'valor')
            self.assertFalse(inst.sim('Continuar?'))
