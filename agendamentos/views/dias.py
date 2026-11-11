"""Tela "Dias sem aula" (só superusuário): feriados, recessos e férias"""

from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..forms_turmas import DiasSemAulaForm
from ..models import Agendamento, DiaSemAula, HistoricoReserva
from ..services import avisos, historico
from ..utils import exibir_erros_formulario, plural
from .usuarios import superusuario_obrigatorio


@superusuario_obrigatorio
def lista_dias_sem_aula(request):
    form = DiasSemAulaForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            datas = form.datas()
            ambiente = form.cleaned_data.get('ambiente')
            for data in datas:
                DiaSemAula.objects.update_or_create(data=data, ambiente=ambiente,
                                                    defaults={'descricao': form.cleaned_data['descricao']})
            if ambiente:
                # Sem "bloqueado/bloqueada": o nome do ambiente pode ser masculino ou feminino
                texto = (f'Bloqueio salvo: {ambiente.nome} em {len(datas)} dias.' if len(datas) > 1
                         else f'Bloqueio salvo: {ambiente.nome} em {datas[0]:%d/%m/%Y}.')
            else:
                texto = f'{len(datas)} dias marcados sem aula.' if len(datas) > 1 else 'Dia marcado sem aula.'
            # As reservas desses dias são canceladas (fica o histórico) e cada professor recebe um e-mail
            # Só as que ainda não terminaram: o que já aconteceu é histórico e continua
            reservas = Agendamento.objects.com_relacionados().filter(data__in=datas).futuros()
            if ambiente:
                reservas = reservas.filter(ambiente=ambiente)
            reservas = list(reservas)
            if reservas:
                motivo = form.cleaned_data['descricao']
                historico.registrar(reservas, HistoricoReserva.EXCLUIDA, request.user, f'Dia sem aula: {motivo}')
                Agendamento.objects.filter(pk__in=[r.pk for r in reservas]).delete()
                avisos.avisar_cancelamento_dia_sem_aula(reservas, motivo, sugerir_outros=bool(ambiente))
                messages.warning(request, f'{texto} {plural(len(reservas), "reserva foi cancelada", "reservas foram canceladas")}, '
                                          'e os professores receberam um e-mail.')
            else:
                messages.success(request, texto)
            return redirect('lista_dias_sem_aula')
        exibir_erros_formulario(request, form)

    hoje = timezone.localdate()
    mostrar_anteriores = request.GET.get('anteriores') == '1'
    dias = DiaSemAula.objects.select_related('ambiente')
    dias = list(dias if mostrar_anteriores else dias.filter(data__gte=hoje))
    # Reservas em cada dia: na escola toda, ou só no ambiente bloqueado
    por_ambiente = {}
    for data, amb, n in (Agendamento.objects.filter(data__in=[d.data for d in dias])
                         .values('data', 'ambiente').annotate(n=Count('pk')).values_list('data', 'ambiente', 'n')):
        por_ambiente[(data, amb)] = n
        por_ambiente[(data, None)] = por_ambiente.get((data, None), 0) + n
    return render(request, 'agendamentos/dias/lista.html', {
        'form': form,
        'linhas': [{'dia': dia, 'reservas': por_ambiente.get((dia.data, dia.ambiente_id), 0)} for dia in dias],
        'mostrar_anteriores': mostrar_anteriores,
        'total_anteriores': DiaSemAula.objects.filter(data__lt=hoje).count(),
    })


@superusuario_obrigatorio
@require_POST
def excluir_dia_sem_aula(request, pk):
    dia = get_object_or_404(DiaSemAula, pk=pk)
    dia.delete()
    if dia.ambiente_id:
        messages.success(request, f'{dia.ambiente.nome} volta a abrir em {dia.data:%d/%m/%Y}.')
    else:
        messages.success(request, f'{dia.data:%d/%m/%Y} volta a ter aula.')
    return redirect('lista_dias_sem_aula')
