"""Verificação em duas etapas por e-mail.

Depois da senha correta, o usuário recebe um código de 6 dígitos no e-mail e
só entra ao digitá-lo. Opcionalmente o navegador fica "confiável" por alguns
dias e não pede o código de novo; trocar a senha cancela essa confiança.
"""

import logging
import math
import secrets
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from ..models import CodigoVerificacao

logger = logging.getLogger(__name__)

COOKIE_CONFIAVEL = 'navegador_confiavel'
_SALT_COOKIE = 'agendamentos.mfa.navegador'


class ReenvioMuitoCedo(Exception):
    def __init__(self, segundos):
        super().__init__(segundos)
        self.segundos = segundos


class LimiteDeCodigos(Exception):
    pass


class FalhaNoEnvio(Exception):
    """O provedor de e-mail não aceitou a mensagem (fora do ar, senha errada...)"""


LOGIN = CodigoVerificacao.LOGIN
CADASTRO = CodigoVerificacao.CADASTRO
TROCA_EMAIL = CodigoVerificacao.TROCA_EMAIL

_MENSAGENS = {
    LOGIN: (
        '{codigo} é o seu código de acesso',
        'Seu código para entrar no Sistema de Agendamentos FESFX é:',
        'Se não foi você que tentou entrar, troque sua senha: alguém pode conhecê-la.',
    ),
    CADASTRO: (
        '{codigo} é o código para confirmar seu cadastro',
        'Para confirmar o seu cadastro no Sistema de Agendamentos FESFX, use o código:',
        'Se você não se cadastrou, ignore este e-mail: a conta não será ativada.',
    ),
    TROCA_EMAIL: (
        '{codigo} é o código para confirmar seu novo e-mail',
        'Para passar a usar este endereço no Sistema de Agendamentos FESFX, use o código:',
        'Se você não pediu a troca, ignore este e-mail: nada será alterado.',
    ),
}


def _hash(usuario, codigo, finalidade=LOGIN):
    # Contas antigas: códigos de login continuam com o mesmo formato de hash
    extra = '' if finalidade == LOGIN else f':{finalidade}'
    return salted_hmac('agendamentos.mfa.codigo', f'{usuario.pk}:{codigo}{extra}').hexdigest()


def mascarar_email(email):
    """ana.souza@escola.com -> an*******@escola.com"""
    nome, _, dominio = (email or '').partition('@')
    if not dominio:
        return email
    visivel = nome[:2] if len(nome) > 2 else nome[:1]
    return f'{visivel}{"*" * max(len(nome) - len(visivel), 1)}@{dominio}'


def segundos_para_reenviar(usuario, finalidade=LOGIN):
    ultimo = CodigoVerificacao.objects.filter(usuario=usuario, finalidade=finalidade).first()
    if not ultimo:
        return 0
    liberado = ultimo.criado_em + timedelta(seconds=settings.MFA_REENVIO_SEGUNDOS)
    falta = (liberado - timezone.now()).total_seconds()
    return math.ceil(falta) if falta > 0 else 0


