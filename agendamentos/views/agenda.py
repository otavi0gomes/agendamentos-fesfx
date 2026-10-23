"""Página "Agenda" (endereço /disponibilidade/): a grade do dia, também usada pela página sem login"""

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
from ..ocupacao import cabe, guardados, livres, uso_dos_horarios
from ..models import Agendamento, Ambiente, DiaSemAula, Horario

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
    """Página "Agenda" (endereço /disponibilidade/): grade do dia com todos os ambientes e horários"""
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
    colunas_classicas = []
    if visao == 'classica':
        for codigo, nome in Horario.TURNO_CHOICES:
            linhas_turno = [linha for linha in grade['linhas'] if linha['horario'].turno == codigo]
            if linhas_turno:
                colunas_classicas.append((nome, linhas_turno))
    return render(request, 'agendamentos/disponibilidade.html', {
        **grade,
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
    if so_ocupacao:
        lista = [(a, h, u) for a, h, u in reservas.values_list('ambiente_id', 'horario_id', 'unidades')]
    else:
        lista = [(r.ambiente_id, r.horario_id, r) for r in reservas.select_related('usuario', 'turma').order_by('vaga')]
    # Por célula: as reservas (ou só as unidades, sem login) e a soma das unidades usadas
    por_celula = {}
    for ambiente_id, horario_id, item in lista:
        celula = por_celula.setdefault((ambiente_id, horario_id), {'reservas': [], 'usadas': 0})
        celula['reservas'].append(item)
        celula['usadas'] += item if so_ocupacao else item.unidades
    # Horários guardados para a lista de espera (para quem está na vez, aparecem livres)
    # (a página sem login não reserva, então não precisa saber)
    presos = guardados([data], [a.pk for a in ambientes], request.user) if request.user.is_authenticated else {}
    agora = timezone.localtime()
    bloquear = regras().horario_bloqueia_ao_iniciar
    # Feriado (escola toda) e ambientes bloqueados nesse dia, numa consulta só
    do_dia = list(DiaSemAula.objects.filter(data=data).values_list('ambiente_id', 'descricao'))
    sem_aula = {data: texto for amb, texto in do_dia if amb is None}
    bloqueios = {amb: texto for amb, texto in do_dia if amb is not None}
    linhas = []
    for horario in horarios:
        encerrado = data < agora.date() or (data == agora.date() and horario_passou(horario, agora.time(), bloquear))
        andamento = not encerrado and data == agora.date() and em_andamento(horario, agora.time())
        celulas = []
        for amb in ambientes:
            dados = por_celula.get((amb.pk, horario.pk), {'reservas': [], 'usadas': 0})
            oferta = presos.get((data, amb.pk, horario.pk))
            celula = {'ambiente': amb, 'bloqueado': bloqueios.get(amb.pk),
                      'guardado_ate': timezone.localtime(oferta.expira_em) if oferta else None}
            if amb.eh_equipamento:
                # Equipamento: várias reservas no horário; só fica ocupado quando não sobra unidade
                celula['equipamento'] = {
                    'reservas': [] if so_ocupacao else dados['reservas'],
                    'usadas': dados['usadas'], 'livres': livres(amb, dados['usadas']), 'total': amb.unidades,
                }
                celula['ocupado'] = not celula['equipamento']['livres']
                celula['agendamento'] = None
            else:
                primeira = dados['reservas'][0] if dados['reservas'] else None
                celula['ocupado'] = primeira is not None
                celula['agendamento'] = None if so_ocupacao else primeira
            celulas.append(celula)
        linhas.append({'horario': horario, 'encerrado': encerrado, 'em_andamento': andamento, 'celulas': celulas})

    return {
        'data': data,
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
    uso = uso_dos_horarios([data], [ambiente.pk], excluir=[int(ignorar)] if ignorar.isdigit() else ())
    # Ocupado: não cabe mais ninguém (equipamento: nenhuma unidade sobrando) ou guardado para a fila
    ocupados = {h for (_d, _a, h), item in uso.items() if not cabe(ambiente, item['unidades'], 1)}
    ocupados |= {h for (_d, _a, h) in guardados([data], [ambiente.pk], request.user)}
    resposta = {'ocupados': sorted(ocupados)}
    if ambiente.eh_equipamento:
        # Unidades que sobram em cada horário (os que não aparecem estão inteiros)
        resposta['livres'] = {str(h): livres(ambiente, item['unidades']) for (_d, _a, h), item in uso.items()}
        resposta['total'] = ambiente.unidades
    return JsonResponse(resposta)
