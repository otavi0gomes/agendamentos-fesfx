"""Convite de calendário (.ics): o professor adiciona a reserva ao Google Agenda, Outlook ou celular.

Formato iCalendar (RFC 5545), escrito à mão: são poucas linhas e não precisa de biblioteca.
"""
from datetime import datetime, timezone as tz

from django.utils import timezone

TIPO = 'text/calendar; charset=utf-8'


def _utc(data, hora):
    return timezone.make_aware(datetime.combine(data, hora)).astimezone(tz.utc).strftime('%Y%m%dT%H%M%SZ')


def _texto(valor):
    return (str(valor).replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')
            .replace('\r\n', '\\n').replace('\n', '\\n'))


def _dobrar(linha):
    """Linhas com mais de 75 caracteres continuam na seguinte, começando com espaço"""
    partes = [linha[:75]]
    linha = linha[75:]
    while linha:
        partes.append(' ' + linha[:74])
        linha = linha[74:]
    return '\r\n'.join(partes)


def gerar_ics(agendamentos, nome=None):
    """nome: título do calendário quando ele é assinado (o Google Agenda e o Outlook mostram)"""
    agora = timezone.now().strftime('%Y%m%dT%H%M%SZ')
    linhas = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//FESFX//Sistema de Agendamentos//PT-BR',
              'CALSCALE:GREGORIAN', 'METHOD:PUBLISH']
    if nome:
        # Pede para os aplicativos buscarem de novo a cada hora
        linhas += [f'X-WR-CALNAME:{_texto(nome)}', 'X-WR-TIMEZONE:America/Sao_Paulo',
                   'REFRESH-INTERVAL;VALUE=DURATION:PT1H', 'X-PUBLISHED-TTL:PT1H']
    for a in agendamentos:
        linhas += [
            'BEGIN:VEVENT',
            f'UID:reserva-{a.pk}@agendamentos-csfx',
            f'DTSTAMP:{agora}',
            f'DTSTART:{_utc(a.data, a.horario.inicio)}',
            f'DTEND:{_utc(a.data, a.horario.fim)}',
            f'SUMMARY:{_texto(a.aula)} ({_texto(a.ambiente.nome)})',
            f'LOCATION:{_texto(a.ambiente.nome)}',
            f'DESCRIPTION:{_texto(f"Turma {a.turma} · Professor(a) {a.professor}" + (f" · Observação: {a.observacao}" if a.observacao else ""))}',
            'END:VEVENT',
        ]
    linhas.append('END:VCALENDAR')
    return '\r\n'.join(_dobrar(linha) for linha in linhas) + '\r\n'


def anexo(agendamentos, nome='reserva.ics'):
    """No formato dos anexos de envio.enviar_agora"""
    return (nome, gerar_ics(agendamentos), 'text/calendar')
