"""Agenda pública: a ocupação dos ambientes sem precisar entrar no sistema.

Mostra só se cada horário está livre, ocupado ou fechado (nada de turma, aula ou
professor). Para reservar, o "Livre" leva ao login e, depois de entrar, à Agenda
já no dia, ambiente e horário clicados. Pode ser desligada em Configurações.
"""

from datetime import timedelta
from urllib.parse import urlencode

from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from django.core.cache import cache

from ..config import horarios_em_uso, regras
from ..dias import ambientes_bloqueados, dias_sem_aula, horario_passou, motivo_fechado
from ..models import Agendamento
from .agenda import montar_grade
from .comum import _parse_data

# Quantos dias à frente a página pública mostra (o passado não aparece)
DIAS_A_FRENTE = 120
# Faixa de dias em botões (celular) e por quanto tempo a contagem de livres fica guardada
DIAS_NA_FAIXA = 14
SEGUNDOS_GUARDADOS = 30


def agenda_publica(request):
    if not regras().agenda_publica:
        raise Http404('A agenda pública está desligada.')
    # Quem já entrou vê a Agenda completa, no mesmo dia e ambiente
    if request.user.is_authenticated:
        return redirect(f"{reverse('disponibilidade')}?{request.GET.urlencode()}")

    hoje = timezone.localdate()
    limite = hoje + timedelta(days=DIAS_A_FRENTE)
    data = _parse_data(request.GET.get('data')) or hoje
    data = min(max(data, hoje), limite)

    grade = montar_grade(request, data, so_ocupacao=True)
    for linha in grade['linhas']:
        for celula in linha['celulas']:
            # Depois do login, a Agenda abre no horário clicado, com a janela de reserva
            destino = f"{reverse('disponibilidade')}?" + urlencode(
                {'data': data.isoformat(), 'ambiente': celula['ambiente'].pk, 'horario': linha['horario'].pk})
            celula['entrar'] = f"{reverse('login')}?" + urlencode({'next': destino})

    padrao = next((a.pk for a in grade['todos_ambientes'] if a.codigo == regras().ambiente_padrao), None)
    cartoes = _cartoes_por_ambiente(grade)
    return render(request, 'agendamentos/publico/agenda.html', {
        **grade,
        'cartoes': cartoes,
        'proximo_livre': _proximo_livre(cartoes),
        'faixa_dias': _faixa_de_dias(data, hoje, limite, grade['ambientes']),
        # Turnos que existem no dia, na ordem, para o filtro do celular
        'turnos_do_dia': list(dict.fromkeys((l['horario'].turno, l['horario'].get_turno_display()) for l in grade['linhas'])),
        'atualizado_em': timezone.localtime(),
        'hoje': hoje,
        'pode_voltar': data > hoje,
        'pode_avancar': data < limite,
        'ambiente_preferido': padrao,
        # Aberta pela porta (um ambiente escolhido), "Entrar" volta para a porta: lá está o check de uso
        'entrar': f"{reverse('login')}?" + urlencode({'next': reverse('porta_ambiente', args=[grade['ambiente_escolhido'].codigo])
                                                      if grade.get('ambiente_escolhido') else reverse('disponibilidade')}),
    })


def _cartoes_por_ambiente(grade):
    """Visão do celular: um cartão por ambiente, uma linha por turno com os horários livres em botões.
    Horários que já passaram não aparecem; os ocupados viram só uma contagem."""
    cartoes = []
    for indice, ambiente in enumerate(grade['ambientes']):
        turnos = {}
        bloqueado = ''
        for linha in grade['linhas']:
            celula = linha['celulas'][indice]
            horario = linha['horario']
            turno = turnos.setdefault(horario.turno, {
                'codigo': horario.turno, 'nome': horario.get_turno_display(), 'livres': [], 'ocupados': 0, 'passados': 0})
            if celula.get('bloqueado'):
                bloqueado = celula['bloqueado']
            elif linha['encerrado']:
                turno['passados'] += 1
            elif celula.get('ocupado'):
                turno['ocupados'] += 1
            else:
                turno['livres'].append({'horario': horario, 'entrar': celula['entrar'], 'em_andamento': linha['em_andamento']})
        # Turno que já acabou inteiro não aparece
        visiveis = [t for t in turnos.values() if t['livres'] or t['ocupados']]
        cartoes.append({'ambiente': ambiente, 'bloqueado': bloqueado, 'turnos': visiveis,
                        'livres': sum(len(t['livres']) for t in visiveis)})
    return cartoes


