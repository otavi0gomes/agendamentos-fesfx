"""Programa para um computador da escola: liga os computadores antes das aulas reservadas.

Pergunta ao site o que ligar (endereço /api/computadores-para-ligar/) e manda o sinal de
ligar (Wake-on-LAN) pela rede da escola. Não precisa do Django nem de biblioteca nenhuma:
só do Python 3.

Uso (a chave é a WOL_CHAVE do .env do site):
    set WOL_CHAVE=...                               (Windows; no Linux: export WOL_CHAVE=...)
    python ligar_computadores.py --site https://seusite.pythonanywhere.com
    python ligar_computadores.py --site ... --repetir 5     (fica rodando, a cada 5 minutos)
    python ligar_computadores.py --testar 00:1A:2B:3C:4D:5E (liga um computador agora, para testar)

Passo a passo em docs/LIGAR_COMPUTADORES.md.
"""
import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request


def pacote_magico(mac):
    limpo = ''.join(c for c in mac if c.isalnum())
    if len(limpo) != 12:
        raise ValueError(f'endereço MAC inválido: {mac}')
    return b'\xff' * 6 + bytes.fromhex(limpo) * 16


def enviar(macs, broadcast, porta):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for mac in macs:
            s.sendto(pacote_magico(mac), (broadcast, porta))


def perguntar(site, chave):
    # Só endereços web: evita abrir arquivos locais (file://) por engano na configuração
    if not site.lower().startswith(('https://', 'http://')):
        raise SystemExit(f'Endereço do site inválido: {site}. Use https://...')
    pedido = urllib.request.Request(site.rstrip('/') + '/api/computadores-para-ligar/',
                                    headers={'Authorization': f'Bearer {chave}'})
    # O esquema (http/https) foi conferido acima
    with urllib.request.urlopen(pedido, timeout=20) as resposta:  # nosec B310
        return json.load(resposta)


def rodada(args, chave):
    try:
        dados = perguntar(args.site, chave)
    except urllib.error.HTTPError as erro:
        motivo = 'chave errada' if erro.code == 403 else 'WOL_CHAVE não configurada no site' if erro.code == 404 else erro
        print(f'O site recusou: {motivo}', file=sys.stderr)
        return
    except (urllib.error.URLError, OSError) as erro:
        print(f'Sem conexão com o site: {erro}', file=sys.stderr)
        return
    if not dados.get('ligado'):
        print('Desligado no site (Configurações → Regras).')
        return
    for item in dados.get('ligar', []):
        enviar(item['macs'], args.broadcast, args.porta)
        print(f"{time.strftime('%H:%M')} Sinal enviado a {len(item['macs'])} computador(es) do {item['nome']} "
              f"(aula às {item['inicio']}).")


def main():
    parser = argparse.ArgumentParser(description='Liga os computadores antes das aulas reservadas (Wake-on-LAN)')
    parser.add_argument('--site', help='Endereço do sistema, ex.: https://escola.pythonanywhere.com')
    parser.add_argument('--broadcast', default='255.255.255.255', help='Broadcast da rede (ex.: 192.168.0.255)')
    parser.add_argument('--porta', type=int, default=9)
    parser.add_argument('--repetir', type=int, metavar='MINUTOS', help='Fica rodando e pergunta a cada N minutos')
    parser.add_argument('--testar', metavar='MAC', help='Só manda o sinal para este computador e sai')
    args = parser.parse_args()

    if args.testar:
        enviar([args.testar], args.broadcast, args.porta)
        print(f'Sinal enviado a {args.testar}.')
        return
    chave = os.environ.get('WOL_CHAVE', '')
    if not args.site or not chave:
        parser.error('informe --site e a variável de ambiente WOL_CHAVE')
    while True:
        rodada(args, chave)
        if not args.repetir:
            break
        time.sleep(args.repetir * 60)


if __name__ == '__main__':
    main()
