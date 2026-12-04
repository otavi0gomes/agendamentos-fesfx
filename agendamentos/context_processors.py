from django.conf import settings

from .config import regras
from .novidades import mais_recente
from .permissoes import pode_agendar, pode_atender_chamados, pode_ver_chamados, pode_ver_todos


def permissoes(request):
    """Disponibiliza nos templates a versão do sistema e o que o usuário logado pode fazer"""
    usuario = getattr(request, 'user', None)
    logado = bool(usuario and usuario.is_authenticated)
    real = getattr(request, 'usuario_real', None)
    return {
        # Modo "Ver como": quem é o administrador de verdade e os grupos da pessoa vista
        'usuario_real': real,
        'grupos_vistos': (lambda: ', '.join(usuario.groups.values_list('name', flat=True)) or 'sem grupo') if real else '',
        'pode_agendar': logado and pode_agendar(usuario),
        'pode_ver_todos': logado and pode_ver_todos(usuario),
        # Chamados das salas de aula: quem vê todos e quem atende
        # (consultas lidas só se o template usar)
        'pode_ver_chamados': (lambda: pode_ver_chamados(usuario)) if logado else False,
        'pode_atender_chamados': (lambda: pode_atender_chamados(usuario)) if logado else False,
        # Reservas para aprovação: quem aprova e recusa (também direto na Agenda)
        'pode_aprovar_pedidos': (lambda: _pode_aprovar(usuario)) if logado else False,
        # Professor que já abriu chamado com login: o menu mostra "Meus chamados"
        # Número no botão "Painel" do menu: chamados em aberto e, para quem aprova, reservas para aprovação
        'pendentes_painel': (lambda: pendentes_do_painel(usuario)) if logado else None,
        'tem_chamados': (lambda: usuario.chamados_abertos.exists()) if logado else False,
        'versao': settings.VERSAO,
        'ambiente_aviso': settings.AMBIENTE_AVISO,
        # Chave pública do push (vazia: push desligado); só o aviso dos chamados usa
        'webpush_chave': settings.WEBPUSH_CHAVE_PUBLICA if settings.WEBPUSH_CHAVE_PRIVADA else '',
        # Página Novidades: o menu mostra um ponto até a pessoa ver a mais nova (base.js)
        'novidade_recente': mais_recente(),
        # Card obrigatório "Confirme o uso" (logo depois do login; ver confirmar_uso.py)
        'uso_obrigatorio': getattr(request, 'uso_obrigatorio', None),
        # Só quem não entrou precisa do link para os horários públicos (consulta lida só se usada)
        'agenda_publica_ativa': (lambda: regras().agenda_publica) if not logado else False,
    }


def _pode_aprovar(usuario):
    from .services.pedidos import pode_aprovar
    return pode_aprovar(usuario)


def pendentes_do_painel(usuario):
    """O que espera no Painel: chamados em aberto e, para a Tecnologia Educacional e o administrador
    (quem responde), as reservas para aprovação"""
    from .models import Agendamento, Chamado
    from .services.pedidos import pode_aprovar
    chamados = Chamado.objects.filter(situacao__in=Chamado.EM_ABERTO).count()
    pedidos = Agendamento.objects.filter(aguardando_aprovacao=True).count() if pode_aprovar(usuario) else 0
    return {'chamados': chamados, 'pedidos': pedidos, 'total': chamados + pedidos}
