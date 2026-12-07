"""Atualiza o sistema publicado no PythonAnywhere com um comando só (no console Bash do servidor).

    cd ~/agendamentos && workon agendamentos
    python scripts/atualizar_servidor.py ~/agendamentos-v0.89.4-alfa.zip     (pacote .zip enviado pela aba Files)
    python scripts/atualizar_servidor.py --git v0.89.4-alfa                  (ou direto do GitHub, pela tag)
    python scripts/atualizar_servidor.py ~/pacote.zip --simular              (só mostra o que faria)

Na ordem, e parando no primeiro erro:
1. confere o .env e as configurações de produção;
2. faz o backup do banco (backup_banco) e confere se ele volta inteiro (testar_backup);
3. põe o código novo por cima (o .env, o banco e os backups não estão no pacote e ficam onde estão);
4. instala as dependências (sem o mysqlclient, que o SQLite do servidor não usa);
5. migrate, createcachetable e collectstatic;
6. recarrega o site pela API do PythonAnywhere (o mesmo do botão "Reload" da aba Web; o console já traz o token
   em API_TOKEN). Sem o token, toca o arquivo WSGI em /var/www;
7. abre /saude/ do site e confere se ele responde **com a versão nova** (o toque no WSGI às vezes não recarrega:
   em 07/12/2026 o site ficou na 0.89.14 depois de "publicar" a 0.89.15). Se continuar na antiga, recarrega de
   novo; se nem assim, para e pede o Reload da aba Web.
Se algo der errado depois do backup, o script mostra como voltar ao estado anterior.
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

PROJETO = Path(__file__).resolve().parent.parent


class Falha(Exception):
    pass


class Atualizacao:
    def __init__(self, simular=False, saida=print):
        self.simular = simular
        self.saida = saida
        self.backup = None

    def passo(self, texto):
        self.saida(f'\n== {texto}')

    def rodar(self, *comando, cwd=PROJETO):
        self.saida('> ' + ' '.join(shlex.quote(str(c)) for c in comando))
        if self.simular:
            return ''
        resultado = subprocess.run([str(c) for c in comando], cwd=cwd, capture_output=True, text=True)
        if resultado.stdout.strip():
            self.saida(resultado.stdout.strip())
        if resultado.returncode != 0:
            raise Falha(resultado.stderr.strip() or f'O comando terminou com erro ({resultado.returncode}).')
        return resultado.stdout

    def manage(self, *argumentos):
        return self.rodar(sys.executable, 'manage.py', *argumentos)

    # ----- Passos -----

    def conferir_ambiente(self):
        self.passo('1. Conferindo o .env e as configurações')
        if not (PROJETO / '.env').exists():
            raise Falha(f'Não achei o .env em {PROJETO}. Este script roda na pasta do sistema, no servidor.')
        if os.environ.get('DJANGO_SETTINGS_MODULE', 'core.settings.prod') != 'core.settings.prod' \
                and 'DJANGO_SETTINGS_MODULE=core.settings.prod' not in (PROJETO / '.env').read_text(encoding='utf-8'):
            self.saida('Atenção: o .env não diz DJANGO_SETTINGS_MODULE=core.settings.prod.')

    def fazer_backup(self):
        self.passo('2. Backup do banco e teste do backup')
        saida = self.manage('backup_banco')
        for linha in (saida or '').splitlines():
            if 'Backup criado:' in linha:
                self.backup = linha.split('Backup criado:', 1)[1].strip()
        self.manage('testar_backup', *([self.backup] if self.backup else []))

    def trazer_codigo(self, pacote=None, tag=None):
        self.passo('3. Código novo')
        if tag:
            self.rodar('git', 'fetch', '--tags', 'origin')
            self.rodar('git', 'checkout', '--force', tag)
            return
        pacote = Path(pacote).expanduser()
        if not pacote.exists():
            raise Falha(f'Pacote não encontrado: {pacote}')
        self.saida(f'> descompactar {pacote} por cima de {PROJETO.parent}/agendamentos')
        if self.simular:
            return
        with zipfile.ZipFile(pacote) as arquivo:
            nomes = arquivo.namelist()
            if not nomes or not all(n.startswith('agendamentos/') for n in nomes):
                raise Falha('O pacote não tem a pasta agendamentos/ (use o .zip gerado pelo scripts/entregar.py).')
            arquivo.extractall(PROJETO.parent)

    def instalar_dependencias(self):
        self.passo('4. Dependências')
        requisitos = (PROJETO / 'requirements.txt').read_text(encoding='utf-8').splitlines()
        sem_mysql = PROJETO / '.requirements-servidor.txt'
        if not self.simular:
            sem_mysql.write_text('\n'.join(r for r in requisitos if not r.lower().startswith('mysqlclient')) + '\n',
                                 encoding='utf-8')
        try:
            self.rodar(sys.executable, '-m', 'pip', 'install', '-q', '-r', sem_mysql.name)
        finally:
            if not self.simular and sem_mysql.exists():
                sem_mysql.unlink()

    def preparar_banco_e_arquivos(self):
        self.passo('5. Banco e arquivos estáticos')
        self.manage('migrate', '--noinput')
        self.manage('createcachetable')
        self.manage('collectstatic', '--noinput')

    def recarregar(self, wsgi=None, endereco=''):
        self.passo('6. Recarregando o site')
        self._recarregar(wsgi, endereco)

    def _recarregar(self, wsgi=None, endereco=''):
        if self._recarregar_pela_api(endereco):
            return
        arquivo = Path(wsgi) if wsgi else next(iter(sorted(Path('/var/www').glob('*_wsgi.py'))), None)
        if arquivo is None:
            self.saida('Não achei o arquivo WSGI em /var/www: clique em Reload na aba Web.')
            return
        self.saida(f'> tocar {arquivo}')
        if not self.simular:
            arquivo.touch()

    def _recarregar_pela_api(self, endereco):
        """O "Reload" da aba Web pela API; devolve False quando não dá (sem token, sem endereço ou erro)"""
        token = os.environ.get('API_TOKEN', '').strip()
        usuario = os.environ.get('USER', '').strip()
        dominio = urllib.parse.urlparse(endereco).hostname if endereco else ''
        if not (token and usuario and dominio):
            return False
        host = os.environ.get('PYTHONANYWHERE_SITE', '').strip() or 'www.pythonanywhere.com'
        self.saida(f'> recarregar {dominio} pela API do PythonAnywhere')
        if self.simular:
            return True
        pedido = urllib.request.Request(f'https://{host}/api/v0/user/{usuario}/webapps/{dominio}/reload/',
                                        data=b'', method='POST', headers={'Authorization': f'Token {token}'})
        try:
            # O endereço é sempre https://<host da API do PythonAnywhere>, montado acima
            with urllib.request.urlopen(pedido, timeout=120):  # nosec B310
                return True
        except Exception as erro:  # noqa: BLE001 - sem a API, ainda dá para tocar o WSGI
            self.saida(f'A API não recarregou ({erro}); vou tocar o arquivo WSGI.')
            return False

    def conferir_site(self, endereco, esperada='', recarregar_de_novo=None, tentativas=12, espera=5):
        self.passo('7. Conferindo se o site voltou, na versão nova')
        if not endereco:
            self.saida('Sem SITE_URL no .env: abra o site e confira.')
            return
        url = endereco.rstrip('/') + '/saude/'
        self.saida(f'> abrir {url}' + (f' (esperando a versão {esperada})' if esperada else ''))
        if self.simular:
            return
        rodando = None
        for tentativa in range(tentativas):
            try:
                with urllib.request.urlopen(url, timeout=15) as resposta:  # nosec B310 - o endereço do próprio site
                    if resposta.status == 200:
                        rodando = json.loads(resposta.read().decode('utf-8') or '{}').get('versao', '')
                        if not esperada or rodando == esperada:
                            self.saida(f'Site no ar, na versão {rodando or esperada or "publicada"}.')
                            return
            except Exception:  # noqa: BLE001 - o site pode demorar alguns segundos para voltar
                pass
            # Na metade das tentativas, ainda na versão antiga: recarrega mais uma vez
            if rodando is not None and recarregar_de_novo and tentativa == tentativas // 2:
                self.saida(f'O site ainda está na versão {rodando or "anterior"}: recarregando de novo.')
                recarregar_de_novo()
            time.sleep(espera)
        if rodando is not None:
            raise Falha(f'O site responde, mas ainda na versão {rodando or "anterior"} (esperada {esperada}): '
                        'o recarregamento não pegou. Clique em "Reload" na aba Web e abra '
                        f'{url} para conferir a versão.')
        raise Falha(f'{url} não respondeu. Veja o "error log" na aba Web.')

    def como_voltar(self):
        if not self.backup:
            return ''
        return (f'\nPara voltar ao estado anterior:\n  cp {self.backup} {PROJETO}/db.sqlite3\n'
                '  (e descompacte o pacote da versão anterior ou "git checkout" da tag anterior), depois Reload.')


def versao_do_codigo():
    """A versão do código que acabou de ser posto: VERSAO em core/settings/base.py ('' se não achar)"""
    try:
        texto = (PROJETO / 'core' / 'settings' / 'base.py').read_text(encoding='utf-8')
    except OSError:
        return ''
    achado = re.search(r"^VERSAO = '([^']+)'", texto, re.M)
    return achado.group(1) if achado else ''


def site_do_env():
    env = PROJETO / '.env'
    if not env.exists():
        return ''
    for linha in env.read_text(encoding='utf-8').splitlines():
        if linha.strip().startswith('SITE_URL='):
            return linha.split('=', 1)[1].strip()
    return ''


def main(argumentos=None, saida=print):
    parser = argparse.ArgumentParser(description='Atualiza o sistema publicado no PythonAnywhere')
    parser.add_argument('pacote', nargs='?', help='O .zip da versão (gerado pelo scripts/entregar.py)')
    parser.add_argument('--git', metavar='TAG', help='Em vez do .zip, usa o GitHub (ex.: v0.89.4-alfa)')
    parser.add_argument('--wsgi', help='Caminho do arquivo WSGI (padrão: o de /var/www)')
    parser.add_argument('--simular', action='store_true', help='Só mostra o que faria, sem mudar nada')
    args = parser.parse_args(argumentos)
    if not args.pacote and not args.git:
        parser.error('Informe o pacote .zip ou --git TAG.')

    atualizacao = Atualizacao(simular=args.simular, saida=saida)
    try:
        atualizacao.conferir_ambiente()
        atualizacao.fazer_backup()
        atualizacao.trazer_codigo(args.pacote, args.git)
        atualizacao.instalar_dependencias()
        atualizacao.preparar_banco_e_arquivos()
        endereco = site_do_env()
        atualizacao.recarregar(args.wsgi, endereco)
        atualizacao.conferir_site(endereco, versao_do_codigo(),
                                  recarregar_de_novo=lambda: atualizacao._recarregar(args.wsgi, endereco))
    except Falha as erro:
        saida(f'\nPAROU: {erro}{atualizacao.como_voltar()}')
        return 1
    saida('\nPronto: sistema atualizado.' + (' (simulação: nada foi mudado)' if args.simular else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
