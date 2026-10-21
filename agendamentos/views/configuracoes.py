"""Tela Configurações (só superusuário): as regras que antes só mudavam no .env"""

from django.contrib import messages
from django.shortcuts import redirect, render

from ..config import regras, regras_do_env
from ..forms_config import ConfiguracaoForm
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
