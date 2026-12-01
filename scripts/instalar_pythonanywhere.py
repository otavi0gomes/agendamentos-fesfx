#!/usr/bin/env python3
"""Assistente de instalação do sistema no PythonAnywhere.

Roda no console Bash do PythonAnywhere, depois que o código já está em ~/agendamentos (por
git clone ou pelo .zip, passo 1 de docs/PUBLICAR_PYTHONANYWHERE.md). Faz perguntas em português
e cuida do resto: ambiente Python, dependências, .env com chave gerada, banco, arquivos
estáticos, administrador, teste de e-mail, aplicação web (pela API do PythonAnywhere), tarefa
diária e, com domínio próprio, o HTTPS. Pode ser rodado de novo: o que já está feito é mantido.

Uso:
    python3 ~/agendamentos/scripts/instalar_pythonanywhere.py
Com domínio próprio, depois que a TI criar o CNAME (docs/DOMINIO_FSFX.md):
    python3 ~/agendamentos/scripts/instalar_pythonanywhere.py --so-https

Só usa a biblioteca padrão do Python, porque roda antes de o ambiente virtual existir.
"""
import argparse
import getpass
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PASTA_PADRAO = Path(__file__).resolve().parent.parent
VENV_PADRAO = Path.home() / '.virtualenvs' / 'agendamentos'
VERSOES_PYTHON = ('3.13', '3.14', '3.12')
HOSTS_API = {'1': 'www.pythonanywhere.com', '2': 'eu.pythonanywhere.com'}
# Onde o PythonAnywhere guarda o arquivo WSGI de cada aplicação web
PASTA_WSGI = '/var/www'
# 21:00 UTC = 18:00 em Brasília: fim da tarde, depois das aulas
HORA_TAREFA_UTC = 21

# Trocados nos testes
entrada = input
segredo = getpass.getpass


# ----------------------------------------------------------------- conversa com quem instala

def titulo(texto):
    print(f'\n=== {texto} ===')


def perguntar(texto, padrao=''):
    sufixo = f' [{padrao}]' if padrao else ''
    while True:
        resposta = entrada(f'{texto}{sufixo}: ').strip()
        if resposta or padrao:
            return resposta or padrao
        print('  Resposta obrigatória.')


def sim(texto, padrao=True):
    opcoes = 'S/n' if padrao else 's/N'
    while True:
        resposta = entrada(f'{texto} ({opcoes}): ').strip().lower()
        if not resposta:
            return padrao
        if resposta in ('s', 'sim', 'y', 'yes'):
            return True
        if resposta in ('n', 'nao', 'não', 'no'):
            return False
        print('  Responda s ou n.')


def escolher(texto, opcoes, padrao='1'):
    print(texto)
    for chave, descricao in opcoes.items():
        print(f'  {chave}) {descricao}')
    while True:
        resposta = entrada(f'Escolha [{padrao}]: ').strip() or padrao
        if resposta in opcoes:
            return resposta
        print(f'  Escolha uma das opções: {", ".join(opcoes)}.')


def pedir_segredo(texto):
    while True:
        valor = segredo(f'{texto} (não aparece ao digitar): ').strip()
        if valor:
            return valor
        print('  Resposta obrigatória.')


# ----------------------------------------------------------------- partes sem efeito colateral

def versao_python(procurar=shutil.which):
    """Primeira versão do Python disponível no servidor, na ordem de preferência."""
    for versao in VERSOES_PYTHON:
        caminho = procurar(f'python{versao}')
        if caminho:
            return versao, caminho
    return None, None


def executavel(venv, nome):
    """Programa dentro do ambiente Python (bin/ no Linux; Scripts/ no Windows, para a simulação)."""
    if os.name == 'nt':
        return venv / 'Scripts' / f'{nome}.exe'
    return venv / 'bin' / nome


def gerar_chave():
    # Só letras, números, - e _: nada que o .env confunda com comentário ou aspas
    return secrets.token_urlsafe(50)


