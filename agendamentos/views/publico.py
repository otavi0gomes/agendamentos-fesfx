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

from ..config import regras
from .agenda import montar_grade
from .comum import _parse_data

# Quantos dias à frente a página pública mostra (o passado não aparece)
DIAS_A_FRENTE = 120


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
    return render(request, 'agendamentos/publico/agenda.html', {
        **grade,
        'cartoes': _cartoes_por_ambiente(grade),
        'hoje': hoje,
        'pode_voltar': data > hoje,
        'pode_avancar': data < limite,
        'ambiente_preferido': padrao,
        'entrar': f"{reverse('login')}?" + urlencode({'next': reverse('disponibilidade')}),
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


def manifesto(request):
    """Manifesto do app: no celular, "Adicionar à tela inicial" abre o sistema em tela cheia, como um aplicativo"""
    from django.http import JsonResponse
    from django.templatetags.static import static

    icones = [{'src': static(f'agendamentos/images/icone-{t}.png'), 'sizes': f'{t}x{t}', 'type': 'image/png',
               'purpose': 'any maskable'} for t in (192, 512)]
    resposta = JsonResponse({
        'name': 'Agendamentos FESFX',
        'short_name': 'Agendamentos',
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