def _proximo_livre(cartoes):
    """O primeiro horário livre do dia, em qualquer ambiente (o mais cedo; empate: ordem dos ambientes)"""
    candidatos = [(livre['horario'].inicio, indice, livre, cartao['ambiente'])
                  for indice, cartao in enumerate(cartoes) for turno in cartao['turnos'] for livre in turno['livres']]
    if not candidatos:
        return None
    _, _, livre, ambiente = min(candidatos, key=lambda c: (c[0], c[1]))
    return {**livre, 'ambiente': ambiente}


def _faixa_de_dias(data, hoje, limite, ambientes):
    """Os próximos 14 dias em que a escola abre, em botões, cada um com quantos horários livres tem.
    Dias fechados (fim de semana, feriado) não aparecem, a não ser o escolhido. Começa hoje; se a data
    escolhida ficar fora desses 14, começa 3 dias antes dela."""
    agora = timezone.localtime()
    ids = sorted(a.pk for a in ambientes)

    def abertos_a_partir(inicio):
        # Janela de calendário folgada para achar 14 dias abertos mesmo com feriados e recessos
        fim = min(inicio + timedelta(days=DIAS_NA_FAIXA * 3), limite)
        # A contagem é igual para todos os visitantes: fica guardada 30 segundos (alivia o servidor)
        chave = f'publico-faixa:{inicio}:{fim}:{"-".join(map(str, ids))}:{agora:%H%M}'
        contagem = cache.get(chave)
        if contagem is None:
            contagem = _contar_livres(inicio, fim, ids, agora)
            cache.set(chave, contagem, SEGUNDOS_GUARDADOS)
        return [item for item in contagem if not item[2] or item[0] == data][:DIAS_NA_FAIXA]

    dias = abertos_a_partir(hoje)
    if data not in [dia for dia, _, _ in dias]:
        dias = abertos_a_partir(max(hoje, data - timedelta(days=3)))
    nomes = ('Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom')
    return [{'data': dia, 'nome': nomes[dia.weekday()], 'livres': livres, 'fechado': fechado,
             'escolhido': dia == data, 'hoje': dia == hoje}
            for dia, livres, fechado in dias]


def _contar_livres(inicio, fim, ids_ambientes, agora):
    """[(data, livres, fechado)] de inicio a fim, com poucas consultas (não monta a grade de cada dia)"""
    horarios = list(horarios_em_uso())
    ids_horarios = {h.pk for h in horarios}
    sem_aula = dias_sem_aula(inicio, fim)
    bloqueios = ambientes_bloqueados(inicio, fim)
    ocupados = {}
    for dia, amb, hor in Agendamento.objects.filter(data__range=(inicio, fim), ambiente_id__in=ids_ambientes)             .values_list('data', 'ambiente_id', 'horario_id'):
        if hor in ids_horarios and (dia, amb) not in bloqueios:
            ocupados[dia] = ocupados.get(dia, 0) + 1
    bloquear = regras().horario_bloqueia_ao_iniciar
    resultado = []
    dia = inicio
    while dia <= fim:
        if motivo_fechado(dia, sem_aula):
            resultado.append((dia, 0, True))
        else:
            validos = [h for h in horarios if not (dia == agora.date() and horario_passou(h, agora.time(), bloquear))]
            if dia == agora.date():
                # Hoje, reservas em horários que já passaram não contam
                validos_ids = {h.pk for h in validos}
                ocupados_hoje = Agendamento.objects.filter(data=dia, ambiente_id__in=ids_ambientes,
                                                           horario_id__in=validos_ids)                     .exclude(ambiente_id__in=[a for (d, a) in bloqueios if d == dia]).count()
            else:
                ocupados_hoje = ocupados.get(dia, 0)
            abertos = [a for a in ids_ambientes if (dia, a) not in bloqueios]
            resultado.append((dia, max(len(abertos) * len(validos) - ocupados_hoje, 0), False))
        dia += timedelta(days=1)
    return resultado


