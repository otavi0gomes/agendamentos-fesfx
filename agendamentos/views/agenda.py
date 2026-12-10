"""Página "Agenda" (endereço /disponibilidade/): Dia (a grade, também usada pela página sem login),
Semana e Mês (o antigo Calendário, em calendario.py)"""

from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET

from ..config import horarios_em_uso, regras
from ..dias import em_andamento, horario_passou, motivo_ambiente_bloqueado, motivo_fechado
from ..forms import AgendamentoForm
from ..ocupacao import ocupados as reservados
from ..models import Agendamento, Ambiente, DiaSemAula, Horario

from ..permissoes import pode_ver_todos
from ..usuarios import nome_curto
from .comum import _criar, _parse_data


def _ambiente_preferido(usuario, ambientes):
    """O ambiente que a pessoa mais reserva (ou o padrão), para a grade do celular já abrir nele"""
    ativos = {a.pk for a in ambientes}
    mais_usado = (Agendamento.objects.filter(usuario=usuario, ambiente__in=ativos)
                  .values('ambiente').annotate(n=Count('pk')).order_by('-n').first())
    if mais_usado:
        return mais_usado['ambiente']
    return next((a.pk for a in ambientes if a.codigo == regras().ambiente_padrao), None)


@login_required
def disponibilidade(request):
    """Página "Agenda" (endereço /disponibilidade/): grade do dia com todos os ambientes e horários.
    Com ?periodo=semana ou ?periodo=mes, as reservas da semana ou do mês (o antigo Calendário)."""
    periodo = request.GET.get('periodo')
    if request.method == 'GET' and periodo in ('semana', 'mes'):
        from .calendario import contexto_calendario
        return render(request, 'agendamentos/disponibilidade.html', {'periodo': periodo, **contexto_calendario(request)})
    data = _parse_data(request.GET.get('data')) or timezone.localdate()

    # A janela de nova reserva abre aqui mesmo ao clicar em "Livre"; depois de salvar, volta para esta grade
    form = AgendamentoForm(request.POST or None, usuario=request.user, initial={'data': data})
    abrir_modal = False
    if request.method == 'POST':
        resposta = _criar(request, form, destino=request.get_full_path())
        if resposta:
            return resposta
        abrir_modal = True

    # Grade (todos os ambientes) ou Clássica (como a planilha antiga: um ambiente, turnos em colunas).
    # A escolha fica guardada; a clássica sempre mostra um ambiente só (começa no padrão).
    visao = request.GET.get('visao')
    if visao in ('grade', 'classica'):
        request.session['visao_agenda'] = visao
    visao = request.session.get('visao_agenda', 'grade')
    if visao == 'classica' and request.method == 'GET' and not request.GET.get('ambiente'):
        padrao = (Ambiente.objects.filter(ativo=True, codigo=regras().ambiente_padrao).first()
                  or Ambiente.objects.filter(ativo=True).first())
        if padrao:
            parametros = request.GET.copy()
            parametros['ambiente'] = padrao.pk
            return redirect(f'{request.path}?{parametros.urlencode()}')

    grade = montar_grade(request, data)
    resumo = resumo_do_dia(grade)
    colunas_classicas = []
    if visao == 'classica':
        for codigo, nome in Horario.TURNO_CHOICES:
            linhas_turno = [linha for linha in grade['linhas'] if linha['horario'].turno == codigo]
            if linhas_turno:
                colunas_classicas.append((nome, linhas_turno))
    # Clássica: o administrador digita o professor na célula, com estas sugestões
    professores_classica = []
    if visao == 'classica' and 'para' in form.fields:
        from ..usuarios import nome_exibicao
        # turmas: as ligadas ao professor (a Turma sugere só elas quando ele é digitado no Prof.)
        turmas_dos_professores = form.turmas_dos_professores()
        nomes = form.fields['para'].nomes()  # só nome e sobrenome
        professores_classica = [{'id': u.pk, 'nome': nomes.get(u.pk) or nome_exibicao(u),
                                 'turmas': turmas_dos_professores.get(str(u.pk), [])}
                                for u in form.fields['para'].objetos()]
    return render(request, 'agendamentos/disponibilidade.html', {
        **grade,
        'periodo': 'dia',
        'professores_classica': professores_classica,
        'resumo_dia': resumo,
        'visao': visao,
        'colunas_classicas': colunas_classicas,
        'form': form,
        'abrir_modal': abrir_modal,
        'conflitos': getattr(form, 'conflitos', []),
        'pode_pular_conflitos': getattr(form, 'pode_pular_conflitos', False),
        'ambiente_preferido': _ambiente_preferido(request.user, grade['todos_ambientes']),
    })


