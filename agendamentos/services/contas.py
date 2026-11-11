"""Ações sobre contas: link para definir senha e desativação"""

import logging

from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from ..models import Agendamento, PerfilUsuario

logger = logging.getLogger(__name__)


def link_definir_senha(request, usuario):
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    return request.build_absolute_uri(reverse('senha_nova', kwargs={'uidb64': uid, 'token': token}))


def enviar_link_definir_senha(request, usuario, conta_nova=False):
    """E-mail com link para a pessoa escolher a própria senha. Devolve False se o envio falhar."""
    if conta_nova:
        assunto = 'Sua conta no Sistema de Agendamentos FESFX'
        abertura = 'Uma conta foi criada para você no Sistema de Agendamentos FESFX.'
    else:
        assunto = 'Defina uma nova senha - Sistema de Agendamentos FESFX'
        abertura = 'A administração pediu que você defina uma nova senha no Sistema de Agendamentos FESFX.'
    try:
        send_mail(
            assunto,
            f'Olá{", " + usuario.first_name if usuario.first_name else ""}!\n\n{abertura}\n\n'
            f'Para escolher sua senha, acesse:\n{link_definir_senha(request, usuario)}\n\n'
            f'Depois, entre com este e-mail ({usuario.email}) e a senha escolhida.\n'
            'O link vale por alguns dias e só pode ser usado uma vez.\n',
            None,
            [usuario.email],
        )
    except Exception:  # noqa: BLE001
        logger.exception('Falha ao enviar link de senha para o usuário %s', usuario.pk)
        return False
    return True


def reservas_futuras(usuario):
    return Agendamento.objects.filter(usuario=usuario).futuros()


def desativar(usuario, liberar_reservas_futuras=False, autor=None):
    """Desativa a conta (não entra mais) sem apagar o histórico. Devolve quantas reservas futuras foram excluídas.

    A pessoa sai das listas de espera, e um horário guardado para ela passa para o próximo da fila.
    As reservas liberadas ficam no histórico como excluídas (autor: quem desativou).
    """
    from ..models import HistoricoReserva, InteresseHorario, OfertaHorario
    from . import historico, lista_espera
    usuario.is_active = False
    usuario.save(update_fields=['is_active'])
    InteresseHorario.objects.filter(usuario=usuario).delete()
    for oferta in OfertaHorario.objects.filter(usuario=usuario, situacao=OfertaHorario.ABERTA).select_related('ambiente', 'horario'):
        lista_espera.recusar(oferta)
    if not liberar_reservas_futuras:
        return 0
    reservas = list(reservas_futuras(usuario).select_related('ambiente', 'horario', 'usuario', 'turma__segmento'))
    historico.registrar(reservas, HistoricoReserva.EXCLUIDA, autor, 'Conta desativada: reservas futuras liberadas')
    Agendamento.objects.filter(pk__in=[r.pk for r in reservas]).delete()
    return len(reservas)


def reativar(usuario):
    usuario.is_active = True
    usuario.save(update_fields=['is_active'])
    perfil = PerfilUsuario.de(usuario)
    if not perfil.email_confirmado:
        # A administração liberou a conta: vale como e-mail confirmado
        perfil.email_confirmado = True
        perfil.save(update_fields=['email_confirmado'])
