"""Card "Hoje" da página Reservas: os horários de hoje em cada ambiente, por turno, e o próximo livre"""


from django.utils import timezone

from ..config import horarios_em_uso, regras
from ..dias import em_andamento, horario_passou, motivo_ambiente_bloqueado, motivo_fechado
from ..models import Ambiente, Horario, InteresseHorario
from ..ocupacao import guardados, ocupados as reservados

from .comum import _endereco


# Card "Hoje no ambiente" da página Reservas
POUCOS_OCUPADOS = 2      # até quantos horários ocupados no turno ainda mostra todos os livres


ALGUNS_LIVRES = 3        # quantos livres mostra quando o turno já está mais cheio


def situacao_do_dia(ambiente, agora=None, horarios=None, usuario=None):
    """Como está o dia de hoje no ambiente, turno por turno.

    Devolve {'fechado': motivo ou None, 'turnos': [...]}. Cada turno traz 'situacao':
    'livres' (até 2 ocupados: todos os livres), 'alguns' (mais de 2: alguns livres),
    'cheio' (nenhum livre) ou 'encerrado' (os horários do turno já passaram hoje).
    """
    agora = agora or timezone.localtime()
    hoje = agora.date()
    fechado = motivo_fechado(hoje) or motivo_ambiente_bloqueado(hoje, ambiente)
    if fechado or ambiente is None:
        return {'fechado': fechado, 'turnos': []}

    # Ocupado: já tem reserva ou está guardado para a lista de espera
    ocupados = {h for (_d, _a, h) in reservados([hoje], [ambiente.pk])}
    ocupados |= {h for (_d, _a, h) in guardados([hoje], [ambiente.pk], usuario)}
    bloquear = regras().horario_bloqueia_ao_iniciar
    nomes = dict(Horario.TURNO_CHOICES)
    grupos = {}
    for horario in horarios if horarios is not None else horarios_em_uso():
        grupos.setdefault(horario.turno, []).append(horario)

    turnos = []
    for codigo, _nome in Horario.TURNO_CHOICES:
        horarios = grupos.get(codigo)
        if not horarios:
            continue  # turno sem horários (ex.: noite desligada)
        ocupados_turno = sum(1 for h in horarios if h.pk in ocupados)
        por_vir = [h for h in horarios if not horario_passou(h, agora.time(), bloquear)]
        livres = [h for h in por_vir if h.pk not in ocupados]
        if not por_vir:
            situacao = 'encerrado'
        elif not livres:
            situacao = 'cheio'
        else:
            situacao = 'livres' if ocupados_turno <= POUCOS_OCUPADOS else 'alguns'
        mostrar = livres if situacao == 'livres' else livres[:ALGUNS_LIVRES]
        turnos.append({
            'codigo': codigo, 'nome': nomes[codigo], 'situacao': situacao,
            'livres': mostrar, 'mais_livres': len(livres) - len(mostrar),
            'ocupados': ocupados_turno, 'total': len(horarios),
            # Livres cuja aula já começou (só acontece com o bloqueio no início desligado)
            'em_andamento': {h.pk for h in mostrar if em_andamento(h, agora.time())},
        })
    return {'fechado': None, 'turnos': turnos}


def _card_de_hoje(request):
    """Os ambientes lado a lado (o padrão das Configurações primeiro), cada um com seus turnos de hoje,
    e o próximo horário livre em qualquer ambiente"""
    ambientes = sorted(Ambiente.objects.filter(ativo=True), key=lambda a: (a.codigo != regras().ambiente_padrao, a.nome))
    hoje = timezone.localdate()
    # Turnos em que a pessoa já pediu "Avise-me se liberar", por ambiente
    avisos = {}
    for amb, turno in InteresseHorario.objects.filter(usuario=request.user, data=hoje).values_list('ambiente_id', 'turno'):
        avisos.setdefault(amb, set()).add(turno)
    colunas, proximo = [], None
    horarios = list(horarios_em_uso())
    for ambiente in ambientes:
        situacao = situacao_do_dia(ambiente, horarios=horarios, usuario=request.user)
        # O primeiro horário livre deste ambiente (no celular ganha a palavra "próximo")
        livres = [h for t in situacao['turnos'] for h in t['livres']]
        colunas.append({'ambiente': ambiente, 'avisos': avisos.get(ambiente.pk, set()), **situacao,
                        'proximo_pk': min(livres, key=lambda h: h.inicio).pk if livres else None,
                        'cheios': sum(1 for t in situacao['turnos'] if t['situacao'] == 'cheio')})
        for turno in situacao['turnos']:
            for horario in turno['livres']:
                andamento = horario.pk in turno['em_andamento']
                # Prefere o que ainda não começou; o que já começou só vale se não houver outro ("Livre agora")
                if proximo is None or (proximo['em_andamento'] and not andamento) or (
                        andamento == proximo['em_andamento'] and horario.inicio < proximo['horario'].inicio):
                    proximo = {'ambiente': ambiente, 'horario': horario, 'em_andamento': andamento}
    # Turno atual: o primeiro que ainda não acabou em algum ambiente. Os outros ficam escondidos até
    # a pessoa pedir "Ver todos os turnos" (o card fica com um terço da altura)
    turno_atual = next((codigo for codigo, _ in Horario.TURNO_CHOICES
                        if any(t['codigo'] == codigo and t['situacao'] != 'encerrado'
                               for c in colunas for t in c['turnos'])), None)
    return {
        'data': hoje, 'colunas': colunas, 'proximo_livre': proximo,
        'turno_atual': turno_atual,
        'turno_atual_nome': dict(Horario.TURNO_CHOICES).get(turno_atual, ''),
        'tem_outros_turnos': any(t['codigo'] != turno_atual for c in colunas for t in c['turnos']),
        'fechado': colunas[0]['fechado'] if colunas and all(c['fechado'] for c in colunas) else None,
        # Para o "Avise-me" voltar à mesma lista, sem reabrir janelas
        'endereco': _endereco(request),
    }
