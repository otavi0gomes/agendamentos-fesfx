"""Mudar reservas: editar (página e janela), excluir, desfazer a exclusão e as ações em lote do administrador"""

from datetime import datetime, timedelta

from django.contrib import messages
from django.core.cache import cache
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from ..dias import horario_passou
from ..forms import AgendamentoForm
from ..models import Agendamento, Ambiente, HistoricoReserva, Horario
from ..permissoes import pode_alterar, pode_excluir
from ..services import avisos, historico
from ..usuarios import nome_curto, nome_exibicao
from ..ocupacao import ocupados as reservados
from ..utils import plural, requisicao_ajax

from .comum import MENSAGEM_PEDIDO, _voltar_seguro


def _chave_desfazer(usuario):
    """Onde fica o que pode ser desfeito: no cache do servidor, por pessoa.

    Não fica na sessão: a sessão é regravada inteira a cada pedido (SESSION_SAVE_EVERY_REQUEST), e um
    pedido feito ao mesmo tempo (o sininho, por exemplo) regravava a sessão antiga por cima e apagava o
    "Desfazer" logo depois da exclusão."""
    return f'desfazer-exclusao:{usuario.pk}'


MINUTOS_PARA_DESFAZER = 10


_CAMPOS_RESERVA = ('data', 'ambiente_id', 'horario_id', 'turma_id', 'aula', 'observacao', 'professor', 'usuario_id', 'recorrencia',
                   'uso')


def _guardar_para_desfazer(request, agendamentos):
    """Guarda o que foi excluído, para o botão "Desfazer" recriar por alguns minutos"""
    itens = []
    for a in agendamentos:
        item = {campo: getattr(a, campo) for campo in _CAMPOS_RESERVA}
        item['id'] = a.pk  # ao desfazer, a reserva volta com o mesmo número
        item['data'] = a.data.isoformat()
        item['serie'] = str(a.serie) if a.serie else None
        itens.append(item)
    cache.set(_chave_desfazer(request.user), {
        'expira': (timezone.now() + timedelta(minutes=MINUTOS_PARA_DESFAZER)).isoformat(),
        'itens': itens,
    }, (MINUTOS_PARA_DESFAZER + 1) * 60)


@login_required
@require_POST
def desfazer_exclusao(request):
    chave = _chave_desfazer(request.user)
    guardado = cache.get(chave)
    cache.delete(chave)
    if not guardado or timezone.now() > datetime.fromisoformat(guardado['expira']):
        messages.warning(request, 'Não dá mais para desfazer: o prazo de alguns minutos acabou.')
        return redirect(_voltar_seguro(request, 'home'))

    agora = timezone.localtime()
    restaurados, perdidos = [], 0
    for item in guardado['itens']:
        dados = dict(item, data=datetime.strptime(item['data'], '%Y-%m-%d').date())
        for antigo in ('unidades', 'vaga'):  # guardados por versões com equipamentos
            dados.pop(antigo, None)
        ambiente = Ambiente.objects.filter(pk=dados['ambiente_id']).first()
        chave = (dados['data'], dados['ambiente_id'], dados['horario_id'])
        ocupado = ambiente is None or chave in reservados([chave[0]], [chave[1]], [chave[2]])
        horario = Horario.objects.filter(pk=dados['horario_id']).first()
        passou = horario is None or dados['data'] < agora.date() or (
            dados['data'] == agora.date() and horario_passou(horario, agora.time()))
        if ocupado or passou:
            perdidos += 1
            continue
        try:
            with transaction.atomic():
                restaurados.append(Agendamento.objects.create(**dados))
        except IntegrityError:
            perdidos += 1  # alguém reservou o mesmo horário agora há pouco

    motivos = 'o horário foi ocupado por outra pessoa ou já passou'
    if restaurados:
        historico.registrar(Agendamento.objects.com_relacionados().filter(pk__in=[a.pk for a in restaurados]),
                            HistoricoReserva.RESTAURADA, request.user, 'Exclusão desfeita')
        texto = 'Reserva restaurada.' if len(restaurados) == 1 else f'{len(restaurados)} reservas restauradas.'
        if perdidos:
            texto += f' {perdidos} não puderam voltar: {motivos}.'
        messages.success(request, texto)
        avisos.avisar_restauracao(restaurados, request.user)
    else:
        messages.warning(request, f'Não foi possível desfazer: {motivos}.')
    return redirect(_voltar_seguro(request, 'home'))


