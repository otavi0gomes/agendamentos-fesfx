"""Funções usadas por várias telas: o que cada pessoa vê, filtros, paginação e criação de reserva"""

from datetime import datetime, timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from ..models import Agendamento, Ambiente, HistoricoReserva, Horario
from ..permissoes import pode_agendar, pode_criar_recorrencia, pode_ver_todos
from ..services import avisos, historico
from ..services.recorrencia import criar_agendamentos
from ..usuarios import nome_exibicao
from ..utils import normalizar_texto, plural


# Reserva feita depois do prazo (prazo_reserva.py): vira pedido para a Tecnologia Educacional aprovar
MENSAGEM_PEDIDO_MOTIVO = ('Passou do prazo para reservar sozinho (de manhã, até 5 minutos depois de a aula anterior '
                          'começar, e a das 07:00 até as 18h da véspera; à tarde, até as 9h30 do dia): a Tecnologia '
                          'Educacional precisa aprovar. Você recebe um e-mail com a resposta.')
MENSAGEM_PEDIDO = 'Pedido enviado. ' + MENSAGEM_PEDIDO_MOTIVO


def _escopo(request):
    """Agendamentos visíveis: os do próprio usuário ou, para a coordenação, os de todos.

    ?todos=1 mostra todos e ?todos=0 só os próprios. Sem o parâmetro, o
    superusuário começa vendo todos e a coordenação começa vendo os seus.
    """
    escolha = request.GET.get('todos')
    if escolha in ('0', '1'):
        ver_todos = escolha == '1'
    else:
        ver_todos = request.user.is_superuser
    ver_todos = ver_todos and pode_ver_todos(request.user)
    queryset = Agendamento.objects.com_relacionados()
    if not ver_todos:
        queryset = queryset.filter(usuario=request.user)
    return queryset, ver_todos


def _paginar(request, queryset, por_pagina=10):
    return Paginator(queryset, por_pagina).get_page(request.GET.get('page'))


def _parse_data(valor):
    """Data do endereço (AAAA-MM-DD). Fora de 1900 a 2999 vale como inválida: no limite do calendário
    (ano 1 ou 9999) o dia anterior/seguinte da Agenda não existe e a página caía."""
    try:
        data = datetime.strptime(valor, '%Y-%m-%d').date()
    except (TypeError, ValueError):
        return None
    return data if 1900 <= data.year <= 2999 else None


def _id_da_url(valor):
    """Número de um cadastro vindo do endereço (?ambiente=3); qualquer outra coisa vira None"""
    valor = (valor or '').strip()
    return int(valor) if valor.isdigit() else None


def _aplicar_filtros(request, queryset):
    filtros = {
        'busca': request.GET.get('busca', '').strip(),
        'data': request.GET.get('data_filtro', '').strip(),
        'turno': request.GET.get('turno_filtro', '').strip(),
        'ambiente': request.GET.get('ambiente_filtro', '').strip(),
        'segmento': request.GET.get('segmento_filtro', '').strip(),
        'periodo': request.GET.get('periodo', '').strip(),
        # Só a coordenação e o administrador veem observações de todos (filtro para deixar tudo pronto)
        'observacao': request.GET.get('obs', '') == '1' and pode_ver_todos(request.user),
    }

    if filtros['busca']:
        termo = normalizar_texto(filtros['busca'])
        ambientes = [a.pk for a in Ambiente.objects.all() if termo in normalizar_texto(a.nome)]
        turnos = [valor for valor, rotulo in Horario.TURNO_CHOICES if termo in normalizar_texto(rotulo)]
        queryset = queryset.filter(
            Q(turma__nome__icontains=filtros['busca'])
            | Q(turma__segmento__nome__icontains=filtros['busca'])
            | Q(aula__icontains=filtros['busca'])
            | Q(observacao__icontains=filtros['busca'])
            | Q(professor__icontains=filtros['busca'])
            | Q(ambiente__in=ambientes)
            | Q(horario__turno__in=turnos)
        )

    if filtros['data']:
        data = _parse_data(filtros['data'])
        if data:
            queryset = queryset.filter(data=data)
        else:
            messages.warning(request, 'Data de filtro inválida.')
            filtros['data'] = ''

    if filtros['turno'] in dict(Horario.TURNO_CHOICES):
        queryset = queryset.filter(horario__turno=filtros['turno'])
    else:
        filtros['turno'] = ''

    if filtros['ambiente'] and Ambiente.objects.filter(codigo=filtros['ambiente']).exists():
        queryset = queryset.filter(ambiente__codigo=filtros['ambiente'])
    else:
        filtros['ambiente'] = ''

    if filtros['segmento'].isdigit():
        queryset = queryset.filter(turma__segmento_id=filtros['segmento'])
    else:
        filtros['segmento'] = ''

    if filtros['observacao']:
        queryset = queryset.exclude(observacao='')

    # Período: semana = de hoje até 6 dias à frente; mês = o mês atual inteiro
    hoje = timezone.localdate()
    if filtros['periodo'] == 'semana':
        queryset = queryset.filter(data__gte=hoje, data__lte=hoje + timedelta(days=6))
    elif filtros['periodo'] == 'mes':
        inicio = hoje.replace(day=1)
        queryset = queryset.filter(data__gte=inicio, data__lt=(inicio + timedelta(days=32)).replace(day=1))
    else:
        filtros['periodo'] = ''

    return queryset, filtros