def ler_env(caminho):
    """Lê um .env simples (CHAVE=valor), ignorando comentários."""
    valores = {}
    if not Path(caminho).exists():
        return valores
    for linha in Path(caminho).read_text(encoding='utf-8').splitlines():
        linha = linha.strip()
        if not linha or linha.startswith('#') or '=' not in linha:
            continue
        chave, valor = linha.split('=', 1)
        valores[chave.strip()] = valor.strip().strip('"').strip("'")
    return valores


def montar_env(pasta, dominio, email, admins, backups):
    """Conteúdo do .env de produção. `email` é um dicionário com o provedor e os dados dele."""
    linhas = [
        '# Gerado pelo assistente scripts/instalar_pythonanywhere.py',
        'DJANGO_SETTINGS_MODULE=core.settings.prod',
        f'DJANGO_SECRET_KEY={gerar_chave()}',
        f'ALLOWED_HOSTS={dominio}',
        '',
        'DB_ENGINE=django.db.backends.sqlite3',
        f'DB_NAME={pasta}/db.sqlite3',
        '',
    ]
    provedor = email.get('provedor')
    if provedor == 'smtp':
        linhas += [
            'EMAIL_PROVEDOR=smtp',
            f'EMAIL_HOST={email["host"]}',
            f'EMAIL_PORT={email.get("porta", "587")}',
            'EMAIL_USE_TLS=true',
            f'EMAIL_HOST_USER={email["usuario"]}',
            f'EMAIL_HOST_PASSWORD={email["senha"]}',
            f'DEFAULT_FROM_EMAIL={email["remetente"]}',
        ]
    elif provedor == 'brevo':
        linhas += [
            'EMAIL_PROVEDOR=brevo',
            f'BREVO_API_KEY={email["chave"]}',
            f'DEFAULT_FROM_EMAIL={email["remetente"]}',
        ]
    else:
        linhas += [
            '# E-mail ainda não configurado: ninguém consegue entrar sem o código de acesso.',
            '# Preencha seguindo o passo 2 de docs/PUBLICAR_PYTHONANYWHERE.md.',
            '# EMAIL_PROVEDOR=smtp',
            '# EMAIL_HOST=smtp.gmail.com',
            '# EMAIL_HOST_USER=',
            '# EMAIL_HOST_PASSWORD=',
            '# DEFAULT_FROM_EMAIL=',
        ]
    linhas += [
        '',
        f'SITE_URL=https://{dominio}',
        f'ADMINS={admins}',
        f'BACKUP_PASTA={backups}',
        '',
    ]
    return '\n'.join(linhas)


def nome_wsgi(dominio):
    """Arquivo WSGI que o PythonAnywhere cria para cada aplicação web."""
    return f'{PASTA_WSGI}/{dominio.lower().replace(".", "_")}_wsgi.py'


def conteudo_wsgi(pasta):
    return (
        'import os\n'
        'import sys\n'
        '\n'
        f'caminho = {str(pasta)!r}\n'
        'if caminho not in sys.path:\n'
        '    sys.path.insert(0, caminho)\n'
        '\n'
        "os.environ['DJANGO_SETTINGS_MODULE'] = 'core.settings.prod'\n"
        '\n'
        'from django.core.wsgi import get_wsgi_application\n'
        'application = get_wsgi_application()\n'
    )


def comando_tarefa(pasta, venv):
    return f'cd {pasta} && {venv}/bin/python manage.py tarefas_diarias'


def dominio_proprio(dominio):
    return not dominio.lower().endswith('.pythonanywhere.com')


def aponta_para_pythonanywhere(dominio, resolver=socket.gethostbyname_ex):
    """O DNS do domínio já tem o CNAME para o PythonAnywhere?"""
    try:
        nome, apelidos, _ = resolver(dominio)
    except OSError:
        return False
    return any(n.lower().rstrip('.').endswith('pythonanywhere.com') for n in [nome, *apelidos])


# ----------------------------------------------------------------- API do PythonAnywhere

class ErroApi(Exception):
    pass