def montar_grade(request, data, so_ocupacao=False):
    """Linhas (horários) × colunas (ambientes) de um dia, para a Agenda e para a Agenda pública.

    so_ocupacao=True (página sem login): cada célula diz só se está ocupada. Os dados da
    reserva (turma, aula, professor) nem são carregados, então não há como aparecerem.
    """
    todos_ambientes = list(Ambiente.objects.filter(ativo=True))
    horarios = list(horarios_em_uso())

    # No celular a grade com todos os ambientes não cabe: dá para ver um ambiente só
    escolhido = request.GET.get('ambiente', '')
    ambiente_escolhido = next((a for a in todos_ambientes if str(a.pk) == escolhido), None)
    ambientes = [ambiente_escolhido] if ambiente_escolhido else todos_ambientes

    reservas = Agendamento.objects.filter(data=data, ambiente__in=ambientes)
    # Por célula, a reserva (sem login: só se está ocupada, sem dados da reserva)
    if so_ocupacao:
        por_celula = {(a, h): True for a, h in reservas.values_list('ambiente_id', 'horario_id')}
    else:
        por_celula = {(r.ambiente_id, r.horario_id): r for r in reservas.select_related('usuario', 'turma')}
    agora = timezone.localtime()
    bloquear = regras().horario_bloqueia_ao_iniciar
    # Feriado (escola toda) e ambientes bloqueados nesse dia, numa consulta só
    do_dia = list(DiaSemAula.objects.filter(data=data).values_list('ambiente_id', 'descricao'))
    sem_aula = {data: texto for amb, texto in do_dia if amb is None}
    bloqueios = {amb: texto for amb, texto in do_dia if amb is not None}
    linhas = []
    for horario in horarios:
        encerrado = data < agora.date() or (data == agora.date() and horario_passou(horario, agora.time(), bloquear))
        # "Agora": a aula está acontecendo (aceite reserva ou não). "em_andamento" é o caso em que ela já
        # começou e ainda aceita reserva ("Livre · já começou")
        acontecendo = data == agora.date() and em_andamento(horario, agora.time())
        andamento = not encerrado and acontecendo
        celulas = []
        for amb in ambientes:
            reserva = por_celula.get((amb.pk, horario.pk))
            celula = {'ambiente': amb, 'bloqueado': bloqueios.get(amb.pk),
                      'ocupado': reserva is not None,
                      'agendamento': None if so_ocupacao else reserva}
            celulas.append(celula)
        linhas.append({'horario': horario, 'encerrado': encerrado, 'em_andamento': andamento, 'agora': acontecendo,
                       'celulas': celulas})

    # Hoje, os horários que já passaram ficam recolhidos (um clique mostra); turno inteiro passado some junto
    hoje = data == agora.date()
    # A aula de agora nunca fica recolhida, mesmo que já não aceite reserva
    passados = sum(1 for linha in linhas if linha['encerrado'] and not linha['agora']) if hoje else 0
    turnos_encerrados = {codigo for codigo, _ in Horario.TURNO_CHOICES
                         if hoje and any(linha['horario'].turno == codigo for linha in linhas)
                         and all(linha['encerrado'] and not linha['agora'] for linha in linhas if linha['horario'].turno == codigo)}
    return {
        'data': data,
        'recolher_passados': passados if passados >= 2 else 0,
        'turnos_encerrados': turnos_encerrados,
        'anterior': data - timedelta(days=1),
        'proximo': data + timedelta(days=1),
        'ambientes': ambientes,
        'todos_ambientes': todos_ambientes,
        'ambiente_escolhido': ambiente_escolhido,
        'linhas': linhas,
        'turnos': dict(Horario.TURNO_CHOICES),
        'fechado': motivo_fechado(data, sem_aula),
        # Ambientes fechados só nesse dia (manutenção): [(ambiente, motivo)]
        'bloqueados': [(a, bloqueios[a.pk]) for a in ambientes if a.pk in bloqueios],
    }


@login_required
@require_GET
def api_horarios_ocupados(request):
    """IDs dos horários já reservados num ambiente e data (usado pelo formulário)"""
    data = _parse_data(request.GET.get('data'))
    if not data or not request.GET.get('ambiente', '').isdigit():
        return JsonResponse({'ocupados': []})
    ambiente = Ambiente.objects.filter(pk=request.GET['ambiente']).first()
    motivo = motivo_ambiente_bloqueado(data, ambiente)
    if motivo:
        # Ambiente em manutenção nesse dia: nenhum horário livre
        return JsonResponse({'ocupados': list(horarios_em_uso().values_list('pk', flat=True)), 'bloqueado': motivo})
    if ambiente is None:
        return JsonResponse({'ocupados': []})
    ignorar = request.GET.get('ignorar', '')
    # Ocupado: já tem reserva
    excluir = [int(ignorar)] if ignorar.isdigit() else ()
    reservas = {h for (_d, _a, h) in reservados([data], [ambiente.pk], excluir=excluir)}
    # Motivo de cada horário que não dá para escolher (mostrado ao tocar nele).
    # Quem reservou segue a regra de sempre: o professor vê o nome só nas próprias reservas.
    motivos = {}
    ve_todos = pode_ver_todos(request.user)
    donos = (Agendamento.objects.filter(data=data, ambiente=ambiente, horario_id__in=reservas)
             .exclude(pk__in=excluir).values_list('horario_id', 'usuario_id', 'professor'))
    for horario_id, usuario_id, professor in donos:
        if usuario_id == request.user.pk:
            motivos[horario_id] = 'sua reserva'
        elif ve_todos and professor:
            motivos[horario_id] = f'reservado por {nome_curto(professor)}'
        else:
            motivos[horario_id] = 'reservado'
    return JsonResponse({'ocupados': sorted(reservas),
                         'motivos': {str(h): texto for h, texto in motivos.items()}})