@login_required
def editar_agendamento(request, pk):
    agendamento = get_object_or_404(Agendamento.objects.com_relacionados(), pk=pk)
    if not pode_alterar(request.user, agendamento):
        raise PermissionDenied('Você não tem permissão para editar esta reserva.')
    # ?parcial=1: a página Reservas pede só o conteúdo da janela de edição
    parcial = request.GET.get('parcial') == '1'
    if agendamento.ja_passou:
        if parcial:
            return JsonResponse({'erro': 'Reservas que já aconteceram não podem ser editadas.'}, status=409)
        messages.warning(request, 'Reservas que já aconteceram não podem ser editadas.')
        return redirect('historico')

    # Resumo guardado antes da validação, que altera a instância com os dados enviados
    resumo = {
        'data': agendamento.data,
        'horario': str(agendamento.horario),
        'ambiente': agendamento.ambiente.nome,
        'professor': agendamento.professor,
    }
    # De onde a pessoa veio (ex.: a grade de disponibilidade), para voltar depois de salvar
    voltar = request.GET.get('voltar', '')
    if not url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        voltar = reverse('home')

    antes = _antes_da_edicao(agendamento)
    form = AgendamentoForm(request.POST or None, instance=agendamento, usuario=request.user)
    if request.method == 'POST':
        if form.is_valid():
            salvo, motivo, virou_pedido = _gravar_edicao(request, form, antes)
            if motivo:
                # Outra pessoa reservou esse horário enquanto a pessoa editava
                form.add_error(None, motivo)
                if not parcial:
                    messages.error(request, motivo)
                return _render_edicao(request, form, agendamento, resumo, voltar, parcial)
            if virou_pedido:
                messages.info(request, MENSAGEM_PEDIDO)
            else:
                messages.success(request, 'Reserva atualizada.')
            if parcial:
                return JsonResponse({'ok': True})
            return redirect(voltar)
        # Os erros aparecem junto dos campos; aqui só um aviso geral no topo (na janela, ele vem nela)
        if not parcial:
            messages.error(request, 'Não foi possível salvar. Confira os campos destacados.')

    return _render_edicao(request, form, agendamento, resumo, voltar, parcial)


@login_required
@require_POST
def edicao_rapida(request, pk):
    """Agenda clássica, "como numa planilha": muda Turma e Aula (e, para o administrador, o professor)
    de uma reserva digitando na própria célula. Mesmas regras de "Alterar reserva"; o resto fica como está.
    Responde em JSON: os dados novos para a célula, ou o motivo para a célula mostrar."""
    agendamento = Agendamento.objects.com_relacionados().filter(pk=pk).first()
    if agendamento is None:
        return JsonResponse({'ok': False, 'erro': 'Esta reserva não existe mais. Recarregue a página.'}, status=404)
    if not pode_alterar(request.user, agendamento):
        return JsonResponse({'ok': False, 'erro': 'Você não tem permissão para editar esta reserva.'}, status=403)
    if agendamento.ja_passou:
        return JsonResponse({'ok': False, 'erro': 'Reservas que já aconteceram não podem ser editadas.'}, status=409)
    dados = {
        'data': agendamento.data.isoformat(), 'ambiente': agendamento.ambiente_id, 'horario': agendamento.horario_id,
        'observacao': agendamento.observacao,
        'turma': request.POST.get('turma', ''), 'aula': request.POST.get('aula', ''),
        # Em branco, o professor continua o mesmo ("para" só vale para o administrador)
        'para': request.POST.get('para') or agendamento.usuario_id,
    }
    antes = _antes_da_edicao(agendamento)
    form = AgendamentoForm(dados, instance=agendamento, usuario=request.user)
    if not form.is_valid():
        if getattr(form, 'pede_confirmar_simultaneo', False):
            erro = 'Esta turma (ou o professor) já está em outro ambiente neste horário. Use "Ocupado" para alterar na janela.'
        else:
            erros = [str(e) for campo in form.errors.values() for e in campo]
            erro = erros[0] if erros else 'Não deu para salvar.'
        return JsonResponse({'ok': False, 'erro': erro}, status=400)
    salvo, motivo, _virou_pedido = _gravar_edicao(request, form, antes)
    if motivo:
        return JsonResponse({'ok': False, 'erro': motivo}, status=409)
    transferida = salvo.usuario_id != antes['dono'].pk
    return JsonResponse({
        'ok': True,
        'id': salvo.pk,
        'minha': salvo.usuario_id == request.user.pk,
        'prof_id': salvo.usuario_id,
        'professor': nome_curto(salvo.professor or nome_exibicao(salvo.usuario)),
        'turma': str(salvo.turma),
        'turma_id': salvo.turma_id,
        'aula': salvo.aula,
        'mensagem': f'Reserva passada para {nome_exibicao(salvo.usuario)}.' if transferida else 'Reserva atualizada.',
    })