class Api:
    """Chamadas à API do PythonAnywhere (https://help.pythonanywhere.com/pages/API/)."""

    def __init__(self, usuario, token, host='www.pythonanywhere.com', abrir=urllib.request.urlopen):
        self.base = f'https://{host}/api/v0/user/{usuario}/'
        self.token = token
        self.abrir = abrir

    def pedir(self, metodo, caminho, dados=None):
        corpo = urllib.parse.urlencode(dados).encode() if dados is not None else None
        pedido = urllib.request.Request(self.base + caminho, data=corpo, method=metodo,
                                        headers={'Authorization': f'Token {self.token}'})
        try:
            # O endereço é sempre https://<host da API>, montado acima
            with self.abrir(pedido, timeout=60) as resposta:  # nosec B310
                texto = resposta.read().decode('utf-8')
        except urllib.error.HTTPError as erro:
            detalhe = erro.read().decode('utf-8', 'replace')[:300]
            if erro.code in (401, 403):
                detalhe = 'token recusado; confira o token em Account → API token. ' + detalhe
            raise ErroApi(f'{metodo} {caminho}: {erro.code} {detalhe}') from erro
        except urllib.error.URLError as erro:
            raise ErroApi(f'{metodo} {caminho}: sem conexão ({erro.reason})') from erro
        return json.loads(texto) if texto.strip() else {}

    def webapps(self):
        return self.pedir('GET', 'webapps/')

    def criar_webapp(self, dominio, versao):
        return self.pedir('POST', 'webapps/', {'domain_name': dominio, 'python_version': 'python' + versao.replace('.', '')})

    def configurar_webapp(self, dominio, **campos):
        dados = {k: str(v).lower() if isinstance(v, bool) else v for k, v in campos.items()}
        return self.pedir('PATCH', f'webapps/{dominio}/', dados)

    def apagar_webapp(self, dominio):
        return self.pedir('DELETE', f'webapps/{dominio}/')

    def estaticos(self, dominio):
        return self.pedir('GET', f'webapps/{dominio}/static_files/')

    def criar_estatico(self, dominio, url, pasta):
        return self.pedir('POST', f'webapps/{dominio}/static_files/', {'url': url, 'path': pasta})

    def ativar_https(self, dominio):
        return self.pedir('POST', f'webapps/{dominio}/ssl/', {'cert_type': 'letsencrypt-auto-renew'})

    def recarregar(self, dominio):
        return self.pedir('POST', f'webapps/{dominio}/reload/')

    def tarefas(self):
        return self.pedir('GET', 'schedule/')

    def criar_tarefa(self, comando, hora, minuto=0):
        return self.pedir('POST', 'schedule/', {
            'command': comando, 'enabled': 'true', 'interval': 'daily',
            'hour': hora, 'minute': minuto, 'description': 'Agendamentos: backup, lembretes e limpeza',
        })


# ----------------------------------------------------------------- etapas

def rodar(comando, pasta=None):
    """Roda um comando mostrando a saída. Devolve True se deu certo."""
    print('  $ ' + ' '.join(str(parte) for parte in comando))
    return subprocess.run([str(parte) for parte in comando], cwd=pasta).returncode == 0  # nosec B603


def etapa_virtualenv(venv):
    titulo('1. Ambiente Python')
    python_venv = executavel(venv, 'python')
    if python_venv.exists():
        saida = subprocess.run([str(python_venv), '--version'], capture_output=True, text=True).stdout.strip()  # nosec B603
        print(f'Já existe: {venv} ({saida}).')
        versao = saida.split()[-1].rsplit('.', 1)[0] if saida else VERSOES_PYTHON[0]
        return versao
    versao, caminho = versao_python()
    if not versao:
        raise SystemExit('Nenhum Python 3.12 ou mais novo no servidor. Troque a imagem em Account → System image e rode de novo.')
    print(f'Criando o ambiente com o Python {versao} em {venv} (leva um minuto).')
    if not rodar([caminho, '-m', 'venv', venv]):
        raise SystemExit('Não foi possível criar o ambiente Python.')
    return versao


