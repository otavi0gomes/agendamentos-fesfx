"""Início de quem atende os chamados (Tecnologia Educacional e administrador): o que precisa de atenção agora"""
from ..models import Chamado
from . import pedidos, sla


def montar(usuario):
    """Os números do cartão "Precisa de atenção" (no carrossel do Início, com as aulas acontecendo agora)"""
    em_aberto = Chamado.objects.filter(situacao__in=Chamado.EM_ABERTO)
    numeros = {
        'em_aberto': em_aberto.count(),
        'sem_responsavel': em_aberto.filter(situacao=Chamado.ABERTO).count(),
        'impedem': em_aberto.filter(impede_aula=True).count(),
        'atrasados': Chamado.objects.filter(sla.filtro_atrasados()).count(),
        # Só quem aprova vê as reservas para aprovação (a mesma regra do contador do Painel)
        'pedidos': pedidos.pendentes().count() if pedidos.pode_aprovar(usuario) else None,
    }
    return {**numeros, 'tudo_em_dia': not (numeros['em_aberto'] or numeros['pedidos'])}
