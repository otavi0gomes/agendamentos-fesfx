"""Dias em que a escola está fechada.

Dois tipos: dias da semana fixos (tela Configurações; padrão: domingo) e datas
cadastradas pelo administrador em "Dias sem aula" (feriados, recessos, férias).
"""

from datetime import date, datetime, timedelta

from .config import regras

NOMES_DIAS = ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo']
NOMES_DIAS_PLURAL = ['segundas-feiras', 'terças-feiras', 'quartas-feiras', 'quintas-feiras', 'sextas-feiras', 'sábados', 'domingos']


def dias_sem_aula(inicio, fim=None):
    """{data: descrição} das datas cadastradas a partir de inicio (até fim, se informado)"""
    from .models import DiaSemAula
    datas = DiaSemAula.objects.filter(data__gte=inicio, ambiente__isnull=True)
    if fim:
        datas = datas.filter(data__lte=fim)
    return dict(datas.values_list('data', 'descricao'))


def ambientes_bloqueados(inicio, fim=None, ambiente=None):
    """{(data, ambiente_id): descrição} dos dias em que só um ambiente fica fechado (ex.: manutenção)"""
    from .models import DiaSemAula
    datas = DiaSemAula.objects.filter(data__gte=inicio, data__lte=fim or inicio, ambiente__isnull=False)
    if ambiente is not None:
        datas = datas.filter(ambiente=ambiente)
    return {(data, amb): texto for data, amb, texto in datas.values_list('data', 'ambiente_id', 'descricao')}


def motivo_ambiente_bloqueado(data, ambiente):
    """Por que esse ambiente não abre nessa data (manutenção, evento...), ou None"""
    if not data or ambiente is None:
        return None
    texto = ambientes_bloqueados(data, data, ambiente).get((data, ambiente.pk))
    return f'{ambiente.nome} indisponível em {data:%d/%m/%Y}: {texto}.' if texto else None


def motivo_fechado(data, cadastrados=None):
    """Por que a escola está fechada nessa data, ou None se ela abre.

    cadastrados: resultado de dias_sem_aula(), para verificar muitas datas com uma consulta só.
    """
    if data.weekday() in regras().dias_fechados:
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


# A partir desta hora, a nova reserva já sugere o próximo dia de aula (09/12/2026)
HORA_SUGERIR_PROXIMO_DIA = (18, 30)


def data_sugerida_para_reservar(agora=None):
    """A data que a janela de nova reserva já traz: hoje (ou o próximo dia aberto); a partir das 18h30,
    o próximo dia de aula, porque quase sempre a reserva é para amanhã"""
    from django.utils import timezone
    agora = timezone.localtime(agora)
    hoje = agora.date()
    if (agora.hour, agora.minute) >= HORA_SUGERIR_PROXIMO_DIA:
        return proximo_dia_aberto(hoje + timedelta(days=1))
    return proximo_dia_aberto(hoje)


# Com a reserva aceita durante a aula, ela fecha quando falta isto para a aula terminar
MINUTOS_ANTES_DO_FIM = 20  # era 15 até 10/12/2026


def limite_para_reservar(horario, bloquear_ao_iniciar):
    """Até que hora do dia o horário aceita reserva: o início da aula, ou 20 minutos antes do fim"""
    if bloquear_ao_iniciar:
        return horario.inicio
    fim = datetime.combine(date.min, horario.fim) - timedelta(minutes=MINUTOS_ANTES_DO_FIM)
    return max(fim.time(), horario.inicio)


def horario_passou(horario, agora, bloquear_ao_iniciar=None):
    """Hoje, o horário não aceita mais reserva? (quando a aula começa, ou faltando 20 minutos para terminar)

    bloquear_ao_iniciar: passe a regra já lida para verificar vários horários sem ler a configuração de novo.
    """
    if bloquear_ao_iniciar is None:
        bloquear_ao_iniciar = regras().horario_bloqueia_ao_iniciar
    return limite_para_reservar(horario, bloquear_ao_iniciar) <= agora


def em_andamento(horario, agora):
    """A aula desse horário já começou e ainda não terminou (agora é a hora do dia de hoje).

    Com "bloquear o horário quando a aula começa" desligado, ele ainda aceita reserva até faltarem 20 minutos.
    """
    return horario.inicio <= agora < horario.fim


def dias_fechados_js():
    """Os dias da semana fechados na numeração do JavaScript (0 = domingo)"""
    return sorted((dia + 1) % 7 for dia in regras().dias_fechados)
