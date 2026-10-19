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


def _hash(usuario, codigo):
    return salted_hmac('agendamentos.mfa.codigo', f'{usuario.pk}:{codigo}').hexdigest()


def mascarar_email(email):
    """ana.souza@escola.com -> an*******@escola.com"""
    nome, _, dominio = (email or '').partition('@')
    if not dominio:
        return email
    visivel = nome[:2] if len(nome) > 2 else nome[:1]
    return f'{visivel}{"*" * max(len(nome) - len(visivel), 1)}@{dominio}'


def segundos_para_reenviar(usuario):
    ultimo = CodigoVerificacao.objects.filter(usuario=usuario).first()
    if not ultimo:
        return 0
    liberado = ultimo.criado_em + timedelta(seconds=settings.MFA_REENVIO_SEGUNDOS)
    falta = (liberado - timezone.now()).total_seconds()
    return math.ceil(falta) if falta > 0 else 0


def enviar_codigo(usuario, respeitar_espera=True):
    """Gera um código novo (invalidando os anteriores) e envia para o e-mail do usuário"""
    agora = timezone.now()
    if respeitar_espera:
        espera = segundos_para_reenviar(usuario)
        if espera:
            raise ReenvioMuitoCedo(espera)
    recentes = CodigoVerificacao.objects.filter(usuario=usuario, criado_em__gte=agora - timedelta(hours=1))
    if recentes.count() >= settings.MFA_MAX_CODIGOS_POR_HORA:
        raise LimiteDeCodigos()

    # Só o código mais recente vale; códigos antigos (de mais de um dia) são apagados
    CodigoVerificacao.objects.filter(usuario=usuario, usado_em__isnull=True).update(usado_em=agora)
    CodigoVerificacao.objects.filter(usuario=usuario, criado_em__lt=agora - timedelta(days=1)).delete()

    codigo = f'{secrets.randbelow(1_000_000):06d}'
    registro = CodigoVerificacao.objects.create(
        usuario=usuario,
        codigo_hash=_hash(usuario, codigo),
        expira_em=agora + timedelta(minutes=settings.MFA_CODIGO_MINUTOS),
    )
    try:
        send_mail(
            f'{codigo} é o seu código de acesso',
            f'Olá{", " + usuario.first_name if usuario.first_name else ""}!\n\n'
            f'Seu código para entrar no Sistema de Agendamentos CSFX é:\n\n    {codigo}\n\n'
            f'Ele vale por {settings.MFA_CODIGO_MINUTOS} minutos e só pode ser usado uma vez.\n\n'
            'Se não foi você que tentou entrar, troque sua senha: alguém pode conhecê-la.\n',
            None,
            [usuario.email],
        )
    except Exception as erro:  # noqa: BLE001 - qualquer falha do provedor vira uma mensagem para o usuário
        registro.delete()
        logger.exception('Falha ao enviar código de acesso para o usuário %s', usuario.pk)
        raise FalhaNoEnvio() from erro
    return codigo


def conferir_codigo(usuario, codigo):
    """Devolve (ok, mensagem). Conta a tentativa e marca o código como usado se estiver certo."""
    codigo = ''.join(ch for ch in (codigo or '') if ch.isdigit())
    atual = CodigoVerificacao.objects.filter(usuario=usuario, usado_em__isnull=True).first()
    if not atual:
        return False, 'Não há código válido. Peça um novo código.'
    if atual.expira_em <= timezone.now():
        return False, 'O código expirou. Peça um novo código.'
    if atual.tentativas >= settings.MFA_MAX_TENTATIVAS:
        return False, 'Muitas tentativas com este código. Peça um novo código.'

    atual.tentativas += 1
    if len(codigo) == 6 and constant_time_compare(atual.codigo_hash, _hash(usuario, codigo)):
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