def manifesto(request):
    """Manifesto do app: no celular, "Adicionar à tela inicial" abre o sistema em tela cheia, como um aplicativo"""
    from django.http import JsonResponse
    from django.templatetags.static import static

    icones = [{'src': static(f'agendamentos/images/icone-{t}.png'), 'sizes': f'{t}x{t}', 'type': 'image/png',
               'purpose': 'any maskable'} for t in (192, 512)]
    resposta = JsonResponse({
        'name': 'Agenda FESFX',
        'short_name': 'Agenda FESFX',
        'description': 'Reserva de laboratório, sala invertida e anfiteatro',
        'lang': 'pt-BR',
        'start_url': '/',
        'scope': '/',
        'display': 'standalone',
        'background_color': '#ffffff',
        'theme_color': '#0b5cad',
        'icons': icones,
    }, json_dumps_params={'ensure_ascii': False})
    resposta['Content-Type'] = 'application/manifest+json'
    return resposta


# ----- Vitrine da página de entrar: quantos horários livres hoje e os próximos livres -----

LIVRES_NA_VITRINE = 3


def vitrine_do_login(agora=None):
    """O que a página de entrar mostra de hoje: {'livres_hoje', 'proximos': [{'ambiente', 'horario'}]}.
    Só com a página pública de horários ligada (é a mesma informação que ela mostra sem login);
    desligada, ou num dia sem aula, devolve None. Fica guardada 30 segundos (todos veem igual)."""
    from ..models import Ambiente
    if not regras().agenda_publica:
        return None
    agora = timezone.localtime(agora)
    chave = f'vitrine-login:{agora:%Y%m%d%H%M}'
    guardado = cache.get(chave)
    if guardado is not None:
        return guardado or None
    hoje = agora.date()
    ambientes = list(Ambiente.objects.filter(ativo=True).order_by('nome'))
    vitrine = {}
    if ambientes and not motivo_fechado(hoje, dias_sem_aula(hoje, hoje)):
        bloqueados = {a for (d, a) in ambientes_bloqueados(hoje, hoje) if d == hoje}
        bloquear = regras().horario_bloqueia_ao_iniciar
        horarios = [h for h in horarios_em_uso() if not horario_passou(h, agora.time(), bloquear)]
        ocupados = set(Agendamento.objects.filter(data=hoje).values_list('ambiente_id', 'horario_id'))
        livres = [(h, a) for h in sorted(horarios, key=lambda h: h.inicio) for a in ambientes
                  if a.pk not in bloqueados and (a.pk, h.pk) not in ocupados]
        vitrine = {'livres_hoje': len(livres),
                   'proximos': [{'ambiente': a.nome, 'horario': h} for h, a in livres[:LIVRES_NA_VITRINE]]}
    cache.set(chave, vitrine, SEGUNDOS_GUARDADOS)
    return vitrine or None


# Data da última revisão do texto de privacidade (mude junto com o texto)
PRIVACIDADE_ATUALIZADA = (2026, 12, 9)


def privacidade(request):
    """Privacidade e uso dos dados (LGPD), sem login: os números vêm da configuração, para o texto não mentir"""
    import os
    from datetime import date

    from django.conf import settings

    from ..models import EventoSeguranca
    return render(request, 'agendamentos/privacidade.html', {
        'atualizado': date(*PRIVACIDADE_ATUALIZADA),
        'dias_seguranca': EventoSeguranca.DIAS_GUARDADOS,
        'copias_backup': int(os.environ.get('BACKUP_MANTER') or 7),
        'horas_sessao': settings.SESSION_COOKIE_AGE // 3600,
    })
