"""Tela Configurações (só superusuário): as regras que antes só mudavam no .env"""

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from ..config import regras, regras_do_env
from ..forms_config import AmbienteForm, ConfiguracaoForm
from ..models import Agendamento, Ambiente, Configuracao, EventoSeguranca, Horario
from ..services import seguranca
from ..utils import exibir_erros_formulario, plural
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
        confirmar_uso_no_login=env.confirmar_uso_no_login,
        prazo_lista_espera=env.prazo_lista_espera,
        ligar_computadores=env.ligar_computadores,
        minutos_ligar_antes=env.minutos_ligar_antes,
        noturno_ativo=env.noturno_ativo,
        lembrete_vespera=env.lembrete_vespera,
        resumo_semanal=env.resumo_semanal,
        backup_por_email=env.backup_por_email,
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
                    messages.warning(request, f'Turno da noite desligado. Já existem {plural(noite, "reserva futura", "reservas futuras")} à noite: '
                                              'elas continuam valendo e aparecem em Reservas.')
            return redirect('configuracoes')
        exibir_erros_formulario(request, form)
    from django.conf import settings
    return render(request, 'agendamentos/configuracoes.html', {
        'form': form, 'config': config, 'salva': salva,
        # Ligar os computadores: só mostra se a chave existe (nunca o valor)
        'wol_chave': bool(getattr(settings, 'WOL_CHAVE', '')),
        'ambientes_com_computadores': Ambiente.objects.filter(ativo=True).exclude(computadores='').count(),
    })


@superusuario_obrigatorio
def manutencao(request):
    """Aba "Backup e administração" de Configurações"""
    return render(request, 'agendamentos/manutencao.html')


@superusuario_obrigatorio
def registro_seguranca(request):
    """Aba "Segurança" de Configurações: o registro de segurança, com busca e filtro"""
    from datetime import timedelta
    from django.core.paginator import Paginator
    eventos = EventoSeguranca.objects.select_related('usuario')
    busca = request.GET.get('busca', '').strip()
    tipo = request.GET.get('tipo', '').strip()
    if tipo in dict(EventoSeguranca.TIPOS):
        eventos = eventos.filter(tipo=tipo)
    else:
        tipo = ''
    if busca:
        eventos = eventos.filter(Q(alvo__icontains=busca) | Q(ip__icontains=busca) | Q(detalhe__icontains=busca)
                                 | Q(usuario__email__icontains=busca) | Q(usuario__first_name__icontains=busca)
                                 | Q(usuario__last_name__icontains=busca))
    alertas = EventoSeguranca.objects.filter(
        tipo__in=[EventoSeguranca.FALHA, EventoSeguranca.CODIGO_ERRADO],
        quando__gte=timezone.now() - timedelta(hours=24)).count()
    return render(request, 'agendamentos/registro_seguranca.html', {
        'pagina': Paginator(eventos, 50).get_page(request.GET.get('page')),
        'busca': busca, 'tipo': tipo, 'tipos': EventoSeguranca.TIPOS, 'alertas': alertas,
        'dias': EventoSeguranca.DIAS_GUARDADOS,
    })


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
            texto += (' A reserva futura dele continua valendo.' if futuras == 1
                      else f' As {futuras} reservas futuras dele continuam valendo.')
        if ambiente.codigo == regras().ambiente_padrao:
            texto += ' Ele era o ambiente padrão: escolha outro na aba Regras.'
        messages.warning(request, texto)
    return redirect('lista_ambientes')


def _endereco_da_porta(request, ambiente):
    """Endereço completo do QR: o SITE_URL do .env ou, sem ele, o endereço com que a página foi aberta"""
    from django.conf import settings
    caminho = reverse('porta_ambiente', args=[ambiente.codigo])
    return f'{settings.SITE_URL}{caminho}' if settings.SITE_URL else request.build_absolute_uri(caminho)


@superusuario_obrigatorio
def qr_ambiente(request, pk):
    """Placa para imprimir e colar na porta: nome do ambiente e um QR code que abre a Agenda dele"""
    import segno
    ambiente = get_object_or_404(Ambiente, pk=pk)
    endereco = _endereco_da_porta(request, ambiente)
    qr = segno.make(endereco, error='m')
    svg = qr.svg_inline(scale=10, border=2, svgclass='qr-porta', lineclass=None, omitsize=True, dark='#102646')
    # O SVG é gerado aqui pelo segno, sem nenhum dado digitado: pode ir sem escape
    svg = mark_safe(svg)  # nosec
    return render(request, 'agendamentos/qr_ambiente.html', {
        'ambiente': ambiente, 'endereco': endereco, 'svg': svg,
    })


# A página da porta mostra a reserva que vai começar até 15 minutos antes (o check só abre quando a aula começa)
MINUTOS_ANTES_DO_CHECK = 15