def _criar(request, form, destino='home'):
    """Processa o formulário de nova reserva. Devolve um redirect (para destino), ou None para reexibir o formulário."""
    if not pode_agendar(request.user):
        messages.error(request, 'Sua conta ainda não foi liberada para agendar. Fale com a coordenação.')
        return redirect(destino)

    if not form.is_valid():
        # Os erros aparecem dentro do modal, junto dos campos
        return None

    dados = form.cleaned_data
    if dados['recorrencia'] != Agendamento.NENHUMA and not pode_criar_recorrencia(request.user):
        messages.error(request, 'Somente a Tecnologia Educacional pode criar reservas recorrentes.')
        return redirect(destino)

    # O administrador pode reservar em nome de outro professor
    dono = dados.get('para') or request.user
    resultado = criar_agendamentos(dados, dono, ignorar_conflitos=dados.get('ignorar_conflitos'), autor=request.user)
    if resultado.bloqueado_por_conflito:
        # Os conflitos são listados dentro do modal; com várias reservas, dá para pular os ocupados
        form.conflitos = resultado.conflitos
        form.pode_pular_conflitos = dados['quantidade'] > 1 or len(dados['horarios']) > 1
        return None

    em_nome = f' em nome de {nome_exibicao(dono)}' if dono.pk != request.user.pk else ''
    historico.registrar(resultado.criados, HistoricoReserva.CRIADA, request.user,
                        f'Em nome de {nome_exibicao(dono)}' if em_nome else '')
    pedidos = [a for a in resultado.criados if a.aguardando_aprovacao]
    if pedidos:
        from ..services.pedidos import avisar_novos
        avisar_novos(pedidos)
    if pedidos and len(pedidos) == len(resultado.criados):
        messages.info(request, MENSAGEM_PEDIDO if len(pedidos) == 1 else
                      f'{len(pedidos)} pedidos enviados. ' + MENSAGEM_PEDIDO_MOTIVO)
    elif len(resultado.criados) == 1:
        messages.success(request, f'Reserva criada com sucesso{em_nome}!')
    elif resultado.criados:
        msg = f'{len(resultado.criados)} reservas criadas{em_nome}.'
        if resultado.conflitos:
            n = len(resultado.conflitos)
            msg += f' {plural(n, "horário já ocupado foi pulado", "horários já ocupados foram pulados")}.'
        if pedidos:
            msg += f' {plural(len(pedidos), "ficou aguardando aprovação", "ficaram aguardando aprovação")} (passou do prazo).'
        messages.success(request, msg)
    else:
        messages.warning(request, 'Nenhum horário livre: nada foi criado.')
    if dono.pk != request.user.pk:
        avisos.avisar_criacao(dono, resultado.criados, request.user)
    else:
        avisos.avisar_serie(request.user, resultado.criados)
    # Voltando para o Início ou para Reservas, a reserva nova aparece em destaque (uma vez)
    from urllib.parse import urlparse
    endereco = str(destino) if '/' in str(destino) else reverse(destino)
    if resultado.criados and urlparse(endereco).path in (reverse('home'), reverse('reservas')):
        request.session[SESSAO_RESERVAS_NOVAS] = [a.pk for a in resultado.criados][:50]
    return redirect(destino)


SESSAO_RESERVAS_NOVAS = 'reservas_novas'


def _voltar_seguro(request, padrao):
    voltar = request.POST.get('voltar') or request.META.get('HTTP_REFERER', '')
    if voltar and url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return voltar
    return reverse(padrao)


# Parâmetros da lista que os links da página repetem (filtros, página e modo de exibição).
# O resto (novo=1, repetir=...) abriria a janela de nova reserva de novo.
PARAMETROS_DA_LISTA = ('busca', 'data_filtro', 'turno_filtro', 'ambiente_filtro', 'segmento_filtro', 'periodo', 'obs',
                       'filtrar', 'todos', 'page', 'visao')


def _parametros_da_lista(request):
    return [(chave, valor) for chave, valor in request.GET.items() if chave in PARAMETROS_DA_LISTA and valor]


def _endereco(request, trocar=None, tirar=()):
    """O endereço da página com os parâmetros da lista, trocando ou tirando alguns (sempre volta à página 1)"""
    trocar = trocar or {}
    pares = [(c, v) for c, v in _parametros_da_lista(request) if c not in trocar and c not in tirar and c != 'page']
    pares += [(c, v) for c, v in trocar.items() if v not in (None, '')]
    return request.path + ('?' + urlencode(pares) if pares else '')