def _render_edicao(request, form, agendamento, resumo, voltar, parcial):
    contexto = {
        'form': form, 'agendamento': agendamento, 'resumo': resumo, 'voltar': voltar,
        'historico': agendamento.historico.all()[:20],
        # Botão "Cancelar horário" no card de edição
        'pode_excluir': pode_excluir(request.user, agendamento),
    }
    if parcial:
        resposta = render(request, 'agendamentos/partials/editar_janela.html', contexto,
                          status=400 if request.method == 'POST' else 200)
        resposta['X-Janela-Editar'] = '1'
        return resposta
    return render(request, 'agendamentos/editar.html', contexto)


def _antes_da_edicao(agendamento):
    """O que a edição compara depois de salvar (aviso, histórico, dono e lugar), guardado antes da validação"""
    return {
        'descricao': avisos.descrever(agendamento),
        'retrato': historico.retrato(agendamento),
        'dono': agendamento.usuario,
        'lugar': (agendamento.data, agendamento.ambiente_id, agendamento.horario_id),
    }


def _gravar_edicao(request, form, antes):
    """Grava a edição já validada: troca de professor, pedido de aprovação, histórico e avisos.

    Usada pela página/janela de edição e pela Agenda clássica (edicao_rapida).
    Devolve (reserva salva, motivo de não ter salvo ou None, virou pedido)."""
    salvo = form.save(commit=False)
    novo_dono = form.cleaned_data.get('para')
    dono_antes = antes['dono']
    if novo_dono and novo_dono != dono_antes:
        # O administrador passou a reserva para outro professor
        salvo.usuario = novo_dono
        salvo.professor = nome_exibicao(novo_dono)
    virou_pedido = False
    if antes['lugar'] != (salvo.data, salvo.ambiente_id, salvo.horario_id):
        from ..prazo_reserva import precisa_aprovacao
        virou_pedido = precisa_aprovacao(request.user, salvo.data, salvo.horario)
        salvo.aguardando_aprovacao = virou_pedido
    motivo = _salvar_edicao(salvo)
    if motivo:
        return salvo, motivo, False
    salvo = Agendamento.objects.com_relacionados().get(pk=salvo.pk)
    if virou_pedido:
        from ..services.pedidos import avisar_novos
        avisar_novos([salvo])
    mudancas = historico.diferencas(antes['retrato'], historico.retrato(salvo))
    transferida = bool(novo_dono and novo_dono != dono_antes)
    if mudancas or transferida:
        historico.registrar([salvo], HistoricoReserva.TRANSFERIDA if transferida else HistoricoReserva.ALTERADA,
                            request.user, mudancas)
    if transferida:
        avisos.avisar_transferencia(dono_antes, salvo, request.user)
        avisos.avisar_criacao(novo_dono, [salvo], request.user)
    else:
        avisos.avisar_alteracao(salvo.usuario, antes['descricao'], salvo, request.user)
    return salvo, None, virou_pedido


def _salvar_edicao(salvo):
    """Grava a edição. Se outra pessoa reservou o horário nesse meio-tempo, devolve o motivo"""
    try:
        with transaction.atomic():
            salvo.save()
    except IntegrityError:
        return (f'{salvo.ambiente} acabou de ser reservado por outra pessoa em {salvo.data:%d/%m}, '
                f'{salvo.horario.inicio:%H:%M}. Escolha outro horário.')
    return None


DETALHE_NAO_USOU = 'Cancelada depois da aula: registrada como "Não utilizado"'


def _cancelar(request, reservas, detalhes=''):
    """Cancela reservas: as que já terminaram ficam no histórico como "Não usei";
    as outras são excluídas (com "Desfazer" e aviso ao dono). Devolve (marcadas, excluidas)."""
    passadas = [r for r in reservas if r.ja_passou]
    excluir = [r for r in reservas if not r.ja_passou]
    if passadas:
        Agendamento.objects.filter(pk__in=[r.pk for r in passadas]).update(
            uso=Agendamento.NAO_USOU, uso_em=timezone.now(), uso_por=request.user)
        historico.registrar(passadas, HistoricoReserva.ALTERADA, request.user, DETALHE_NAO_USOU)
    if excluir:
        _guardar_para_desfazer(request, excluir)
        historico.registrar(excluir, HistoricoReserva.EXCLUIDA, request.user, detalhes)
        Agendamento.objects.filter(pk__in=[a.pk for a in excluir]).delete()
        avisos.avisar_exclusao(excluir, request.user)
    return passadas, excluir


def _mensagem_do_cancelamento(passadas, excluidas, sufixo=''):
    """Texto do aviso; o "Desfazer" só aparece quando algo foi excluído"""
    partes = []
    if excluidas:
        partes.append(f'{plural(len(excluidas), "horário cancelado", "horários cancelados")}{sufixo}.'
                      if len(excluidas) > 1 or sufixo else 'Horário cancelado.')
    if passadas:
        partes.append('A aula já tinha terminado: ficou registrada como "Não utilizado".' if len(passadas) == 1 else
                      f'{len(passadas)} aulas já tinham terminado: ficaram registradas como "Não utilizado".')
    return ' '.join(partes)


