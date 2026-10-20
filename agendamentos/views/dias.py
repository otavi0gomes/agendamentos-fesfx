"""Tela "Dias sem aula" (só superusuário): feriados, recessos e férias"""

from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..forms_turmas import DiasSemAulaForm
from ..models import Agendamento, DiaSemAula
from ..utils import exibir_erros_formulario
from .usuarios import superusuario_obrigatorio


@superusuario_obrigatorio
def lista_dias_sem_aula(request):
    form = DiasSemAulaForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            datas = form.datas()
            for data in datas:
                DiaSemAula.objects.update_or_create(data=data, defaults={'descricao': form.cleaned_data['descricao']})
            texto = f'{len(datas)} dias marcados sem aula.' if len(datas) > 1 else 'Dia marcado sem aula.'
            reservas = Agendamento.objects.filter(data__in=datas).count()
            if reservas:
                messages.warning(request, f'{texto} Atenção: já existem {reservas} reserva(s) nesses dias. '
                                          'Elas não foram apagadas; confira e avise os professores.')
            else:
                messages.success(request, texto)
            return redirect('lista_dias_sem_aula')
        exibir_erros_formulario(request, form)

    hoje = timezone.localdate()
    mostrar_anteriores = request.GET.get('anteriores') == '1'
    dias = list(DiaSemAula.objects.all() if mostrar_anteriores else DiaSemAula.objects.filter(data__gte=hoje))
    reservas = dict(
        Agendamento.objects.filter(data__in=[d.data for d in dias])
        .values('data').annotate(n=Count('pk')).values_list('data', 'n')
    )
    return render(request, 'agendamentos/dias/lista.html', {
        'form': form,
        'linhas': [{'dia': dia, 'reservas': reservas.get(dia.data, 0)} for dia in dias],
        'mostrar_anteriores': mostrar_anteriores,
        'total_anteriores': DiaSemAula.objects.filter(data__lt=hoje).count(),
    })


@superusuario_obrigatorio
@require_POST
def excluir_dia_sem_aula(request, pk):
    dia = get_object_or_404(DiaSemAula, pk=pk)
    dia.delete()
    messages.success(request, f'{dia.data:%d/%m/%Y} volta a ter aula.')
    return redirect('lista_dias_sem_aula')