@login_required
def reserva_rapida(request):
    """Agenda clássica, "como numa planilha": grava a reserva digitada na própria célula (Turma e Aula).

    Usa o mesmo formulário da janela de nova reserva (as mesmas regras). Fica em nome de quem digita;
    o administrador pode digitar o professor (campo "para"), como na janela.
    Responde em JSON: os dados para a célula virar "Ocupado · você", ou o motivo para a célula mostrar.
    """
    from django.urls import reverse

    from ..models import HistoricoReserva
    from ..permissoes import pode_agendar
    from ..services import avisos, historico
    from ..services.recorrencia import criar_agendamentos
    from ..usuarios import nome_exibicao
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'erro': 'Use o envio do formulário.'}, status=405)
    if not pode_agendar(request.user):
        return JsonResponse({'ok': False, 'erro': 'Sua conta ainda não foi liberada para agendar.'}, status=403)
    # "para" (o professor digitado) só vale para o administrador: o formulário só tem esse campo para ele
    dados = {campo: request.POST.get(campo, '') for campo in ('data', 'ambiente', 'horario', 'turma', 'aula', 'para')}
    form = AgendamentoForm(dados, usuario=request.user)
    if not form.is_valid():
        if getattr(form, 'pede_confirmar_simultaneo', False):
            erro = 'Esta turma (ou você) já está em outro ambiente neste horário. Use o "Livre" para confirmar na janela.'
        else:
            erros = [str(e) for campo in form.errors.values() for e in campo]
            erro = erros[0] if erros else 'Não deu para reservar.'
        return JsonResponse({'ok': False, 'erro': erro}, status=400)
    dono = form.cleaned_data.get('para') or request.user
    resultado = criar_agendamentos(form.cleaned_data, dono, autor=request.user)
    if resultado.bloqueado_por_conflito or not resultado.criados:
        return JsonResponse({'ok': False, 'erro': 'Este horário acabou de ser reservado. Recarregue a página.'}, status=409)
    em_nome = dono.pk != request.user.pk
    historico.registrar(resultado.criados, HistoricoReserva.CRIADA, request.user,
                        f'Em nome de {nome_exibicao(dono)}' if em_nome else '')
    if em_nome:
        avisos.avisar_criacao(dono, resultado.criados, request.user)
    else:
        avisos.avisar_serie(request.user, resultado.criados)
    reserva = resultado.criados[0]
    if reserva.aguardando_aprovacao:
        from ..services.pedidos import avisar_novos

        from .comum import MENSAGEM_PEDIDO
        avisar_novos([reserva])
    return JsonResponse({
        'ok': True,
        'id': reserva.pk,
        'minha': not em_nome,
        'professor': nome_curto(reserva.professor or nome_exibicao(dono)),
        'turma': str(reserva.turma),
        'aula': reserva.aula,
        'editar': reverse('editar_agendamento', args=[reserva.pk]),
        'edicao': reverse('edicao_rapida', args=[reserva.pk]),  # a célula já fica editável (agenda_classica.js)
        'prof_id': reserva.usuario_id,
        'turma_id': reserva.turma_id,
        'pedido': reserva.aguardando_aprovacao,
        'mensagem': (MENSAGEM_PEDIDO if reserva.aguardando_aprovacao else
                     f'Reserva criada em nome de {nome_exibicao(dono)}.' if em_nome else 'Reserva criada.'),
    })



def resumo_do_dia(grade):
    """Lotação do dia (sem os ambientes indisponíveis), o próximo horário livre e a ocupação de cada
    turno (em linha['resumo_turno'], uma lista [ocupados, total] por turno). None quando a escola está fechada."""
    if grade['fechado'] or not grade['linhas']:
        return None
    turnos = {}
    total = ocupados = 0
    proximo = livre_agora = None
    for linha in grade['linhas']:
        turno = turnos.setdefault(linha['horario'].turno, [0, 0])
        linha['resumo_turno'] = turno
        for celula in linha['celulas']:
            if celula['bloqueado']:
                continue
            total += 1
            turno[1] += 1
            if celula['ocupado']:
                ocupados += 1
                turno[0] += 1
            elif not linha['encerrado']:
                # "Próximo livre" é um horário que ainda não começou; o que já começou e está livre
                # aparece como "Livre agora até HH:MM" (antes ficava "Próximo livre: 13:50 (já começou)")
                if linha['em_andamento']:
                    livre_agora = livre_agora or {'horario': linha['horario'], 'ambiente': celula['ambiente']}
                elif proximo is None:
                    proximo = {'horario': linha['horario'], 'ambiente': celula['ambiente']}
    return {'ocupados': ocupados, 'total': total, 'proximo': proximo, 'livre_agora': livre_agora,
            'porcento': round(ocupados * 100 / total) if total else 0}
