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
    return (f'Sala: {chamado.sala.nome_com_segmento}\n'
            f'Tipo: {chamado.get_tipo_display()}{urgencia}\n'
            f'Professor: {quem}\n'
            f'Aberto em: {timezone.localtime(chamado.aberto_em):%d/%m/%Y %H:%M}\n'
            + (f'Assumir até: {timezone.localtime(chamado.prazo_assumir):%d/%m/%Y %H:%M}\n' if chamado.prazo_assumir else '')
            + (f'\nO que aconteceu:\n{chamado.descricao}\n' if chamado.descricao else ''))


def avisar_novo(chamado):
    destinos = [p.email for p in equipe()]
    endereco = link(reverse('detalhe_chamado', args=[chamado.pk]))
    corpo = _descrever(chamado) + (f'\nAbrir o chamado: {endereco}\n' if endereco else '')
    urgente = 'URGENTE · ' if chamado.impede_aula else ''
    enviar_depois(f'{urgente}Chamado nº {chamado.pk} · {chamado.sala.nome_com_segmento} · {chamado.get_tipo_display()}',
                  corpo, destinos)
    avisar_novo_por_push(chamado)


def avisar_conclusao(chamado):
    """Para quem abriu com login: o chamado foi resolvido ou fechado"""
    dono = chamado.aberto_por
    if not dono or not dono.is_active or not dono.email:
        return
    from ..models import Chamado
    resolvido = chamado.situacao == Chamado.RESOLVIDO
    titulo = 'resolvido' if resolvido else 'fechado sem resolver'
    corpo = (f'Seu chamado nº {chamado.pk} ({chamado.sala.nome_com_segmento}, {chamado.get_tipo_display()}) foi {titulo}.\n\n'
             f'{"Solução" if resolvido else "Motivo"}: {chamado.solucao}\n')
    endereco = link(reverse('detalhe_chamado', args=[chamado.pk]))
    if endereco:
        corpo += f'\nVer o chamado: {endereco}\n'
    enviar_depois(f'Chamado nº {chamado.pk} {titulo}', corpo, [dono.email])


def quem_acompanha():
    """Quem pode receber o push dos chamados: equipe de Tecnologia Educacional, coordenação e administrador
    (o push só chega a quem ligou "Ativar som e notificação" num aparelho)"""
    from django.db.models import Q
    return User.objects.filter(Q(is_superuser=True) | Q(is_staff=True) | Q(groups__name=settings.GRUPO_TECNOLOGIA),
                               is_active=True).distinct()


def avisar_novo_por_push(chamado):
    from . import push
    urgente = ' · impede a aula' if chamado.impede_aula else ''
    push.enviar(quem_acompanha(), 'Chamado novo', f'nº {chamado.pk} · {chamado.sala.nome_com_segmento} · '
                f'{chamado.get_tipo_display()}{urgente}', reverse('detalhe_chamado', args=[chamado.pk]),
                f'chamado-{chamado.pk}')


def _prazo_vencido(chamado, agora):
    if chamado.assumido_em is None and chamado.prazo_assumir and chamado.prazo_assumir < agora:
        return chamado.prazo_assumir, 'assumir'
    return chamado.prazo_resolver, 'resolver'


def avisar_atrasos(agora=None):
    """Chamados que passaram a estar atrasados: um e-mail para a equipe (com a lista) e push para quem
    acompanha. Cada prazo vencido é avisado uma vez só (atraso_avisado_para), mesmo com vários processos.
    Roda pelo comando verificar_chamados (tarefa de hora em hora) e, a cada 2 minutos no máximo,
    quando alguém da equipe está com o sistema aberto. Devolve quantos chamados foram avisados."""
    from django.db.models import Q

    from ..models import Chamado
    from . import push
    from .sla import filtro_atrasados
    agora = agora or timezone.now()
    avisados = []
    for chamado in Chamado.objects.filter(filtro_atrasados(agora)).select_related('sala'):
        vencido, acao = _prazo_vencido(chamado, agora)
        if vencido is None:
            continue
        # Marca antes de avisar; se outro processo marcou primeiro, este não avisa de novo
        marcou = (Chamado.objects.filter(pk=chamado.pk)
                  .filter(Q(atraso_avisado_para__isnull=True) | ~Q(atraso_avisado_para=vencido))
                  .update(atraso_avisado_para=vencido))
        if marcou:
            avisados.append((chamado, acao))
    if not avisados:
        return 0
    linhas = []
    for chamado, acao in avisados:
        endereco = link(reverse('detalhe_chamado', args=[chamado.pk]))
        linhas.append(f'- {chamado.resumo_curto} (prazo para {acao} vencido)' + (f'\n  {endereco}' if endereco else ''))
    urgente = any(chamado.impede_aula for chamado, _ in avisados)
    assunto = (f'{"URGENTE · " if urgente else ""}'
               + (f'Chamado nº {avisados[0][0].pk} atrasado' if len(avisados) == 1 else f'{len(avisados)} chamados atrasados'))
    enviar_depois(assunto, 'Estes chamados das salas passaram do prazo:\n\n' + '\n'.join(linhas) + '\n',
                  [p.email for p in equipe()])
    if len(avisados) == 1:
        chamado = avisados[0][0]
        push.enviar(quem_acompanha(), 'Chamado atrasado', chamado.resumo_curto,
                    reverse('detalhe_chamado', args=[chamado.pk]), f'atraso-{chamado.pk}')
    else:
        push.enviar(quem_acompanha(), f'{len(avisados)} chamados atrasados',
                    '\n'.join(c.resumo_curto for c, _ in avisados[:3]), reverse('painel_controle'), 'atrasos')
    return len(avisados)
