"""Chamados das salas de aula: limite por rede, bloqueio e avisos por e-mail (ver docs/REGRAS.md)"""

import hashlib
import hmac
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from .avisos import link
from .envio import enviar_depois


def rede_embaralhada(request):
    """O endereço de internet de quem enviou, embaralhado com a chave do sistema (nunca guardamos o número)"""
    ip = request.META.get('REMOTE_ADDR', '') or 'desconhecido'
    return hmac.new(settings.SECRET_KEY.encode(), ip.encode(), hashlib.sha256).hexdigest()


def motivo_para_recusar(rede):
    """Texto para a tela quando a rede não pode abrir chamado agora, ou None se pode"""
    from ..models import Chamado, RedeBloqueada
    if RedeBloqueada.objects.filter(rede=rede).exists():
        return 'Esta rede não pode abrir chamados. Procure a equipe de Tecnologia Educacional.'
    agora = timezone.now()
    recentes = Chamado.objects.filter(rede=rede)
    if recentes.filter(aberto_em__gte=agora - timedelta(hours=1)).count() >= settings.CHAMADOS_MAX_POR_HORA:
        return 'Muitos chamados abertos desta rede na última hora. Tente de novo mais tarde.'
    if recentes.filter(aberto_em__gte=agora - timedelta(days=1)).count() >= settings.CHAMADOS_MAX_POR_DIA:
        return 'Muitos chamados abertos desta rede hoje. Tente de novo amanhã.'
    return None


def equipe():
    """Quem recebe o aviso de chamado novo: a equipe de Tecnologia Educacional ou, com o grupo vazio, os administradores"""
    ativos = User.objects.filter(is_active=True).exclude(email='')
    pessoas = list(ativos.filter(groups__name=settings.GRUPO_TECNOLOGIA).distinct())
    return pessoas or list(ativos.filter(is_superuser=True))


def _descrever(chamado):
    urgencia = ' (impede a aula)' if chamado.impede_aula else ''
    quem = chamado.professor + ('' if chamado.aberto_por_id else ' (sem login)')
    return (f'Sala: {chamado.sala.nome}\n'
            f'Tipo: {chamado.get_tipo_display()}{urgencia}\n'
            f'Professor: {quem}\n'
            f'Aberto em: {timezone.localtime(chamado.aberto_em):%d/%m/%Y %H:%M}\n'
            + (f'Assumir até: {timezone.localtime(chamado.prazo_assumir):%d/%m/%Y %H:%M}\n' if chamado.prazo_assumir else '')
            + '\n'
            f'O que aconteceu:\n{chamado.descricao}\n')


def avisar_novo(chamado):
    destinos = [p.email for p in equipe()]
    endereco = link(reverse('detalhe_chamado', args=[chamado.pk]))
    corpo = _descrever(chamado) + (f'\nAbrir o chamado: {endereco}\n' if endereco else '')
    urgente = 'URGENTE · ' if chamado.impede_aula else ''
    enviar_depois(f'{urgente}Chamado nº {chamado.pk} · {chamado.sala.nome} · {chamado.get_tipo_display()}',
                  corpo, destinos)


def avisar_conclusao(chamado):
    """Para quem abriu com login: o chamado foi resolvido ou fechado"""
    dono = chamado.aberto_por
    if not dono or not dono.is_active or not dono.email:
        return
    from ..models import Chamado
    resolvido = chamado.situacao == Chamado.RESOLVIDO
    titulo = 'resolvido' if resolvido else 'fechado sem resolver'
    corpo = (f'Seu chamado nº {chamado.pk} ({chamado.sala.nome}, {chamado.get_tipo_display()}) foi {titulo}.\n\n'
             f'{"O que foi feito" if resolvido else "Motivo"}: {chamado.solucao}\n')
    endereco = link(reverse('detalhe_chamado', args=[chamado.pk]))
    if endereco:
        corpo += f'\nVer o chamado: {endereco}\n'
    enviar_depois(f'Chamado nº {chamado.pk} {titulo}', corpo, [dono.email])
