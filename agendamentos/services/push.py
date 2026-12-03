"""Notificação push: chega no celular ou no computador mesmo com o sistema fechado.

O navegador da pessoa se inscreve (botão "Ativar som e notificação" no Painel de controle) e guarda
o endereço de entrega do próprio navegador (Google, Mozilla, Apple...). Para avisar, o servidor manda
a mensagem cifrada para esse endereço, assinada com as chaves VAPID do .env (WEBPUSH_CHAVE_PUBLICA e
WEBPUSH_CHAVE_PRIVADA, geradas com python manage.py gerar_chaves_push). A mensagem só leva o número,
a sala e o tipo do chamado (o mesmo texto da notificação), nunca o que o professor escreveu.
Sem as chaves, nada é enviado. Envio em segundo plano, depois de gravar no banco.
"""
import json
import logging
import threading

from django.conf import settings
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

# Até quanto tempo o serviço do navegador guarda a mensagem se o aparelho estiver desligado (segundos)
VALIDADE = 4 * 3600


def ligado():
    return bool(settings.WEBPUSH_CHAVE_PUBLICA and settings.WEBPUSH_CHAVE_PRIVADA)


def _contato():
    remetente = getattr(settings, 'DEFAULT_FROM_EMAIL', '') or ''
    email = remetente.split('<')[-1].strip('> ') if '@' in remetente else 'admin@localhost'
    return f'mailto:{email}'


def _enviar_agora(inscricoes, mensagem):
    """Manda para cada aparelho; aparelho que não existe mais (404/410) é apagado. Devolve quantos receberam."""
    from pywebpush import WebPushException, webpush

    from ..models import InscricaoPush
    enviados = 0
    for inscricao in inscricoes:
        try:
            webpush(inscricao.dados_para_envio(), json.dumps(mensagem), ttl=VALIDADE,
                    vapid_private_key=settings.WEBPUSH_CHAVE_PRIVADA, vapid_claims={'sub': _contato()})
            InscricaoPush.objects.filter(pk=inscricao.pk).update(usada_em=timezone.now())
            enviados += 1
        except WebPushException as erro:
            codigo = getattr(getattr(erro, 'response', None), 'status_code', None)
            if codigo in (404, 410):
                InscricaoPush.objects.filter(pk=inscricao.pk).delete()  # a pessoa desligou ou trocou de navegador
            else:
                logger.warning('Push não entregue (%s) para %s', codigo, inscricao)
        except Exception:  # noqa: BLE001 - um aparelho com problema não pode impedir os outros
            logger.exception('Falha ao enviar push para %s', inscricao)
    return enviados


def enviar(usuarios, titulo, texto, endereco='/', marca='chamados'):
    """Notifica os aparelhos inscritos dessas pessoas (em segundo plano, depois de gravar no banco)"""
    if not ligado():
        return
    from ..models import InscricaoPush
    inscricoes = list(InscricaoPush.objects.filter(usuario__in=usuarios, usuario__is_active=True))
    if not inscricoes:
        return
    mensagem = {'titulo': titulo, 'texto': texto, 'endereco': endereco, 'marca': marca}
    if not settings.EMAIL_EM_SEGUNDO_PLANO:  # nos testes, na hora
        _enviar_agora(inscricoes, mensagem)
        return
    transaction.on_commit(
        lambda: threading.Thread(target=_enviar_agora, args=(inscricoes, mensagem), daemon=True).start()
    )
