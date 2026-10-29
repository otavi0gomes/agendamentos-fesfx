"""Cadastro com confirmação de e-mail e troca de e-mail no perfil (ambos por código)"""

from datetime import datetime, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..forms import RegistroForm
from ..models import PerfilUsuario
from ..services import mfa
from ..services.envio import enviar_depois
from ..usuarios import normalizar_email, sincronizar_username
from ..utils import exibir_erros_formulario

SESSAO_CADASTRO = 'cadastro_pendente'
SESSAO_TROCA = 'troca_email_pendente'
BACKEND = 'agendamentos.backends.EmailOuUsuarioBackend'
MSG_FALHA_EMAIL = 'Não conseguimos enviar o código agora. Tente de novo em alguns minutos.'


def _conta_sem_confirmacao(email):
    usuario = User.objects.filter(email__iexact=email, is_active=False).select_related('perfil').first()
    if usuario and hasattr(usuario, 'perfil') and not usuario.perfil.email_confirmado:
        return usuario
    return None


def _avisar_dono_do_email(request, email):
    """Alguém tentou cadastrar um e-mail que já tem conta: avisa o dono, no máximo 3 vezes por hora"""
    chave = f'aviso-cadastro:{email}'
    if cache.get(chave, 0) >= 3:
        return
    cache.set(chave, cache.get(chave, 0) + 1, 3600)
    # Em segundo plano: a resposta demora o mesmo que um cadastro novo, sem revelar que o e-mail existe
    enviar_depois(
        'Tentativa de cadastro com o seu e-mail',
        'Olá!\n\nAlguém tentou criar uma conta no Sistema de Agendamentos FESFX com este e-mail, '
        'que já está cadastrado.\n\n'
        f'Se foi você, entre normalmente: {request.build_absolute_uri(reverse("login"))}\n'
        f'Se esqueceu a senha: {request.build_absolute_uri(reverse("senha_recuperar"))}\n\n'
        'Se não foi você, pode ignorar esta mensagem: nada foi alterado.\n',
        [email],
    )


def _iniciar_confirmacao(request, usuario, email):
    """Guarda na sessão o cadastro a confirmar e envia o código (usuario=None: e-mail já tinha conta)"""
    request.session[SESSAO_CADASTRO] = {
        'usuario': usuario.pk if usuario else None,
        'email': email,
        'inicio': timezone.now().isoformat(),
    }
    if usuario is None:
        _avisar_dono_do_email(request, email)
        return True
    try:
        mfa.enviar_codigo(usuario, respeitar_espera=False, finalidade=mfa.CADASTRO)
    except (mfa.FalhaNoEnvio, mfa.LimiteDeCodigos):
        return False
    return True


def registrar(request):
    if request.user.is_authenticated:
        return redirect('home')

    form = RegistroForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            email = form.cleaned_data['email']
            existente = User.objects.filter(email__iexact=email).first()
            nao_confirmada = _conta_sem_confirmacao(email)
            if existente and not nao_confirmada:
                # Mesma tela de sempre, para não revelar que o e-mail já tem conta
                _iniciar_confirmacao(request, None, email)
                return redirect('confirmar_cadastro')

            usuario = form.save(commit=False)
            if nao_confirmada:
                # Cadastrou antes e não confirmou: atualiza nome e senha e manda um código novo
                nao_confirmada.first_name, nao_confirmada.last_name = usuario.first_name, usuario.last_name
                nao_confirmada.set_password(form.cleaned_data['password1'])
                nao_confirmada.save()
                usuario = nao_confirmada
            else:
                usuario.is_active = False
                sincronizar_username(usuario)
                usuario.save()
                PerfilUsuario.objects.create(usuario=usuario, email_confirmado=False)

            if not _iniciar_confirmacao(request, usuario, email):
                messages.error(request, MSG_FALHA_EMAIL)
            return redirect('confirmar_cadastro')
        exibir_erros_formulario(request, form)

    return render(request, 'agendamentos/auth/registrar.html', {'form': form})


def _cadastro_pendente(request):
    pendente = request.session.get(SESSAO_CADASTRO)
    if not pendente:
        return None
    if timezone.now() - datetime.fromisoformat(pendente['inicio']) > timedelta(hours=1):
        request.session.pop(SESSAO_CADASTRO, None)
        return None
    return pendente


def confirmar_cadastro(request):
    pendente = _cadastro_pendente(request)
    if pendente is None:
        messages.warning(request, 'Faça o cadastro ou entre com seu e-mail e senha.')
        return redirect('registrar')
    usuario = _conta_sem_confirmacao(pendente['email']) if pendente['usuario'] else None

    if request.method == 'POST':
        if usuario is None:
            ok, erro = False, 'Código incorreto. Confira o e-mail mais recente.'
        else:
            ok, erro = mfa.conferir_codigo(usuario, request.POST.get('codigo'), finalidade=mfa.CADASTRO)
        if ok:
            usuario.is_active = True
            usuario.save(update_fields=['is_active'])
            PerfilUsuario.objects.update_or_create(usuario=usuario, defaults={'email_confirmado': True})
            request.session.pop(SESSAO_CADASTRO, None)
            # Quem acabou de provar que recebe o e-mail já entra, sem pedir um segundo código
            login(request, usuario, backend=BACKEND)
            messages.success(
                request,
                f'E-mail confirmado. Bem-vindo(a), {usuario.first_name}! '
                'Para criar reservas, a coordenação precisa liberar a sua conta.',
            )
            return redirect('home')
        messages.error(request, erro)

    return render(request, 'agendamentos/auth/confirmar_cadastro.html', {
        'email_mascarado': mfa.mascarar_email(pendente['email']),
        'espera_reenvio': mfa.segundos_para_reenviar(usuario, mfa.CADASTRO) if usuario else 0,
        'minutos_validade': settings.MFA_CODIGO_MINUTOS,
    })


