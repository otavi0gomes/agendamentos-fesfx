"""Ligar os computadores antes da aula (Wake-on-LAN).

O "pacote mágico" é um sinal pela rede local: 6 bytes FF e o endereço MAC repetido 16 vezes.
Só chega a quem está na mesma rede, por isso, com o site publicado fora da escola, quem manda
é o programa scripts/ligar_computadores.py rodando num computador da escola (ele pergunta ao
site, pela API, o que ligar). Com o servidor dentro da escola, o comando
"python manage.py ligar_computadores" manda direto.
"""
import re
import socket
from datetime import datetime, timedelta

from django.utils import timezone

_MAC = re.compile(r'([0-9A-Fa-f]{2})[:\-.]?([0-9A-Fa-f]{2})[:\-.]?([0-9A-Fa-f]{2})[:\-.]?'
                  r'([0-9A-Fa-f]{2})[:\-.]?([0-9A-Fa-f]{2})[:\-.]?([0-9A-Fa-f]{2})')


def macs_do_texto(texto):
    """Os MACs de um texto (um por linha, com ou sem nome antes), sem repetidos"""
    vistos = []
    for linha in (texto or '').splitlines():
        achado = _MAC.search(linha.split('#', 1)[0])
        if achado:
            mac = ':'.join(achado.groups()).upper()
            if mac not in vistos:
                vistos.append(mac)
    return vistos


def linhas_invalidas(texto):
    """Linhas preenchidas sem um MAC reconhecível (para o formulário avisar)"""
    return [l.strip() for l in (texto or '').splitlines()
            if l.strip() and not l.strip().startswith('#') and not _MAC.search(l)]


def pacote_magico(mac):
    bruto = bytes.fromhex(mac.replace(':', ''))
    return b'\xff' * 6 + bruto * 16


def enviar(macs, broadcast='255.255.255.255', porta=9):
    """Manda o pacote mágico a cada MAC. Devolve quantos foram enviados."""
    enviados = 0
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for mac in macs:
            s.sendto(pacote_magico(mac), (broadcast, porta))
            enviados += 1
    return enviados


def para_ligar(agora=None):
    """Os ambientes com aula reservada começando nos próximos minutos (Configurações → Regras).

    Devolve [{'ambiente', 'nome', 'inicio', 'macs'}], um por ambiente e horário. Vazio se a função
    estiver desligada.
    """
    from ..config import regras
    from ..models import Agendamento
    config = regras()
    if not config.ligar_computadores:
        return []
    agora = timezone.localtime(agora) if agora else timezone.localtime()
    limite = agora + timedelta(minutes=config.minutos_ligar_antes)
    reservas = (Agendamento.objects.filter(data__in={agora.date(), limite.date()}, ambiente__ativo=True)
                .exclude(ambiente__computadores='').select_related('ambiente', 'horario')
                .order_by('data', 'horario__inicio'))
    resultado, vistos = [], set()
    for reserva in reservas:
        inicio = timezone.make_aware(datetime.combine(reserva.data, reserva.horario.inicio))
        chave = (reserva.ambiente_id, inicio)
        if not (agora < inicio <= limite) or chave in vistos:
            continue
        vistos.add(chave)
        macs = reserva.ambiente.lista_macs()
        if macs:
            resultado.append({'ambiente': reserva.ambiente.codigo, 'nome': reserva.ambiente.nome,
                              'inicio': f'{inicio:%H:%M}', 'macs': macs})
    return resultado