def etapa_dependencias(pasta, venv):
    titulo('2. Dependências (leva alguns minutos)')
    pip = [executavel(venv, 'python'), '-m', 'pip']
    rodar([*pip, 'install', '--quiet', '--upgrade', 'pip'])
    if rodar([*pip, 'install', '-r', pasta / 'requirements.txt']):
        return
    # O mysqlclient só serve para MySQL e às vezes não compila; o sistema usa SQLite aqui
    print('A instalação falhou. Tentando de novo sem o mysqlclient (só é usado com MySQL).')
    linhas = (pasta / 'requirements.txt').read_text(encoding='utf-8').splitlines()
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as arquivo:
        arquivo.write('\n'.join(linha for linha in linhas if 'mysqlclient' not in linha.lower()))
    if not rodar([*pip, 'install', '-r', arquivo.name]):
        raise SystemExit('As dependências não foram instaladas. Veja o erro acima.')


def perguntar_email():
    opcao = escolher('Como o sistema vai enviar e-mails (o código de acesso depende disso)?', {
        '1': 'Gmail com senha de app (passo 2 de docs/PUBLICAR_PYTHONANYWHERE.md)',
        '2': 'Outro servidor SMTP (ex.: e-mail da escola)',
        '3': 'Brevo (API)',
        '4': 'Configurar depois',
    })
    if opcao == '1':
        conta = perguntar('Conta Gmail do sistema (ex.: agendamentos.escola@gmail.com)')
        senha = pedir_segredo('Senha de app do Gmail (16 letras)').replace(' ', '')
        return {'provedor': 'smtp', 'host': 'smtp.gmail.com', 'porta': '587', 'usuario': conta, 'senha': senha, 'remetente': conta}
    if opcao == '2':
        host = perguntar('Servidor SMTP (ex.: smtp.office365.com)')
        porta = perguntar('Porta', '587')
        usuario = perguntar('Usuário do SMTP')
        senha = pedir_segredo('Senha do SMTP')
        remetente = perguntar('Remetente (o "De" dos e-mails)', usuario)
        return {'provedor': 'smtp', 'host': host, 'porta': porta, 'usuario': usuario, 'senha': senha, 'remetente': remetente}
    if opcao == '3':
        chave = pedir_segredo('Chave de API do Brevo')
        remetente = perguntar('Remetente verificado no Brevo')
        return {'provedor': 'brevo', 'chave': chave, 'remetente': remetente}
    return {'provedor': None}


def etapa_env(pasta, usuario, host):
    titulo('3. Configurações (.env)')
    arquivo = pasta / '.env'
    if arquivo.exists():
        atual = ler_env(arquivo)
        dominio = (atual.get('ALLOWED_HOSTS', '').split(',')[0] or '').strip()
        print(f'Já existe um .env (endereço: {dominio or "não definido"}).')
        if sim('Manter o .env atual?'):
            if not dominio:
                raise SystemExit('O .env não tem ALLOWED_HOSTS. Corrija ou apague o .env e rode de novo.')
            return dominio
        copia = arquivo.with_name('.env.anterior')
        shutil.copy2(arquivo, copia)
        copia.chmod(0o600)
        print(f'Cópia do .env atual guardada em {copia}.')

    sufixo = 'eu.pythonanywhere.com' if host.startswith('eu.') else 'pythonanywhere.com'
    padrao = f'{usuario}.{sufixo}'
    print(f'Endereço do sistema: {padrao}, ou um domínio próprio (ex.: agendamentos.fsfx.com.br; só em plano pago).')
    dominio = perguntar('Endereço', padrao).lower().removeprefix('https://').removeprefix('http://').strip('/')
    email = perguntar_email()
    admins = perguntar('E-mail de quem recebe os avisos de erro do site (pode deixar vazio)', '-')
    backups = Path.home() / 'backups'
    conteudo = montar_env(pasta, dominio, email, '' if admins == '-' else admins, backups)
    arquivo.write_text(conteudo, encoding='utf-8')
    arquivo.chmod(0o600)
    backups.mkdir(exist_ok=True)
    print(f'.env criado com uma chave secreta nova. Backups diários em {backups}.')
    return dominio


def etapa_banco(pasta, venv):
    titulo('4. Banco de dados e arquivos estáticos')
    python = executavel(venv, 'python')
    for comando in (['migrate'], ['createcachetable'], ['collectstatic', '--noinput']):
        if not rodar([python, 'manage.py', *comando], pasta):
            raise SystemExit(f'O comando "{" ".join(comando)}" falhou. Veja o erro acima, corrija e rode o assistente de novo.')
    if sim('Criar agora o administrador do sistema (use um e-mail real: o código de acesso vai para lá)?'):
        rodar([python, 'manage.py', 'createsuperuser'], pasta)


