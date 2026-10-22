"""Tela Configurações (só superusuário): as regras que antes só mudavam no .env"""

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..config import regras, regras_do_env
from ..forms_config import AmbienteForm, ConfiguracaoForm
from ..models import Agendamento, Ambiente, Configuracao, Horario
from ..utils import exibir_erros_formulario
from .usuarios import superusuario_obrigatorio


def _configuracao_atual():
    """A linha salva ou, se a tela nunca foi salva, uma nova com os valores do .env"""
    salva = Configuracao.objects.filter(pk=1).first()
    if salva:
        return salva, True
    env = regras_do_env()
    return Configuracao(
        reserva_max_dias=env.reserva_max_dias,
        horario_bloqueia_ao_iniciar=env.horario_bloqueia_ao_iniciar,
        dias_fechados=','.join(str(d) for d in env.dias_fechados),
        ambiente_padrao=Ambiente.objects.filter(codigo=env.ambiente_padrao).first(),
        cadastro_dominios=', '.join(env.cadastro_dominios),
        agenda_publica=env.agenda_publica,
        noturno_ativo=env.noturno_ativo,
        lembrete_vespera=env.lembrete_vespera,
    ), False


@superusuario_obrigatorio
def configuracoes(request):
    config, salva = _configuracao_atual()
    form = ConfiguracaoForm(request.POST or None, instance=config)
    if request.method == 'POST':
        if form.is_valid():
            noturno_antes = regras().noturno_ativo
            config = form.save(commit=False)
            config.atualizado_por = request.user
            config.save()
            messages.success(request, 'Configurações salvas. Já valem para as próximas reservas.')
            if noturno_antes and not config.noturno_ativo:
                noite = Agendamento.objects.futuros().filter(horario__turno=Horario.NOTURNO).count()
                if noite:
                    messages.warning(request, f'Turno da noite desligado. Já existem {noite} reserva(s) futuras à noite: '
                                              'elas continuam valendo e aparecem em Reservas.')
            return redirect('configuracoes')
        exibir_erros_formulario(request, form)
    return render(request, 'agendamentos/configuracoes.html', {'form': form, 'config': config, 'salva': salva})


@superusuario_obrigatorio
def manutencao(request):
    """Aba "Backup e administração" de Configurações"""
    return render(request, 'agendamentos/manutencao.html')


@superusuario_obrigatorio
def lista_ambientes(request, pk=None):
    """Aba "Ambientes" de Configurações: criar, renomear, desativar e reativar"""
    editando = get_object_or_404(Ambiente, pk=pk) if pk else None
    form = AmbienteForm(request.POST or None, instance=editando)
    if request.method == 'POST':
        if form.is_valid():
            ambiente = form.save()
            messages.success(request, f'{ambiente.nome} {"atualizado" if editando else "criado"}.')
            return redirect('lista_ambientes')
        exibir_erros_formulario(request, form)
    hoje = timezone.localdate()
    ambientes = Ambiente.objects.annotate(
        reservas_futuras=Count('agendamentos', filter=Q(agendamentos__data__gte=hoje)),
    ).order_by('-ativo', 'nome')
    return render(request, 'agendamentos/ambientes.html', {
        'form': form, 'editando': editando, 'ambientes': ambientes, 'padrao': regras().ambiente_padrao,
    })


@superusuario_obrigatorio
@require_POST
def alternar_ambiente(request, pk):
    ambiente = get_object_or_404(Ambiente, pk=pk)
    if ambiente.ativo and Ambiente.objects.filter(ativo=True).count() == 1:
        messages.error(request, 'Precisa haver pelo menos um ambiente ativo.')
        return redirect('lista_ambientes')
    ambiente.ativo = not ambiente.ativo
    ambiente.save(update_fields=['ativo'])
    if ambiente.ativo:
        messages.success(request, f'{ambiente.nome} voltou a aparecer para reservas.')
    else:
        futuras = Agendamento.objects.filter(ambiente=ambiente, data__gte=timezone.localdate()).count()
        texto = f'{ambiente.nome} desativado: não aparece mais para novas reservas.'
        if futuras:
            texto += f' As {futuras} reserva(s) futuras dele continuam valendo.'
        if ambiente.codigo == regras().ambiente_padrao:
            texto += ' Ele era o ambiente padrão: escolha outro na aba Regras.'
        messages.warning(request, texto)
    return redirect('lista_ambientes')