@require_POST
def reenviar_confirmacao(request):
    pendente = _cadastro_pendente(request)
    if pendente is None:
        return redirect('registrar')
    usuario = _conta_sem_confirmacao(pendente['email']) if pendente['usuario'] else None
    if usuario is None:
        _avisar_dono_do_email(request, pendente['email'])
        messages.success(request, f'Enviamos um novo e-mail para {mfa.mascarar_email(pendente["email"])}.')
        return redirect('confirmar_cadastro')
    try:
        mfa.enviar_codigo(usuario, finalidade=mfa.CADASTRO)
        messages.success(request, f'Enviamos um novo código para {mfa.mascarar_email(usuario.email)}.')
    except mfa.ReenvioMuitoCedo as espera:
        messages.warning(request, f'Aguarde {espera.segundos} segundos para pedir outro código.')
    except mfa.LimiteDeCodigos:
        messages.error(request, 'Muitos códigos pedidos na última hora. Aguarde um pouco e tente de novo.')
    except mfa.FalhaNoEnvio:
        messages.error(request, MSG_FALHA_EMAIL)
    return redirect('confirmar_cadastro')


def retomar_confirmacao_no_login(request, email, senha):
    """No login: conta que nunca confirmou o e-mail, com a senha certa, recebe um código novo"""
    usuario = _conta_sem_confirmacao(normalizar_email(email))
    if usuario is None or not usuario.check_password(senha):
        return None
    _iniciar_confirmacao(request, usuario, usuario.email)
    messages.info(request, 'Falta confirmar o seu e-mail. Enviamos um código para você.')
    return redirect('confirmar_cadastro')


# ----- Troca de e-mail no perfil -----

def iniciar_troca_de_email(request, email_novo):
    request.session[SESSAO_TROCA] = {'email': email_novo, 'inicio': timezone.now().isoformat()}
    try:
        mfa.enviar_codigo(request.user, respeitar_espera=False, finalidade=mfa.TROCA_EMAIL, destino=email_novo)
    except (mfa.FalhaNoEnvio, mfa.LimiteDeCodigos):
        request.session.pop(SESSAO_TROCA, None)
        messages.error(request, 'Não conseguimos enviar o código para o e-mail novo. Confira o endereço e tente de novo.')
        return redirect('perfil')
    return redirect('confirmar_troca_email')


def _troca_pendente(request):
    pendente = request.session.get(SESSAO_TROCA)
    if not pendente or timezone.now() - datetime.fromisoformat(pendente['inicio']) > timedelta(hours=1):
        request.session.pop(SESSAO_TROCA, None)
        return None
    return pendente


@login_required
def confirmar_troca_email(request):
    pendente = _troca_pendente(request)
    if pendente is None:
        return redirect('perfil')
    if request.method == 'POST':
        if request.POST.get('acao') == 'cancelar':
            request.session.pop(SESSAO_TROCA, None)
            messages.info(request, 'Troca de e-mail cancelada. O e-mail continua o mesmo.')
            return redirect('perfil')
        if request.POST.get('acao') == 'reenviar':
            try:
                mfa.enviar_codigo(request.user, finalidade=mfa.TROCA_EMAIL, destino=pendente['email'])
                messages.success(request, 'Enviamos um novo código.')
            except mfa.ReenvioMuitoCedo as espera:
                messages.warning(request, f'Aguarde {espera.segundos} segundos para pedir outro código.')
            except (mfa.LimiteDeCodigos, mfa.FalhaNoEnvio):
                messages.error(request, MSG_FALHA_EMAIL)
            return redirect('confirmar_troca_email')

        ok, erro = mfa.conferir_codigo(request.user, request.POST.get('codigo'), finalidade=mfa.TROCA_EMAIL)
        em_uso = User.objects.exclude(pk=request.user.pk).filter(email__iexact=pendente['email']).exists()
        if ok and em_uso:
            ok, erro = False, 'Este e-mail passou a ser usado por outra conta. Escolha outro.'
        if ok:
            usuario = request.user
            antigo = usuario.email
            usuario.email = pendente['email']
            sincronizar_username(usuario)
            usuario.save(update_fields=['email', 'username'])
            request.session.pop(SESSAO_TROCA, None)
            if antigo:
                send_mail(
                    'Seu e-mail foi alterado',
                    f'O e-mail da sua conta no Sistema de Agendamentos FESFX foi trocado para {usuario.email}.\n'
                    'Se não foi você, fale com a coordenação imediatamente.\n',
                    None, [antigo], fail_silently=True,
                )
            messages.success(request, f'E-mail alterado para {usuario.email}. Use-o no próximo login.')
            return redirect('perfil')
        messages.error(request, erro)

    return render(request, 'agendamentos/confirmar_troca_email.html', {
        'email_novo': pendente['email'],
        'espera_reenvio': mfa.segundos_para_reenviar(request.user, mfa.TROCA_EMAIL),
        'minutos_validade': settings.MFA_CODIGO_MINUTOS,
    })
