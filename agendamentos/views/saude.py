"""/saude/: diz, sem login, se o site e o banco estão no ar (para um monitor avisar quando cair).

Não mostra nada de reservas nem de contas: só a situação, o banco e há quantas horas foi o último backup.
"""

import os
import time
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.cache import never_cache

# Mais que isso sem backup: a tarefa diária provavelmente parou
HORAS_SEM_BACKUP = 36


def _horas_desde_o_ultimo_backup():
    pasta = Path(os.environ.get('BACKUP_PASTA') or settings.BASE_DIR / 'backups')
    try:
        arquivos = [a for a in pasta.glob('agendamentos-*') if a.is_file()]
    except OSError:
        return None
    if not arquivos:
        return None
    ultimo = max(a.stat().st_mtime for a in arquivos)
    return round((time.time() - ultimo) / 3600, 1)


@never_cache
def saude(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        banco = 'ok'
    except Exception:  # noqa: BLE001 - qualquer falha do banco vira "fora"
        banco = 'fora'
    horas = _horas_desde_o_ultimo_backup()
    if horas is None:
        backup = 'nenhum'
    else:
        backup = 'ok' if horas <= HORAS_SEM_BACKUP else 'atrasado'
    return JsonResponse({
        'situacao': 'ok' if banco == 'ok' else 'fora',
        'banco': banco,
        'backup': backup,
        'horas_desde_o_backup': horas,
    }, status=200 if banco == 'ok' else 503)