def _reserva_na_porta(usuario, ambiente):
    """A reserva da pessoa nesse ambiente acontecendo agora (ou começando em até 15 minutos)"""
    from datetime import datetime, timedelta
    agora = timezone.localtime()
    hoje = agora.date()
    reservas = (Agendamento.objects.com_relacionados()
                .filter(usuario=usuario, ambiente=ambiente, data=hoje, horario__fim__gt=agora.time())
                .order_by('horario__inicio'))
    for reserva in reservas:
        inicio = datetime.combine(hoje, reserva.horario.inicio)
        if inicio - timedelta(minutes=MINUTOS_ANTES_DO_CHECK) <= agora.replace(tzinfo=None):
            return reserva
    return None


def porta_ambiente(request, codigo):
    """Endereço do QR da porta (/a/CODIGO/): os horários daquele ambiente.

    Sem login, a página pública (Horários dos ambientes) já no ambiente, para ver sem entrar.
    Com login e uma reserva sua ali acontecendo agora, a página "Sua aula agora", com o check
    de uso (Estou aqui = Usei). Fora disso, a Agenda do dia (que pede o login antes).
    """
    from urllib.parse import urlencode
    from ..permissoes import pode_agendar
    ambiente = get_object_or_404(Ambiente, codigo=codigo, ativo=True)
    consulta = urlencode({'ambiente': ambiente.pk})
    if not request.user.is_authenticated and regras().agenda_publica:
        return redirect(f"{reverse('agenda_publica')}?{consulta}")
    if not request.user.is_authenticated:
        # Depois de entrar, volta para a porta: aí vê o check, se tiver aula ali agora
        return redirect(f"{reverse('login')}?{urlencode({'next': request.path})}")
    destino = f"{reverse('disponibilidade')}?{consulta}"
    reserva = _reserva_na_porta(request.user, ambiente) if pode_agendar(request.user) else None
    if reserva is None:
        return redirect(destino)
    return render(request, 'agendamentos/porta_ambiente.html', {
        'ambiente': ambiente,
        'reserva': reserva,
        'comecou': reserva.ja_comecou,
        'agenda': destino,
    })



def api_computadores_para_ligar(request):
    """Para o programa scripts/ligar_computadores.py (num computador da escola): o que ligar agora.

    Sem login; só responde com a chave WOL_CHAVE do .env no cabeçalho "Authorization: Bearer <chave>".
    Sem a chave configurada, o endereço não existe (404).
    """
    import hmac
    from django.conf import settings
    from django.http import Http404, JsonResponse
    from ..services import wol
    chave = getattr(settings, 'WOL_CHAVE', '')
    if not chave:
        raise Http404
    enviada = request.headers.get('Authorization', '').removeprefix('Bearer ').strip()
    if not hmac.compare_digest(enviada.encode(), chave.encode()):
        return JsonResponse({'erro': 'chave inválida'}, status=403)
    config = regras()
    return JsonResponse({
        'ligado': config.ligar_computadores,
        'minutos_antes': config.minutos_ligar_antes,
        'ligar': wol.para_ligar(),
    })


@csrf_exempt
@require_POST
def api_tarefas_diarias(request):
    """Para o programa scripts/tarefa_diaria_remota.py (num computador da escola): roda a tarefa diária.

    Sem login; só responde com a chave TAREFAS_CHAVE do .env no cabeçalho "Authorization: Bearer <chave>".
    Sem a chave configurada, o endereço não existe (404). Roda no máximo uma vez por dia (409 se já rodou);
    se der erro, libera para tentar de novo.
    """
    import hmac
    from io import StringIO

    from django.conf import settings
    from django.core.cache import cache
    from django.core.management import CommandError, call_command
    from django.http import Http404, JsonResponse
    chave = getattr(settings, 'TAREFAS_CHAVE', '')
    if not chave:
        raise Http404
    enviada = request.headers.get('Authorization', '').removeprefix('Bearer ').strip()
    if not hmac.compare_digest(enviada.encode(), chave.encode()):
        seguranca.registrar(request, EventoSeguranca.FALHA, alvo='tarefa diária', detalhe='Chave errada na tarefa diária')
        return JsonResponse({'erro': 'chave inválida'}, status=403)
    marca = f'tarefas-diarias:{timezone.localdate().isoformat()}'
    if not cache.add(marca, timezone.localtime().strftime('%H:%M'), 26 * 3600):
        return JsonResponse({'erro': f'A tarefa de hoje já rodou (às {cache.get(marca)}).'}, status=409)
    saida = StringIO()
    try:
        call_command('tarefas_diarias', stdout=saida)
    except CommandError as erro:
        cache.delete(marca)  # deixa tentar de novo hoje
        return JsonResponse({'ok': False, 'erro': str(erro), 'saida': saida.getvalue().splitlines()}, status=500)
    return JsonResponse({'ok': True, 'saida': saida.getvalue().splitlines()})