def etapa_email(pasta, venv):
    titulo('5. Teste de e-mail')
    if not ler_env(pasta / '.env').get('EMAIL_PROVEDOR'):
        print('E-mail não configurado no .env: teste pulado. Sem ele, ninguém consegue entrar.')
        return
    destino = perguntar('Enviar um e-mail de teste para (deixe "-" para pular)', '-')
    if destino == '-':
        return
    rodar([executavel(venv, 'python'), 'manage.py', 'testar_email', destino], pasta)
    if not sim('O e-mail chegou (confira o spam)?'):
        print('Confira os dados de e-mail no .env (passo 2 de docs/PUBLICAR_PYTHONANYWHERE.md) e rode o assistente de novo.')


def pedir_token():
    token = os.environ.get('API_TOKEN', '').strip()
    if token:
        print('Usando o token da API deste console.')
        return token
    print('O assistente usa a API do PythonAnywhere para criar a aplicação web.')
    print('Gere o token em Account → API token ("Create a new API token") e cole aqui.')
    return pedir_segredo('Token da API')


def etapa_web(api, dominio, versao, pasta, venv):
    """Cria ou atualiza a aplicação web. Devolve True se ela foi criada agora."""
    titulo('6. Aplicação web')
    apps = {app['domain_name'].lower(): app for app in api.webapps()}
    nova = dominio not in apps
    if not nova:
        print(f'A aplicação {dominio} já existe: a configuração dela será atualizada.')
    else:
        for outro in apps:
            print(f'A conta já tem a aplicação {outro}. O plano pode não permitir mais uma.')
            print('Apagar a aplicação apaga só a configuração da aba Web; código, banco e .env ficam.')
            if sim(f'Apagar a configuração de {outro} para criar {dominio}?', padrao=False):
                if perguntar(f'Para confirmar, digite {outro}') == outro:
                    api.apagar_webapp(outro)
                    print(f'Configuração de {outro} apagada.')
                else:
                    print('Não confere; nada foi apagado.')
        api.criar_webapp(dominio, versao)
        print(f'Aplicação {dominio} criada (Python {versao}).')

    campos = {'source_directory': pasta, 'working_directory': pasta, 'virtualenv_path': venv}
    if not dominio_proprio(dominio):
        campos['force_https'] = True
    elif nova:
        # Com domínio próprio, forçar HTTPS antes do certificado deixaria o site inacessível.
        # Numa aplicação que já existe, o "Force HTTPS" fica como está (pode já ter certificado).
        campos['force_https'] = False
    api.configurar_webapp(dominio, **campos)
    if not any(e.get('url') == '/static/' for e in api.estaticos(dominio)):
        api.criar_estatico(dominio, '/static/', str(pasta / 'staticfiles'))
    Path(nome_wsgi(dominio)).write_text(conteudo_wsgi(pasta), encoding='utf-8')
    api.recarregar(dominio)
    print(f'Configurada: código, ambiente, arquivos estáticos e {nome_wsgi(dominio)}.')
    return nova


def etapa_tarefa(api, pasta, venv):
    titulo('7. Tarefa diária (backup, lembretes e limpeza)')
    comando = comando_tarefa(pasta, venv)
    try:
        if any(t.get('command') == comando for t in api.tarefas()):
            print('A tarefa diária já existe.')
            return
        api.criar_tarefa(comando, HORA_TAREFA_UTC)
        print(f'Tarefa criada: todo dia às {HORA_TAREFA_UTC}:00 UTC ({HORA_TAREFA_UTC - 3}:00 em Brasília).')
    except ErroApi as erro:
        print(f'Não foi possível criar a tarefa ({erro}).')
        print('Na conta gratuita não há tarefa agendada: veja docs/TAREFA_DIARIA_REMOTA.md.')


