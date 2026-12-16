"""Tela de usuários e grupos, e backup (só superusuário)"""

import json
from functools import wraps
from io import StringIO

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..forms_usuarios import AJUDA_PAPEIS, PAPEIS, PENDENTE, PROFESSOR, GrupoForm, UsuarioForm, aplicar_papel, papel_de
from ..models import Agendamento, EventoSeguranca, PerfilUsuario
from ..services import contas, seguranca
from ..utils import exibir_erros_formulario, normalizar_texto, plural

ROTULOS_PAPEL = dict(PAPEIS)
from ..usuarios import DOMINIO_PROVISORIO


def superusuario_obrigatorio(view):
    @wraps(view)
    @login_required
    def _view(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied('Só a Tecnologia Educacional pode gerenciar usuários e grupos.')
        return view(request, *args, **kwargs)
    return _view


def _nome_do_papel(usuario):
    """Nome do papel como aparece na tela (Professor, Coordenação...), para o registro de segurança"""
    if usuario.is_superuser:
        return 'Tecnologia Educacional'
    return dict(PAPEIS).get(papel_de(usuario), papel_de(usuario))


def _usuarios_filtrados(filtro, busca):
    usuarios = User.objects.prefetch_related('groups', 'perfil__turmas').select_related('perfil').annotate(
        reservas_futuras=Count('agendamentos', filter=Q(agendamentos__data__gte=timezone.localdate())),
    ).order_by('-is_active', 'first_name', 'last_name', 'email')
    professores = Q(groups__name=settings.GRUPO_PROFESSORES)
    if filtro == 'pendentes':
        usuarios = usuarios.filter(is_superuser=False, is_staff=False).exclude(professores).filter(
            Q(is_active=True) | Q(perfil__email_confirmado=False))
    elif filtro == 'professores':
        usuarios = usuarios.filter(professores, is_staff=False, is_active=True)
    elif filtro == 'coordenacao':
        usuarios = usuarios.filter(is_staff=True, is_superuser=False, is_active=True)
    elif filtro == 'administradores':
        usuarios = usuarios.filter(is_superuser=True, is_active=True)
    elif filtro == 'desativados':
        usuarios = usuarios.filter(is_active=False).exclude(perfil__email_confirmado=False)
    elif filtro == 'sem_email':
        # Importados só com o nome (importar_professores): falta o e-mail de verdade
        usuarios = usuarios.filter(email__iendswith='@' + DOMINIO_PROVISORIO)
    if busca:
        termo = normalizar_texto(busca)
        ids = [u.pk for u in User.objects.only('pk', 'first_name', 'last_name', 'email')
               if termo in normalizar_texto(f'{u.first_name} {u.last_name} {u.email}')]
        usuarios = usuarios.filter(pk__in=ids)
    return usuarios.distinct()


def _situacao(usuario):
    perfil = getattr(usuario, 'perfil', None)
    if perfil is not None and not perfil.email_confirmado:
        return 'nao_confirmado', 'E-mail não confirmado'
    if not usuario.is_active:
        return 'desativado', 'Desativado'
    return 'ativo', 'Ativo'


@superusuario_obrigatorio
def lista_usuarios(request):
    filtro = request.GET.get('filtro', '')
    busca = request.GET.get('busca', '').strip()
    pagina = Paginator(_usuarios_filtrados(filtro, busca), 25).get_page(request.GET.get('page'))
    linhas = []
    for usuario in pagina:
        situacao, rotulo_situacao = _situacao(usuario)
        papel = papel_de(usuario)
        linhas.append({
            'usuario': usuario,
            'papel': papel,
            'rotulo_papel': ROTULOS_PAPEL[papel],
            'situacao': situacao,
            'rotulo_situacao': rotulo_situacao,
            'outros_grupos': [g.name for g in usuario.groups.all() if g.name != settings.GRUPO_PROFESSORES],
        })
    pendentes = _usuarios_filtrados('pendentes', '').count()
    sem_email = User.objects.filter(email__iendswith='@' + DOMINIO_PROVISORIO).count()
    return render(request, 'agendamentos/usuarios/lista.html', {
        'pagina': pagina,
        'linhas': linhas,
        'filtro': filtro,
        'busca': busca,
        'total_pendentes': pendentes,
        'filtros': [
            ('', 'Todos'), ('pendentes', f'Aguardando liberação ({pendentes})'), ('professores', 'Professores'),
            ('coordenacao', 'Coordenação'), ('administradores', 'Tecnologia Educacional'), ('desativados', 'Desativados'),
        ] + ([('sem_email', f'Falta o e-mail ({sem_email})')] if sem_email else []),
        'dominio_provisorio': '@' + DOMINIO_PROVISORIO,
        # Último acesso deste ano sem o ano ("02/12 08:19"); de outro ano, só a data com o ano
        'ano_atual': str(timezone.localdate().year),
    })


@superusuario_obrigatorio
def novo_usuario(request):
    form = UsuarioForm(request.POST or None, editor=request.user)
    if request.method == 'POST':
        if form.is_valid():
            usuario = form.save()
            seguranca.registrar(request, EventoSeguranca.CONTA, alvo=usuario.email,
                                detalhe=f'Conta criada: {_nome_do_papel(usuario)}')
            PerfilUsuario.objects.update_or_create(usuario=usuario, defaults={'email_confirmado': True})
            if contas.enviar_link_definir_senha(request, usuario, conta_nova=True):
                messages.success(request, f'Conta criada. Enviamos para {usuario.email} um link para definir a senha.')
            else:
                messages.warning(request, 'Conta criada, mas o e-mail com o link de senha não foi enviado. '
                                          'Use "Enviar link de senha" na edição da conta.')
            return redirect('lista_usuarios')
        exibir_erros_formulario(request, form)
    return render(request, 'agendamentos/usuarios/form.html', {'form': form, 'ajuda_papeis': AJUDA_PAPEIS})


@superusuario_obrigatorio
def editar_usuario(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    form = UsuarioForm(request.POST or None, instance=usuario, editor=request.user)
    if request.method == 'POST':
        if form.is_valid():
            antes = _nome_do_papel(usuario)
            form.save()
            depois = _nome_do_papel(usuario)
            if antes != depois:
                seguranca.registrar(request, EventoSeguranca.CONTA, alvo=usuario.email or usuario.username,
                                    detalhe=f'Papel: {antes} → {depois}')
            messages.success(request, 'Conta atualizada.')
            return redirect('lista_usuarios')
        exibir_erros_formulario(request, form)
    situacao, rotulo_situacao = _situacao(usuario)
    return render(request, 'agendamentos/usuarios/form.html', {
        'form': form,
        'usuario_editado': usuario,
        'ajuda_papeis': AJUDA_PAPEIS,
        'situacao': situacao,
        'rotulo_situacao': rotulo_situacao,
        'reservas_futuras': contas.reservas_futuras(usuario).count(),
        'total_reservas': Agendamento.objects.filter(usuario=usuario).count(),
    })


@superusuario_obrigatorio
@require_POST
def liberar_usuario(request, pk):
    """Atalho da lista: libera quem está aguardando como professor"""
    usuario = get_object_or_404(User, pk=pk, is_superuser=False)
    contas.reativar(usuario)
    if papel_de(usuario) == PENDENTE:
        aplicar_papel(usuario, PROFESSOR)
        seguranca.registrar(request, EventoSeguranca.CONTA, alvo=usuario.email, detalhe='Liberada como Professor')
    messages.success(request, f'{usuario.get_full_name() or usuario.email} agora pode criar reservas.')
    return redirect(request.POST.get('voltar') or 'lista_usuarios')


@superusuario_obrigatorio
def desativar_usuario(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    if usuario.pk == request.user.pk:
        messages.error(request, 'Você não pode desativar a sua própria conta.')
        return redirect('editar_usuario', pk=pk)
    if usuario.is_superuser and not User.objects.filter(is_superuser=True, is_active=True).exclude(pk=pk).exists():
        messages.error(request, 'Esta é a única conta de Tecnologia Educacional ativa; crie outra antes de desativá-la.')
        return redirect('editar_usuario', pk=pk)
    futuras = contas.reservas_futuras(usuario)
    if request.method == 'POST':
        excluidas = contas.desativar(usuario, liberar_reservas_futuras=request.POST.get('liberar') == '1', autor=request.user)
        seguranca.registrar(request, EventoSeguranca.CONTA, alvo=usuario.email or usuario.username, detalhe='Conta desativada')
        msg = f'Conta de {usuario.get_full_name() or usuario.email} desativada. O histórico foi mantido.'
        if excluidas:
            msg += (f' {plural(excluidas, "reserva futura foi excluída", "reservas futuras foram excluídas")}'
                    ' e os horários liberados.')
        messages.success(request, msg)
        return redirect('lista_usuarios')
    return render(request, 'agendamentos/usuarios/desativar.html', {
        'usuario_editado': usuario,
        'futuras': futuras.select_related('ambiente', 'horario')[:20],
        'total_futuras': futuras.count(),
    })


@superusuario_obrigatorio
@require_POST
def reativar_usuario(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    contas.reativar(usuario)
    seguranca.registrar(request, EventoSeguranca.CONTA, alvo=usuario.email or usuario.username, detalhe='Conta reativada')
    messages.success(request, f'Conta de {usuario.get_full_name() or usuario.email} reativada.')
    return redirect('editar_usuario', pk=pk)


@superusuario_obrigatorio
@require_POST
def enviar_link_senha(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    if contas.enviar_link_definir_senha(request, usuario):
        messages.success(request, f'Enviamos para {usuario.email} um link para definir uma nova senha.')
    else:
        messages.error(request, 'Não foi possível enviar o e-mail agora. Tente de novo em alguns minutos.')
    return redirect('editar_usuario', pk=pk)


# ----- Grupos -----

@superusuario_obrigatorio
def lista_grupos(request):
    grupos = Group.objects.annotate(total_membros=Count('user', distinct=True),
                                    total_permissoes=Count('permissions', distinct=True)).order_by('name')
    return render(request, 'agendamentos/usuarios/grupos.html', {
        'grupos': grupos, 'grupo_sistema': settings.GRUPO_PROFESSORES,
    })


@superusuario_obrigatorio
def editar_grupo(request, pk=None):
    grupo = get_object_or_404(Group, pk=pk) if pk else None
    form = GrupoForm(request.POST or None, instance=grupo)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'Grupo salvo.')
            return redirect('lista_grupos')
        exibir_erros_formulario(request, form)
    return render(request, 'agendamentos/usuarios/grupo_form.html', {
        'form': form, 'grupo': grupo, 'grupo_sistema': settings.GRUPO_PROFESSORES,
    })


@superusuario_obrigatorio
def excluir_grupo(request, pk):
    grupo = get_object_or_404(Group, pk=pk)
    if grupo.name == settings.GRUPO_PROFESSORES:
        messages.error(request, 'O grupo Professores é usado pelo sistema e não pode ser excluído.')
        return redirect('lista_grupos')
    if request.method == 'POST':
        nome = grupo.name
        grupo.delete()
        messages.success(request, f'Grupo "{nome}" excluído. As contas dos membros continuam existindo.')
        return redirect('lista_grupos')
    return render(request, 'agendamentos/usuarios/excluir_grupo.html', {
        'grupo': grupo, 'total_membros': grupo.user_set.count(),
    })


# ----- Backup -----

@superusuario_obrigatorio
def baixar_backup(request):
    """Cópia dos dados (usuários, grupos, ambientes, horários, turmas, reservas, salas de aula e chamados) em JSON,
    para restaurar com loaddata (16/12/2026: as salas e os chamados entraram; antes ficavam de fora).
    O arquivo traz todas as contas: o administrador confirma a própria senha (no máximo 5 erros a cada 15 minutos)."""
    from django.core.cache import cache
    if request.method != 'POST':
        return redirect('manutencao')
    chave = f'backup-senha-erros:{request.user.pk}'
    if cache.get(chave, 0) >= 5:
        messages.error(request, 'Muitas senhas erradas. Tente de novo daqui a 15 minutos.')
        return redirect('manutencao')
    if not request.user.check_password(request.POST.get('senha', '')):
        cache.add(chave, 0, 15 * 60)
        cache.incr(chave)
        seguranca.registrar(request, EventoSeguranca.FALHA, alvo=request.user.email or request.user.username,
                            detalhe='Senha errada ao baixar o backup')
        messages.error(request, 'Senha incorreta. O backup não foi baixado.')
        return redirect('manutencao')
    cache.delete(chave)
    saida = StringIO()
    call_command(
        'dumpdata', 'auth.group', 'auth.user', 'agendamentos.ambiente', 'agendamentos.horario',
        'agendamentos.segmento', 'agendamentos.turma', 'agendamentos.diasemaula', 'agendamentos.configuracao', 'agendamentos.historicoreserva',
        'agendamentos.agendamento', 'agendamentos.perfilusuario',
        # Chamados: a sala vem antes do chamado, e o chamado antes do histórico dele (a ordem em que o loaddata grava)
        'agendamentos.saladeaula', 'agendamentos.redebloqueada', 'agendamentos.chamado', 'agendamentos.historicochamado',
        natural_foreign=True, indent=2, stdout=saida,
    )
    conteudo = saida.getvalue()
    json.loads(conteudo)  # garante que o arquivo saiu válido antes de entregar
    nome = f'backup-agendamentos-{timezone.localtime():%Y-%m-%d-%H%M}.json'
    seguranca.registrar(request, EventoSeguranca.BACKUP, alvo=nome)
    resposta = HttpResponse(conteudo, content_type='application/json; charset=utf-8')
    resposta['Content-Disposition'] = f'attachment; filename="{nome}"'
    return resposta