@login_required
def deletar_agendamento(request, pk):
    agendamento = get_object_or_404(Agendamento.objects.com_relacionados(), pk=pk)
    if not pode_alterar(request.user, agendamento):
        raise PermissionDenied('Você não tem permissão para cancelar este horário.')
    if not pode_excluir(request.user, agendamento):
        raise PermissionDenied('Reservas que já aconteceram fazem parte do histórico e só a coordenação pode cancelá-las.')

    restantes_serie = Agendamento.objects.none()
    if agendamento.serie:
        # A série nunca leva junto o que já aconteceu: só a reserva escolhida e as futuras
        restantes_serie = Agendamento.objects.com_relacionados().filter(
            serie=agendamento.serie, data__gte=agendamento.data,
        ).futuros() | Agendamento.objects.com_relacionados().filter(pk=agendamento.pk)

    if request.method == 'POST':
        serie = request.POST.get('serie') == '1' and agendamento.serie
        escolhidos = list(restantes_serie.distinct()) if serie else [agendamento]
        # A aula que já terminou não some: fica como "Não usei" (docs/REGRAS.md, 4.5)
        passadas, excluidos = _cancelar(request, escolhidos, 'Série a partir desta data' if len(escolhidos) > 1 else '')
        mensagem = _mensagem_do_cancelamento(passadas, excluidos, ' da série' if serie else '')
        if requisicao_ajax(request):
            return JsonResponse({'status': 'success', 'message': mensagem, 'nao_usou': [r.pk for r in passadas]})
        # A mensagem traz o botão "Desfazer" quando algo foi excluído (ver partials/mensagens.html)
        messages.success(request, mensagem, extra_tags='desfazer' if excluidos else '')
        return redirect(_voltar_seguro(request, 'home'))

    return render(request, 'agendamentos/confirmar_exclusao.html', {
        'agendamento': agendamento,
        'total_serie': restantes_serie.distinct().count(),
    })


def _professores_para_lote():
    from django.contrib.auth.models import User
    from django.conf import settings
    return list(User.objects.filter(is_active=True).filter(
        Q(is_superuser=True) | Q(groups__name=settings.GRUPO_PROFESSORES)).distinct().order_by('first_name', 'last_name', 'email'))


@login_required
@require_POST
def acoes_em_lote(request):
    """Administrador: excluir várias reservas de uma vez ou passá-las para outro professor"""
    if not request.user.is_superuser:
        raise PermissionDenied('Só a Tecnologia Educacional faz ações em lote.')
    ids = {int(n) for valor in request.POST.getlist('ids') for n in valor.split(',') if n.strip().isdigit()}
    reservas = list(Agendamento.objects.com_relacionados().filter(pk__in=ids))
    voltar = _voltar_seguro(request, 'home')
    if not reservas:
        messages.warning(request, 'Nenhuma reserva selecionada.')
        return redirect(voltar)

    acao = request.POST.get('acao')
    if acao == 'excluir':
        passadas, excluidas = _cancelar(request, reservas, 'Exclusão em lote')
        messages.success(request, _mensagem_do_cancelamento(passadas, excluidas),
                         extra_tags='desfazer' if excluidas else '')
    elif acao == 'transferir':
        novo = next((u for u in _professores_para_lote() if str(u.pk) == request.POST.get('para')), None)
        if novo is None:
            messages.error(request, 'Escolha para qual professor passar as reservas.')
            return redirect(voltar)
        # Só as que ainda vão acontecer mudam de dono; as passadas ficam no histórico como estão
        mudam = [r for r in reservas if not r.ja_passou and r.usuario_id != novo.pk]
        antigos = {}
        for reserva in mudam:
            antigos.setdefault(reserva.usuario, []).append(reserva)
            reserva.usuario, reserva.professor = novo, nome_exibicao(novo)
        Agendamento.objects.bulk_update(mudam, ['usuario', 'professor'])
        if mudam:
            historico.registrar(mudam, HistoricoReserva.TRANSFERIDA, request.user, f'Passada para {nome_exibicao(novo)} (em lote)')
            avisos.avisar_criacao(novo, mudam, request.user)
            for antigo, lista in antigos.items():
                if antigo is not None:
                    avisos.avisar_transferencia_lote(antigo, lista, novo, request.user)
        puladas = len(reservas) - len(mudam)
        messages.success(request, f'{plural(len(mudam), "reserva passada", "reservas passadas")} para {nome_exibicao(novo)}.'
                         + (f' {plural(puladas, "ficou como estava", "ficaram como estavam")} (já passou ou já era dele).' if puladas else ''))
    else:
        messages.error(request, 'Ação desconhecida.')
    return redirect(voltar)
