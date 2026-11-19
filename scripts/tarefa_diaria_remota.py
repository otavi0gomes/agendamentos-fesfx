r"""Programa para um computador da escola: pede ao site que rode a tarefa diária.

Na conta gratuita do PythonAnywhere não há tarefa agendada. Este programa chama o endereço
/api/tarefas-diarias/ do site (protegido pela chave TAREFAS_CHAVE do .env), e o site faz o
backup, a cópia por e-mail, os lembretes, o resumo de domingo e a limpeza. O agendamento fica no
computador da escola (Agendador de Tarefas do Windows). Não precisa do Django: só do Python 3.

Uso:
    python tarefa_diaria_remota.py --site https://seusite.pythonanywhere.com
A chave vem da variável TAREFAS_CHAVE ou do arquivo --arquivo-chave (padrão:
%USERPROFILE%\.agendamentos-tarefas-chave, uma linha só). Cada execução fica anotada em --log.

Passo a passo em docs/TAREFA_DIARIA_REMOTA.md.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

PADRAO_CHAVE = Path.home() / '.agendamentos-tarefas-chave'
PADRAO_LOG = Path.home() / 'agendamentos-tarefa-diaria.log'


def ler_chave(arquivo):
    chave = os.environ.get('TAREFAS_CHAVE', '').strip()
    if not chave and arquivo.exists():
        chave = arquivo.read_text(encoding='utf-8').strip()
    if not chave:
        raise SystemExit(f'Sem a chave: defina TAREFAS_CHAVE ou crie o arquivo {arquivo}.')
    return chave


def pedir(site, chave, tentativas=3):
    # Só endereços web: evita abrir arquivos locais (file://) por engano na configuração
    if not site.lower().startswith(('https://', 'http://')):
        raise SystemExit(f'Endereço do site inválido: {site}. Use https://...')
    pedido = urllib.request.Request(site.rstrip('/') + '/api/tarefas-diarias/', data=b'', method='POST',
                                    headers={'Authorization': f'Bearer {chave}', 'User-Agent': 'tarefa-diaria-remota'})
    for tentativa in range(1, tentativas + 1):
        try:
            # O esquema (http/https) foi conferido acima
            with urllib.request.urlopen(pedido, timeout=240) as resposta:  # nosec B310
                return resposta.status, json.load(resposta)
        except urllib.error.HTTPError as erro:
            try:
                corpo = json.load(erro)
            except ValueError:
                corpo = {'erro': f'HTTP {erro.code}'}
            return erro.code, corpo
        except (urllib.error.URLError, OSError) as erro:
            if tentativa == tentativas:
                return 0, {'erro': f'Sem conexão com o site: {erro}'}
            time.sleep(60 * tentativa)  # internet da escola caiu: tenta de novo em 1 e 2 minutos


def main():
    parser = argparse.ArgumentParser(description='Pede ao site que rode a tarefa diária (backup, lembretes e limpeza)')
    parser.add_argument('--site', required=True, help='Endereço do sistema, ex.: https://escola.pythonanywhere.com')
    parser.add_argument('--arquivo-chave', type=Path, default=PADRAO_CHAVE)
    parser.add_argument('--log', type=Path, default=PADRAO_LOG)
    args = parser.parse_args()

    status, dados = pedir(args.site, ler_chave(args.arquivo_chave))
    explicacao = {403: 'chave errada', 404: 'TAREFAS_CHAVE não configurada no site', 409: 'já rodou hoje'}
    if status == 200:
        linhas = ['OK'] + dados.get('saida', [])
    elif status == 409:
        linhas = [f'Nada a fazer: {dados.get("erro", "a tarefa de hoje já rodou.")}']
    else:
        linhas = [f'FALHOU ({explicacao.get(status, status)}): {dados.get("erro", "")}'] + dados.get('saida', [])
    texto = '\n'.join(f'{time.strftime("%Y-%m-%d %H:%M")} {linha}' for linha in linhas)
    print(texto)
    with args.log.open('a', encoding='utf-8') as log:
        log.write(texto + '\n')
    # "Já rodou hoje" não é erro: o Agendador do Windows pode ter repetido a chamada
    sys.exit(0 if status in (200, 409) else 1)


if __name__ == '__main__':
    main()
