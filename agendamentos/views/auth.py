from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from ..forms import LoginForm, PerfilForm, RegistroForm
from ..services import seguranca
from ..usuarios import nome_exibicao
from ..utils import exibir_erros_formulario


def registrar(request):
    if request.user.is_authenticated:
        return redirect('home')

    form = RegistroForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            usuario = form.save()
            messages.success(
                request,
                f'Conta criada, {usuario.first_name}! Faça login. Para agendar, a coordenação precisa liberar seu acesso.',
            )
            return redirect('login')
        exibir_erros_formulario(request, form)

    return render(request, 'agendamentos/auth/registrar.html', {'form': form})


def fazer_login(request):
    if request.user.is_authenticated:
        return redirect('home')

    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST':
        username = request.POST.get('username', '')
        if seguranca.esta_bloqueado(request, username):
            messages.error(
                request,
                f'Muitas tentativas sem sucesso. Tente novamente em {settings.LOGIN_BLOQUEIO_MINUTOS} minutos '
                'ou use "Esqueci minha senha".',
            )
        elif form.is_valid():
            seguranca.limpar_falhas(request, username)
            login(request, form.get_user())
            messages.success(request, f'Bem-vindo(a), {form.get_user().first_name or nome_exibicao(form.get_user())}!')
            destino = request.GET.get('next', '')
            if url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
                return redirect(destino)
            return redirect('home')
        else:
            seguranca.registrar_falha(request, username)
            exibir_erros_formulario(request, form)

    return render(request, 'agendamentos/auth/login.html', {'form': form})


@require_POST
def fazer_logout(request):
    logout(request)
    messages.success(request, 'Você saiu da sua conta.')
    return redirect('login')


@login_required
def perfil_usuario(request):
    acao = request.POST.get('acao')
    form = PerfilForm(request.POST if acao == 'dados' else None, instance=request.user)
    form_senha = PasswordChangeForm(request.user, request.POST if acao == 'senha' else None)

    if acao == 'dados':
        if form.is_valid():
            form.save()
            messages.success(request, 'Perfil atualizado.')
            return redirect('perfil')
        exibir_erros_formulario(request, form)
    elif acao == 'senha':
        if form_senha.is_valid():
            usuario = form_senha.save()
            update_session_auth_hash(request, usuario)
            messages.success(request, 'Senha alterada.')
            return redirect('perfil')
        exibir_erros_formulario(request, form_senha)

    return render(request, 'agendamentos/perfil.html', {'form': form, 'form_senha': form_senha})
