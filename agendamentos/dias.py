"""Dias em que a escola está fechada.

Dois tipos: dias da semana fixos (DIAS_FECHADOS; padrão: domingo) e datas
cadastradas pelo administrador em "Dias sem aula" (feriados, recessos, férias).
"""

from datetime import timedelta

from django.conf import settings

NOMES_DIAS = ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo']
NOMES_DIAS_PLURAL = ['segundas-feiras', 'terças-feiras', 'quartas-feiras', 'quintas-feiras', 'sextas-feiras', 'sábados', 'domingos']


def dias_sem_aula(inicio, fim=None):
    """{data: descrição} das datas cadastradas a partir de inicio (até fim, se informado)"""
    from .models import DiaSemAula
    datas = DiaSemAula.objects.filter(data__gte=inicio)
    if fim:
        datas = datas.filter(data__lte=fim)
    return dict(datas.values_list('data', 'descricao'))


def motivo_fechado(data, cadastrados=None):
    """Por que a escola está fechada nessa data, ou None se ela abre.

    cadastrados: resultado de dias_sem_aula(), para verificar muitas datas com uma consulta só.
    """
    if data.weekday() in settings.DIAS_FECHADOS:
        return f'A escola está fechada aos {NOMES_DIAS_PLURAL[data.weekday()]}.'
    if cadastrados is None:
        cadastrados = dias_sem_aula(data, data)
    if data in cadastrados:
        return f'Não há aula em {data:%d/%m/%Y}: {cadastrados[data]}.'
    return None


def esta_fechado(data, cadastrados=None):
    return motivo_fechado(data, cadastrados) is not None


def proximo_dia_aberto(data):
    """A própria data, ou o primeiro dia seguinte em que a escola abre"""
    cadastrados = dias_sem_aula(data, data + timedelta(days=90))
    for _ in range(90):
        if not esta_fechado(data, cadastrados):
            return data
        data += timedelta(days=1)
    return data


def horario_passou(horario, agora):
    """Hoje, o horário não aceita mais reserva? (no início ou no fim, conforme HORARIO_BLOQUEIA_AO_INICIAR)"""
    limite = horario.inicio if settings.HORARIO_BLOQUEIA_AO_INICIAR else horario.fim
    return limite <= agora


def dias_fechados_js():
    """Os dias da semana fechados na numeração do JavaScript (0 = domingo)"""
    return sorted((dia + 1) % 7 for dia in settings.DIAS_FECHADOS)
