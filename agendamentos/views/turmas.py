"""Tela de turmas e segmentos (só superusuário)"""

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..forms_turmas import SegmentoForm, TurmaForm, VariasTurmasForm, _anos_letivos
from ..models import Segmento, Turma
from ..utils import exibir_erros_formulario, normalizar_texto, plural
from .usuarios import superusuario_obrigatorio

SITUACOES = [('', 'Ativas'), ('inativas', 'Inativas'), ('todas', 'Todas')]


@superusuario_obrigatorio
def lista_turmas(request):
    situacao = request.GET.get('situacao', '')
    segmento = request.GET.get('segmento', '')
    busca = request.GET.get('busca', '').strip()
    atual = timezone.localdate().year
    ano = request.GET.get('ano', str(atual))
    ano = int(ano) if ano.isdigit() else atual

    turmas = Turma.objects.select_related('segmento', 'sala').annotate(
        total_reservas=Count('agendamentos'),
        reservas_futuras=Count('agendamentos', filter=Q(agendamentos__data__gte=timezone.localdate())),
    ).order_by('segmento__ordem', 'nome')
    if situacao == 'inativas':
        turmas = turmas.filter(ativo=False)
    elif situacao != 'todas':
        situacao = ''
        turmas = turmas.filter(ativo=True)
    turmas = turmas.filter(ano=ano)
    if segmento.isdigit():
        turmas = turmas.filter(segmento_id=segmento)
    if busca:
        termo = normalizar_texto(busca)
        turmas = turmas.filter(pk__in=[t.pk for t in Turma.objects.only('pk', 'nome') if termo in normalizar_texto(t.nome)])

    paginador = Paginator(turmas, 50)
    destaque = request.GET.get('destaque', '')
    destaque = int(destaque) if destaque.isdigit() else None
    numero_pagina = request.GET.get('page')
    if destaque and not numero_pagina:
        # Abre direto na página em que a turma destacada está
        pks = list(turmas.values_list('pk', flat=True))
        if destaque in pks:
            numero_pagina = pks.index(destaque) // paginador.per_page + 1
    return render(request, 'agendamentos/turmas/lista.html', {
        'pagina': paginador.get_page(numero_pagina),
        'destaque': destaque,
        'segmentos': Segmento.objects.all(),
        'situacoes': SITUACOES,
        'situacao': situacao,
        'segmento': segmento,
        'busca': busca,
        'total_inativas': Turma.objects.filter(ativo=False, ano=ano).count(),
        'ano': ano,
        'anos': _anos_letivos(),
        'proximo_ano': ano + 1,
        'faltam_no_proximo': Turma.objects.filter(ano=ano, ativo=True).exclude(
            nome__in=Turma.objects.filter(ano=ano + 1).values('nome')).count(),
    })


@superusuario_obrigatorio
def varias_turmas(request):
    form = VariasTurmasForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            segmento, ano = form.cleaned_data['segmento'], form.cleaned_data['ano']
            existentes = {n.lower() for n in Turma.objects.filter(ano=ano).values_list('nome', flat=True)}
            novas = [n for n in form.cleaned_data['nomes'] if n.lower() not in existentes]
            Turma.objects.bulk_create([Turma(nome=n, ano=ano, segmento=segmento) for n in novas])
            ignoradas = len(form.cleaned_data['nomes']) - len(novas)
            texto = f'{plural(len(novas), "turma cadastrada", "turmas cadastradas")} em {segmento} {ano}.'
            if ignoradas:
                texto += f' {plural(ignoradas, "já existia e foi ignorada", "já existiam e foram ignoradas")}.'
            messages.success(request, texto)
            return redirect(f"{reverse('lista_turmas')}?ano={ano}&segmento={segmento.pk}")
        exibir_erros_formulario(request, form)
    return render(request, 'agendamentos/turmas/varias.html', {'form': form})


@superusuario_obrigatorio
@require_POST
def copiar_turmas(request):
    """Copia as turmas ativas de um ano para o seguinte (virada do ano letivo)"""
    origem = request.POST.get('ano', '')
    if not origem.isdigit():
        return redirect('lista_turmas')
    origem = int(origem)
    destino = origem + 1
    existentes = set(Turma.objects.filter(ano=destino).values_list('nome', flat=True))
    antigas = [t for t in Turma.objects.filter(ano=origem, ativo=True) if t.nome not in existentes]
    novas = [Turma(nome=t.nome, ano=destino, segmento_id=t.segmento_id, sala_id=t.sala_id) for t in antigas]
    Turma.objects.bulk_create(novas)
    # Quem estava ligado à turma antiga fica ligado à nova do mesmo nome
    # (busca de novo: no MySQL o bulk_create não devolve os números das turmas criadas)
    novas_por_nome = {t.nome: t for t in Turma.objects.filter(ano=destino, nome__in=[t.nome for t in antigas])}
    for antiga in antigas:
        perfis = list(antiga.perfis.all())
        if perfis and antiga.nome in novas_por_nome:
            novas_por_nome[antiga.nome].perfis.add(*perfis)
    messages.success(request, f'{plural(len(novas), "turma copiada", "turmas copiadas")} de {origem} para {destino}. '
                              f'As reservas de {destino} já usam as turmas novas; as de {origem} continuam com as antigas.')
    return redirect(f"{reverse('lista_turmas')}?ano={destino}")