def enviar_codigo(usuario, respeitar_espera=True, finalidade=LOGIN, destino=None):
    """Gera um código novo (invalidando os anteriores da mesma finalidade) e envia por e-mail.

    destino: endereço que recebe o código (padrão: o e-mail da conta; na troca de
    e-mail, o endereço novo).
    """
    agora = timezone.now()
    destino = destino or usuario.email
    if respeitar_espera:
        espera = segundos_para_reenviar(usuario, finalidade)
        if espera:
            raise ReenvioMuitoCedo(espera)
    # O limite por hora vale para todos os tipos de código juntos, para ninguém usar
    # o sistema para encher a caixa de e-mail de outra pessoa
    recentes = CodigoVerificacao.objects.filter(usuario=usuario, criado_em__gte=agora - timedelta(hours=1))
    if recentes.count() >= settings.MFA_MAX_CODIGOS_POR_HORA:
        raise LimiteDeCodigos()

    # Só o código mais recente vale; códigos antigos (de mais de um dia) são apagados
    CodigoVerificacao.objects.filter(usuario=usuario, finalidade=finalidade, usado_em__isnull=True).update(usado_em=agora)
    CodigoVerificacao.objects.filter(usuario=usuario, criado_em__lt=agora - timedelta(days=1)).delete()

    codigo = f'{secrets.randbelow(1_000_000):06d}'
    registro = CodigoVerificacao.objects.create(
        usuario=usuario,
        finalidade=finalidade,
        destino=destino,
        codigo_hash=_hash(usuario, codigo, finalidade),
        expira_em=agora + timedelta(minutes=settings.MFA_CODIGO_MINUTOS),
    )
    assunto, frase, aviso = _MENSAGENS[finalidade]
    try:
        send_mail(
            assunto.format(codigo=codigo),
            f'Olá{", " + usuario.first_name if usuario.first_name else ""}!\n\n'
            f'{frase}\n\n    {codigo}\n\n'
            f'Ele vale por {settings.MFA_CODIGO_MINUTOS} minutos e só pode ser usado uma vez.\n\n'
            f'{aviso}\n',
            None,
            [destino],
        )
    except Exception as erro:  # noqa: BLE001 - qualquer falha do provedor vira uma mensagem para o usuário
        registro.delete()
        logger.exception('Falha ao enviar código (%s) para o usuário %s', finalidade, usuario.pk)
        raise FalhaNoEnvio() from erro
    return codigo


def conferir_codigo(usuario, codigo, finalidade=LOGIN):
    """Devolve (ok, mensagem). Conta a tentativa e marca o código como usado se estiver certo."""
    codigo = ''.join(ch for ch in (codigo or '') if ch.isdigit())
    atual = CodigoVerificacao.objects.filter(usuario=usuario, finalidade=finalidade, usado_em__isnull=True).first()
    if not atual:
        return False, 'Não há código válido. Peça um novo código.'
    if atual.expira_em <= timezone.now():
        return False, 'O código expirou. Peça um novo código.'
    if atual.tentativas >= settings.MFA_MAX_TENTATIVAS:
        return False, 'Muitas tentativas com este código. Peça um novo código.'

    atual.tentativas += 1
    if len(codigo) == 6 and constant_time_compare(atual.codigo_hash, _hash(usuario, codigo, finalidade)):
        atual.usado_em = timezone.now()
        atual.save(update_fields=['tentativas', 'usado_em'])
        return True, ''
    atual.save(update_fields=['tentativas'])
    restantes = settings.MFA_MAX_TENTATIVAS - atual.tentativas
    if restantes <= 0:
        return False, 'Código incorreto. As tentativas acabaram; peça um novo código.'
    return False, f'Código incorreto. Você ainda tem {restantes} tentativa{"s" if restantes > 1 else ""}.'


# ----- Navegador confiável -----

def _assinatura_usuario(usuario):
    # Muda quando a senha muda, o que invalida os navegadores confiáveis
    return usuario.get_session_auth_hash()[:16]


def marcar_navegador_confiavel(resposta, usuario):
    valor = signing.dumps({'u': usuario.pk, 'a': _assinatura_usuario(usuario)}, salt=_SALT_COOKIE)
    resposta.set_cookie(
        COOKIE_CONFIAVEL, valor,
        max_age=settings.MFA_CONFIAR_DIAS * 24 * 3600,
        httponly=True, samesite='Lax', secure=settings.SESSION_COOKIE_SECURE,
    )


def navegador_confiavel(request, usuario):
    valor = request.COOKIES.get(COOKIE_CONFIAVEL)
    if not valor:
        return False
    try:
        dados = signing.loads(valor, salt=_SALT_COOKIE, max_age=settings.MFA_CONFIAR_DIAS * 24 * 3600)
    except signing.BadSignature:
        return False
    return dados.get('u') == usuario.pk and constant_time_compare(dados.get('a', ''), _assinatura_usuario(usuario))
