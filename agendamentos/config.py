"""Regras do sistema ajustáveis pela tela "Configurações" (só administrador).

Enquanto ninguém salvar a tela, valem os valores do .env (RESERVA_MAX_DIAS,
HORARIO_BLOQUEIA_AO_INICIAR, DIAS_FECHADOS, AMBIENTE_PADRAO, CADASTRO_DOMINIOS, AGENDA_PUBLICA, NOTURNO_ATIVO, LEMBRETE_VESPERA,
CONFIRMAR_USO_NO_LOGIN, PRAZO_LISTA_ESPERA, LIGAR_COMPUTADORES, MINUTOS_LIGAR_ANTES,
RESUMO_SEMANAL, BACKUP_POR_EMAIL).
Depois de salva, vale o que está no banco.

Para não consultar o banco a cada uso, as regras ficam em memória por até
CONFIG_SEGUNDOS_EM_MEMORIA (30 s). Salvar a tela limpa a memória do processo que
salvou; os outros processos do servidor passam a usar o valor novo em até 30 s.
"""

import time
from dataclasses import dataclass

from django.conf import settings


@dataclass(frozen=True)
class Regras:
    reserva_max_dias: int            # 0 = sem limite
    horario_bloqueia_ao_iniciar: bool
    dias_fechados: tuple             # dias da semana (0 = segunda ... 6 = domingo)
    ambiente_padrao: str             # código do ambiente que já vem escolhido
    cadastro_dominios: tuple         # domínios aceitos no cadastro (vazio = qualquer)
    agenda_publica: bool             # página de horários sem login ligada
    noturno_ativo: bool              # horários do turno da noite aparecem para reservar
    lembrete_vespera: bool           # a tarefa diária manda o lembrete das reservas do próximo dia
    confirmar_uso_no_login: bool     # card "Confirme o uso" obrigatório ao entrar
    prazo_lista_espera: int          # minutos que um horário liberado fica guardado para a fila
    ligar_computadores: bool = False # Wake-on-LAN antes das aulas reservadas
    resumo_semanal: bool = True      # domingo: as reservas da semana por e-mail
    backup_por_email: bool = True    # cópia do backup diário para os administradores
    minutos_ligar_antes: int = 10    # quantos minutos antes da aula
    chamado_assumir_urgente: int = 15   # prazos dos chamados das salas (minutos de aula)
    chamado_assumir_normal: int = 120
    chamado_resolver_dias: int = 3      # dias de aula


_memoria = {'linha': None, 'expira': 0.0}


def regras_do_env():
    return Regras(
        reserva_max_dias=settings.RESERVA_MAX_DIAS,
        horario_bloqueia_ao_iniciar=settings.HORARIO_BLOQUEIA_AO_INICIAR,
        dias_fechados=tuple(settings.DIAS_FECHADOS),
        ambiente_padrao=settings.AMBIENTE_PADRAO,
        cadastro_dominios=tuple(settings.CADASTRO_DOMINIOS),
        agenda_publica=settings.AGENDA_PUBLICA,
        noturno_ativo=settings.NOTURNO_ATIVO,
        lembrete_vespera=settings.LEMBRETE_VESPERA,
        confirmar_uso_no_login=getattr(settings, 'CONFIRMAR_USO_NO_LOGIN', True),
        prazo_lista_espera=getattr(settings, 'PRAZO_LISTA_ESPERA', 60),
        ligar_computadores=getattr(settings, 'LIGAR_COMPUTADORES', False),
        minutos_ligar_antes=getattr(settings, 'MINUTOS_LIGAR_ANTES', 10),
        resumo_semanal=getattr(settings, 'RESUMO_SEMANAL', True),
        backup_por_email=getattr(settings, 'BACKUP_POR_EMAIL', True),
    )


def esquecer():
    """Chamado ao salvar a tela: a próxima leitura busca de novo no banco"""
    _memoria['linha'] = None
    _memoria['expira'] = 0.0


def _linha():
    segundos = getattr(settings, 'CONFIG_SEGUNDOS_EM_MEMORIA', 30)
    agora = time.monotonic()
    if segundos and _memoria['expira'] > agora:
        return _memoria['linha']
    from .models import Configuracao
    linha = Configuracao.objects.select_related('ambiente_padrao').filter(pk=1).first()
    _memoria['linha'], _memoria['expira'] = linha, agora + segundos
    return linha


def regras():
    linha = _linha()
    if linha is None:
        return regras_do_env()
    return Regras(
        reserva_max_dias=linha.reserva_max_dias,
        horario_bloqueia_ao_iniciar=linha.horario_bloqueia_ao_iniciar,
        dias_fechados=linha.lista_dias_fechados(),
        ambiente_padrao=linha.ambiente_padrao.codigo if linha.ambiente_padrao else settings.AMBIENTE_PADRAO,
        cadastro_dominios=linha.lista_dominios(),
        agenda_publica=linha.agenda_publica,
        noturno_ativo=linha.noturno_ativo,
        lembrete_vespera=linha.lembrete_vespera,
        confirmar_uso_no_login=linha.confirmar_uso_no_login,
        prazo_lista_espera=linha.prazo_lista_espera,
        ligar_computadores=linha.ligar_computadores,
        minutos_ligar_antes=linha.minutos_ligar_antes,
        resumo_semanal=linha.resumo_semanal,
        backup_por_email=linha.backup_por_email,
        chamado_assumir_urgente=linha.chamado_assumir_urgente,
        chamado_assumir_normal=linha.chamado_assumir_normal,
        chamado_resolver_dias=linha.chamado_resolver_dias,
    )


def horarios_em_uso():
    """Horários ativos que podem ser reservados agora (sem os da noite, se o turno estiver desligado)"""
    from .models import Horario
    horarios = Horario.objects.filter(ativo=True)
    if not regras().noturno_ativo:
        horarios = horarios.exclude(turno=Horario.NOTURNO)
    return horarios