@superusuario_obrigatorio
def editar_turma(request, pk=None):
    turma = get_object_or_404(Turma, pk=pk) if pk else None
    inicial = {}
    if not turma and request.GET.get('segmento', '').isdigit():
        inicial['segmento'] = request.GET['segmento']
    if not turma:
        inicial['ano'] = int(request.GET['ano']) if request.GET.get('ano', '').isdigit() else timezone.localdate().year
    form = TurmaForm(request.POST or None, instance=turma, initial=inicial)
    if request.method == 'POST':
        if form.is_valid():
            salva = form.save()
            messages.success(request, f'Turma "{salva.nome}" salva.')
            if 'salvar_e_nova' in request.POST:
                return redirect(f"{request.path}?segmento={salva.segmento_id}&ano={salva.ano}")
            # Volta para a lista do segmento dela, na página certa, com a linha destacada
            situacao = '' if salva.ativo else '&situacao=todas'
            return redirect(f"{reverse('lista_turmas')}?ano={salva.ano}&segmento={salva.segmento_id}"
                            f"{situacao}&destaque={salva.pk}#turma-{salva.pk}")
        exibir_erros_formulario(request, form)
    return render(request, 'agendamentos/turmas/form.html', {
        'form': form, 'turma': turma,
        'total_reservas': turma.agendamentos.count() if turma else 0,
    })


@superusuario_obrigatorio
@require_POST
def alternar_turma(request, pk):
    """Ativa ou desativa a turma (desativar não mexe nas reservas já feitas)"""
    turma = get_object_or_404(Turma, pk=pk)
    turma.ativo = not turma.ativo
    turma.save(update_fields=['ativo'])
    if turma.ativo:
        messages.success(request, f'Turma "{turma.nome}" ativada: já aparece na nova reserva.')
    else:
        messages.success(request, f'Turma "{turma.nome}" desativada. As reservas dela continuam no histórico.')
    return redirect(request.POST.get('voltar') if str(request.POST.get('voltar', '')).startswith('/turmas/') else 'lista_turmas')


@superusuario_obrigatorio
def excluir_turma(request, pk):
    turma = get_object_or_404(Turma, pk=pk)
    total = turma.agendamentos.count()
    if total:
        messages.error(request, f'"{turma.nome}" tem {plural(total, "reserva")} e não pode ser excluída. Desative a turma.')
        return redirect('editar_turma', pk=turma.pk)
    if request.method == 'POST':
        turma.delete()
        messages.success(request, f'Turma "{turma.nome}" excluída.')
        return redirect('lista_turmas')
    return render(request, 'agendamentos/turmas/excluir.html', {'objeto': turma, 'tipo': 'turma'})


@superusuario_obrigatorio
def lista_segmentos(request):
    segmentos = Segmento.objects.annotate(
        total_turmas=Count('turmas', filter=Q(turmas__ativo=True), distinct=True),
        total_reservas=Count('turmas__agendamentos', distinct=True),
    )
    return render(request, 'agendamentos/turmas/segmentos.html', {'segmentos': segmentos})


@superusuario_obrigatorio
def editar_segmento(request, pk=None):
    segmento = get_object_or_404(Segmento, pk=pk) if pk else None
    form = SegmentoForm(request.POST or None, instance=segmento)
    if request.method == 'POST':
        if form.is_valid():
            salvo = form.save()
            messages.success(request, f'Segmento "{salvo.nome}" salvo.')
            return redirect('lista_segmentos')
        exibir_erros_formulario(request, form)
    return render(request, 'agendamentos/turmas/segmento_form.html', {'form': form, 'segmento': segmento})


@superusuario_obrigatorio
def excluir_segmento(request, pk):
    segmento = get_object_or_404(Segmento, pk=pk)
    total = segmento.turmas.count()
    if total:
        messages.error(request, f'"{segmento.nome}" tem {plural(total, "turma")} e não pode ser excluído. Desative o segmento.')
        return redirect('editar_segmento', pk=segmento.pk)
    if request.method == 'POST':
        segmento.delete()
        messages.success(request, f'Segmento "{segmento.nome}" excluído.')
        return redirect('lista_segmentos')
    return render(request, 'agendamentos/turmas/excluir.html', {'objeto': segmento, 'tipo': 'segmento'})
