"""Tela de turmas e segmentos (só superusuário)"""

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..forms_turmas import SegmentoForm, TurmaForm
from ..models import Segmento, Turma
from ..utils import exibir_erros_formulario, normalizar_texto
from .usuarios import superusuario_obrigatorio

SITUACOES = [('', 'Ativas'), ('inativas', 'Inativas'), ('todas', 'Todas')]


@superusuario_obrigatorio
def lista_turmas(request):
    situacao = request.GET.get('situacao', '')
    segmento = request.GET.get('segmento', '')
    busca = request.GET.get('busca', '').strip()

    turmas = Turma.objects.select_related('segmento').annotate(
        total_reservas=Count('agendamentos'),
        reservas_futuras=Count('agendamentos', filter=Q(agendamentos__data__gte=timezone.localdate())),
    ).order_by('segmento__ordem', 'nome')
    if situacao == 'inativas':
        turmas = turmas.filter(ativo=False)
    elif situacao != 'todas':
        situacao = ''
        turmas = turmas.filter(ativo=True)
    if segmento.isdigit():
        turmas = turmas.filter(segmento_id=segmento)
    if busca:
        termo = normalizar_texto(busca)
        turmas = turmas.filter(pk__in=[t.pk for t in Turma.objects.only('pk', 'nome') if termo in normalizar_texto(t.nome)])

    return render(request, 'agendamentos/turmas/lista.html', {
        'pagina': Paginator(turmas, 50).get_page(request.GET.get('page')),
        'segmentos': Segmento.objects.all(),
        'situacoes': SITUACOES,
        'situacao': situacao,
        'segmento': segmento,
        'busca': busca,
        'total_inativas': Turma.objects.filter(ativo=False).count(),
    })


@superusuario_obrigatorio
def editar_turma(request, pk=None):
    turma = get_object_or_404(Turma, pk=pk) if pk else None
    inicial = {}
    if not turma and request.GET.get('segmento', '').isdigit():
        inicial['segmento'] = request.GET['segmento']
    form = TurmaForm(request.POST or None, instance=turma, initial=inicial)
    if request.method == 'POST':
        if form.is_valid():
            salva = form.save()
            messages.success(request, f'Turma "{salva.nome}" salva.')
            if 'salvar_e_nova' in request.POST:
                return redirect(f"{request.path}?segmento={salva.segmento_id}")
            return redirect('lista_turmas')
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
        messages.error(request, f'"{turma.nome}" tem {total} reserva(s) e não pode ser excluída. Desative a turma.')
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
        messages.error(request, f'"{segmento.nome}" tem {total} turma(s) e não pode ser excluído. Desative o segmento.')
        return redirect('editar_segmento', pk=segmento.pk)
    if request.method == 'POST':
        segmento.delete()
        messages.success(request, f'Segmento "{segmento.nome}" excluído.')
        return redirect('lista_segmentos')
    return render(request, 'agendamentos/turmas/excluir.html', {'objeto': segmento, 'tipo': 'segmento'})
