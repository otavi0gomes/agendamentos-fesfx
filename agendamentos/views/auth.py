import secrets
from datetime import datetime, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.contrib.auth.views import PasswordResetView
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from ..forms import LoginForm, PerfilForm
from ..models import EventoSeguranca, PerfilUsuario
from ..services import mfa, seguranca
from . import cadastro
from ..usuarios import nome_exibicao
from ..utils import exibir_erros_formulario


SESSAO_MFA = 'mfa_pendente'
MSG_FALHA_EMAIL = (
    'Não conseguimos enviar o código de acesso agora. Tente de novo em alguns minutos; '
    'se continuar, avise a coordenação.'
)


def _destino_seguro(request, destino):
    if url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return destino
    return reverse('home')


def _concluir_login(request, usuario, destino):
    login(request, usuario)
    seguranca.registrar(request, EventoSeguranca.ENTRADA, usuario=usuario, alvo=usuario.email or usuario.username)
    messages.success(request, f'Bem-vindo(a), {usuario.first_name or nome_exibicao(usuario)}!')
    return redirect(_destino_seguro(request, destino))


def _contexto_login(form):
    """A página de entrar: o formulário e a vitrine dos horários livres de hoje (views/publico.py)"""
    from .publico import vitrine_do_login
    return {'form': form, 'vitrine': vitrine_do_login()}


def fazer_login(request):
    if request.user.is_authenticated:
        return redirect('home')

    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST':
        username = request.POST.get('username', '')
        if seguranca.esta_bloqueado(request, username):
            seguranca.registrar_bloqueio_uma_vez(request, username)
            messages.error(
                request,
                f'Muitas tentativas sem sucesso. Tente novamente em {settings.LOGIN_BLOQUEIO_MINUTOS} minutos '
                'ou use "Esqueci minha senha".',
            )
        elif form.is_valid():
            seguranca.limpar_falhas(request, username)
            usuario = form.get_user()
            destino = request.GET.get('next', '')
            if not settings.MFA_ATIVO or mfa.navegador_confiavel(request, usuario):
                return _concluir_login(request, usuario, destino)
            if not usuario.email:
                messages.error(request, 'Sua conta não tem e-mail cadastrado para receber o código. Fale com a coordenação.')
                return render(request, 'agendamentos/auth/login.html', _contexto_login(form))

            # Senha certa: falta o código enviado por e-mail. Até lá a pessoa não está logada.
            try:
                mfa.enviar_codigo(usuario, respeitar_espera=False)
            except mfa.LimiteDeCodigos:
                messages.error(request, 'Muitos códigos pedidos na última hora. Aguarde um pouco e tente de novo.')
                return render(request, 'agendamentos/auth/login.html', _contexto_login(form))
            except mfa.FalhaNoEnvio:
                messages.error(request, MSG_FALHA_EMAIL)
                return render(request, 'agendamentos/auth/login.html', _contexto_login(form))
            request.session[SESSAO_MFA] = {
                'usuario': usuario.pk,
                'destino': destino,
                'inicio': timezone.now().isoformat(),
            }
            return redirect('verificar_codigo')
        else:
            retomada = cadastro.retomar_confirmacao_no_login(request, username, request.POST.get('password', ''))
            if retomada:
                return retomada
            seguranca.registrar_falha(request, username)
            seguranca.registrar(request, EventoSeguranca.FALHA, alvo=username)
            exibir_erros_formulario(request, form)

    return render(request, 'agendamentos/auth/login.html', _contexto_login(form))


def _usuario_pendente(request):
    """Usuário que acertou a senha e ainda não digitou o código (ou None)"""
    pendente = request.session.get(SESSAO_MFA)
    if not pendente:
        return None
    inicio = datetime.fromisoformat(pendente['inicio'])
    # A etapa do código precisa ser concluída em até 30 minutos depois da senha
    if timezone.now() - inicio > timedelta(minutes=30):
        request.session.pop(SESSAO_MFA, None)
        return None
    return User.objects.filter(pk=pendente['usuario'], is_active=True).first()


def verificar_codigo(request):
    usuario = _usuario_pendente(request)
    if usuario is None:
        messages.warning(request, 'Entre com seu e-mail e senha para receber um código.')
        return redirect('login')

    if request.method == 'POST':
        ok, erro = mfa.conferir_codigo(usuario, request.POST.get('codigo'))
        if ok:
            destino = request.session.pop(SESSAO_MFA, {}).get('destino', '')
            resposta = _concluir_login(request, usuario, destino)
            if request.POST.get('confiar') == '1':
                mfa.marcar_navegador_confiavel(resposta, usuario)
            return resposta
        seguranca.registrar(request, EventoSeguranca.CODIGO_ERRADO, usuario=usuario, alvo=usuario.email, detalhe=erro)
        messages.error(request, erro)

    return render(request, 'agendamentos/auth/verificar_codigo.html', {
        'email_mascarado': mfa.mascarar_email(usuario.email),
        'espera_reenvio': mfa.segundos_para_reenviar(usuario),
        'minutos_validade': settings.MFA_CODIGO_MINUTOS,
        'dias_confiar': settings.MFA_CONFIAR_DIAS,
    })