def etapa_https(api, dominio, resolver=socket.gethostbyname_ex):
    titulo('8. HTTPS do domínio próprio')
    if not aponta_para_pythonanywhere(dominio, resolver):
        print(f'O endereço {dominio} ainda não aponta para o PythonAnywhere.')
        print('1. Na aba Web, copie o valor do CNAME (webapp-...pythonanywhere.com).')
        print('2. Peça à TI que crie o CNAME (pedido pronto em docs/DOMINIO_FSFX.md, passo 2).')
        print('3. Quando o registro estiver valendo, rode: python3 scripts/instalar_pythonanywhere.py --so-https')
        return False
    api.ativar_https(dominio)
    api.configurar_webapp(dominio, force_https=True)
    api.recarregar(dominio)
    print('Certificado Let\'s Encrypt pedido (renovação automática) e "Force HTTPS" ligado.')
    return True


def conferir_deploy(pasta, venv):
    titulo('Conferência final')
    rodar([executavel(venv, 'python'), 'manage.py', 'check', '--deploy'], pasta)
    print('Avisos W005, W008 e W021 são esperados (veja docs/PUBLICAR_PYTHONANYWHERE.md).')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Assistente de instalação no PythonAnywhere')
    parser.add_argument('--pasta', type=Path, default=PASTA_PADRAO, help='Pasta do projeto')
    parser.add_argument('--venv', type=Path, default=VENV_PADRAO, help='Pasta do ambiente Python')
    parser.add_argument('--so-https', action='store_true', help='Só ativa o HTTPS do domínio próprio (depois do CNAME)')
    args = parser.parse_args(argv)
    pasta, venv = args.pasta.resolve(), args.venv

    if not (pasta / 'manage.py').exists():
        raise SystemExit(f'Não achei o manage.py em {pasta}. Traga o código primeiro (passo 1 do guia).')
    if not Path(PASTA_WSGI).is_dir():
        raise SystemExit('Este assistente roda no console Bash do PythonAnywhere.')

    usuario = os.environ.get('USER') or getpass.getuser()
    print('Assistente de instalação do Sistema de Agendamentos no PythonAnywhere')
    print(f'Usuário: {usuario}   Projeto: {pasta}')
    host = HOSTS_API[escolher('Região da conta:', {'1': 'EUA (www.pythonanywhere.com)', '2': 'Europa (eu.pythonanywhere.com)'})]

    try:
        if args.so_https:
            dominio = (ler_env(pasta / '.env').get('ALLOWED_HOSTS', '').split(',')[0]).strip()
            if not dominio:
                raise SystemExit('Sem ALLOWED_HOSTS no .env: rode o assistente completo primeiro.')
            etapa_https(Api(usuario, pedir_token(), host), dominio)
            return

        versao = etapa_virtualenv(venv)
        etapa_dependencias(pasta, venv)
        dominio = etapa_env(pasta, usuario, host)
        etapa_banco(pasta, venv)
        etapa_email(pasta, venv)
        api = Api(usuario, pedir_token(), host)
        nova = etapa_web(api, dominio, versao, pasta, venv)
        etapa_tarefa(api, pasta, venv)
        no_ar = True
        if dominio_proprio(dominio):
            if nova:
                no_ar = etapa_https(api, dominio)
            else:
                # Pedir o certificado a cada execução esbarraria no limite semanal do Let's Encrypt
                print('\nHTTPS: mantido como está. Se ainda não foi ativado, rode o assistente com --so-https.')
        conferir_deploy(pasta, venv)
    except ErroApi as erro:
        raise SystemExit(f'\nA API do PythonAnywhere recusou um pedido: {erro}\n'
                         'Corrija e rode o assistente de novo; o que já foi feito é mantido.') from erro
    except (KeyboardInterrupt, EOFError):
        raise SystemExit('\nInterrompido. Rode de novo quando quiser; o que já foi feito é mantido.') from None

    titulo('Pronto')
    if no_ar:
        print(f'Abra https://{dominio} e entre com o administrador e o código que chegar por e-mail.')
    else:
        print(f'O sistema já está configurado. O endereço https://{dominio} funciona depois do CNAME e do --so-https.')
    print('Se aparecer uma página de erro, veja o "Error log" na aba Web.')
    print('Depois de entrar: Configurações → Regras, Dias sem aula e Turmas e segmentos.')


if __name__ == '__main__':
    sys.exit(main())
