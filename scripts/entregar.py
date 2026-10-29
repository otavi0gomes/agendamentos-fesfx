"""Entrega de uma versão, num comando só.

Uso (na pasta do projeto, com o ambiente virtual ativo):

    python scripts/entregar.py 0.54.0-alfa "Resumo da versão"
    python scripts/entregar.py 0.54.0-alfa -F mensagem.txt     (mensagem de várias linhas, lida do arquivo)

Antes, escreva no CHANGELOG.md a seção "## [0.54.0-alfa] - AAAA-MM-DD". O script:
1. confere que a seção existe e que a versão ainda não tem tag;
2. troca VERSAO em core/settings/base.py e o nome do pacote no guia de publicação;
3. roda todos os testes (para tudo se algum falhar);
4. faz o commit com tudo o que mudou, cria a tag e gera publicar/agendamentos-vX.Y.Z.zip;
5. envia o commit e a tag para o GitHub (--sem-push para não enviar).
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / 'core' / 'settings' / 'base.py'
CHANGELOG = RAIZ / 'CHANGELOG.md'
GUIA = RAIZ / 'docs' / 'PUBLICAR_PYTHONANYWHERE.md'


def rodar(*comando, **opcoes):
    print('>', ' '.join(c.splitlines()[0] for c in comando))
    return subprocess.run(comando, cwd=RAIZ, check=True, **opcoes)


def trocar(arquivo, padrao, novo):
    texto = arquivo.read_text(encoding='utf-8')
    texto_novo, trocas = re.subn(padrao, novo, texto)
    if not trocas:
        sys.exit(f'Não achei "{padrao}" em {arquivo.name}.')
    arquivo.write_text(texto_novo, encoding='utf-8', newline='\n')


def main():
    parser = argparse.ArgumentParser(description='Entrega uma versão do sistema')
    parser.add_argument('versao', help='Ex.: 0.54.0-alfa')
    parser.add_argument('mensagem', nargs='?', help='Resumo do commit e da tag')
    parser.add_argument('-F', '--arquivo', help='Lê a mensagem do commit deste arquivo (a 1ª linha vai na tag)')
    parser.add_argument('--sem-push', action='store_true', help='Não envia para o GitHub')
    args = parser.parse_args()
    if args.arquivo:
        args.mensagem = Path(args.arquivo).read_text(encoding='utf-8').strip()
    if not args.mensagem:
        sys.exit('Informe a mensagem (entre aspas) ou o arquivo com -F.')
    resumo = args.mensagem.splitlines()[0]

    versao = args.versao.lstrip('v')
    if not re.fullmatch(r'\d+\.\d+\.\d+(-alfa)?', versao):
        sys.exit('A versão precisa ser no formato MAIOR.MENOR.CORREÇÃO, com -alfa enquanto o sistema estiver em teste, ex.: 0.54.0-alfa')
    if f'## [{versao}]' not in CHANGELOG.read_text(encoding='utf-8'):
        sys.exit(f'Escreva primeiro no CHANGELOG.md a seção "## [{versao}] - AAAA-MM-DD".')
    tags = subprocess.run(['git', 'tag', '--list', f'v{versao}'], cwd=RAIZ, capture_output=True, text=True).stdout
    if tags.strip():
        sys.exit(f'A tag v{versao} já existe.')

    trocar(CONFIG, r"VERSAO = '[^']+'", f"VERSAO = '{versao}'")
    trocar(GUIA, r'agendamentos-v\d+\.\d+\.\d+(?:-alfa)?\.zip', f'agendamentos-v{versao}.zip')

    rodar(sys.executable, 'manage.py', 'test', 'agendamentos', '--settings=core.settings.test')

    rodar('git', 'add', '-A')
    rodar('git', 'commit', '-m', args.mensagem)
    rodar('git', 'tag', '-a', f'v{versao}', '-m', f'v{versao}: {resumo}')
    (RAIZ / 'publicar').mkdir(exist_ok=True)
    rodar('git', 'archive', '--format=zip', '--prefix=agendamentos/',
          '-o', f'publicar/agendamentos-v{versao}.zip', f'v{versao}')
    if not args.sem_push:
        rodar('git', 'push', 'origin', 'HEAD')
        rodar('git', 'push', 'origin', f'v{versao}')
    print(f'\nPronto: versão {versao}. Pacote em publicar/agendamentos-v{versao}.zip')


if __name__ == '__main__':
    main()