@require_POST
def reenviar_codigo(request):
    usuario = _usuario_pendente(request)
    if usuario is None:
        return redirect('login')
    try:
        mfa.enviar_codigo(usuario)
        messages.success(request, f'Enviamos um novo código para {mfa.mascarar_email(usuario.email)}.')
    except mfa.ReenvioMuitoCedo as espera:
        messages.warning(request, f'Aguarde {espera.segundos} segundos para pedir outro código.')
    except mfa.LimiteDeCodigos:
        messages.error(request, 'Muitos códigos pedidos na última hora. Aguarde um pouco e tente de novo.')
    except mfa.FalhaNoEnvio:
        messages.error(request, MSG_FALHA_EMAIL)
    return redirect('verificar_codigo')


@require_POST
def cancelar_verificacao(request):
    request.session.pop(SESSAO_MFA, None)
    return redirect('login')


@require_POST
def fazer_logout(request):
    logout(request)
    messages.success(request, 'Você saiu da sua conta.')
    return redirect('login')


@login_required
def perfil_usuario(request):
    acao = request.POST.get('acao')
    # Professor (sem ser coordenação nem administrador) vê as próprias turmas em "Minhas turmas" (só leitura)
    eh_professor = (not request.user.is_staff and not request.user.is_superuser
                    and request.user.groups.filter(name=settings.GRUPO_PROFESSORES).exists())
    form = PerfilForm(request.POST if acao == 'dados' else None, instance=request.user)
    form_senha = PasswordChangeForm(request.user, request.POST if acao == 'senha' else None)

    if acao == 'dados':
        if form.is_valid():
            email_novo = form.email_novo
            form.save()
            if email_novo:
                return cadastro.iniciar_troca_de_email(request, email_novo)
            messages.success(request, 'Perfil atualizado.')
            return redirect('perfil')
        exibir_erros_formulario(request, form)
    elif acao == 'avisos':
        perfil = PerfilUsuario.de(request.user)
        perfil.receber_lembrete = request.POST.get('receber_lembrete') == 'on'
        perfil.receber_avisos = request.POST.get('receber_avisos') == 'on'
        perfil.save(update_fields=['receber_lembrete', 'receber_avisos'])
        messages.success(request, 'Preferências de e-mail salvas.')
        return redirect('perfil')
    elif acao in ('calendario_novo', 'calendario_desligar'):
        perfil = PerfilUsuario.de(request.user)
        # Um link novo invalida o anterior (se alguém tiver o antigo, ele para de funcionar)
        perfil.token_calendario = secrets.token_urlsafe(32) if acao == 'calendario_novo' else ''
        perfil.save(update_fields=['token_calendario'])
        messages.success(request, 'Link do calendário criado. Copie e cole no Google Agenda ou no Outlook.'
                         if acao == 'calendario_novo' else 'Link do calendário desligado.')
        return redirect('perfil')
    elif acao == 'senha':
        if form_senha.is_valid():
            usuario = form_senha.save()
            update_session_auth_hash(request, usuario)
            messages.success(request, 'Senha alterada.')
            return redirect('perfil')
        exibir_erros_formulario(request, form_senha)

    perfil = PerfilUsuario.de(request.user)
    link_calendario = (request.build_absolute_uri(reverse('calendario_assinatura', args=[perfil.token_calendario]))
                       if perfil.token_calendario else '')
    minhas_turmas = None
    if eh_professor:
        minhas_turmas = list(perfil.turmas.filter(ativo=True).select_related('segmento')
                             .order_by('ano', 'segmento__ordem', 'segmento__nome', 'nome'))
    return render(request, 'agendamentos/perfil.html', {
        'form': form, 'form_senha': form_senha, 'perfil': perfil, 'link_calendario': link_calendario,
        'eh_professor': eh_professor, 'minhas_turmas': minhas_turmas,
    })


class RecuperarSenhaView(PasswordResetView):
    """ "Esqueci minha senha" com limite: 3 pedidos por e-mail e 10 por endereço de internet a cada hora.
    Passou do limite, a tela responde igual ("enviamos um e-mail"), mas nada é enviado; assim ninguém
    usa a página para encher a caixa de alguém nem descobre quais e-mails existem."""

    POR_EMAIL = 3
    POR_IP = 10

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # O Django escreve "Email"; no resto do sistema é "E-mail"
        form.fields['email'].label = 'E-mail'
        form.fields['email'].widget.attrs.setdefault('placeholder', 'seu@email.com')
        return form

    def form_valid(self, form):
        from django.core.cache import cache
        email = form.cleaned_data['email'].strip().lower()
        chaves = [(f'senha-pedidos-email:{email}', self.POR_EMAIL),
                  (f'senha-pedidos-ip:{seguranca._ip(self.request)}', self.POR_IP)]
        if any(cache.get(chave, 0) >= limite for chave, limite in chaves):
            seguranca.registrar(self.request, EventoSeguranca.SENHA_PEDIDA, alvo=email,
                                detalhe='Limite de pedidos por hora: e-mail não enviado')
            return redirect(self.get_success_url())
        for chave, _ in chaves:
            cache.add(chave, 0, 3600)
            cache.incr(chave)
        seguranca.registrar(self.request, EventoSeguranca.SENHA_PEDIDA, alvo=email)
        return super().form_valid(form)
