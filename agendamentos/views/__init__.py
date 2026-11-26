# Uma tela por arquivo: reservas (/), agenda (/disponibilidade/), calendario, historico; comum tem o que elas dividem.
# A página Reservas se divide em reservas (lista), card_hoje, alterar (editar, excluir, desfazer, lote) e pendencias.
from .agenda import api_horarios_ocupados, disponibilidade
from .calendario import api_calendario, calendario
from .historico import historico_agendamentos, historico_alteracoes
from .reservas import home_agendamento, pagina_reservas
from .alterar import acoes_em_lote, deletar_agendamento, desfazer_exclusao, editar_agendamento
from .pendencias import api_pendencias, confirmar_uso, marcar_uso, recusar_oferta
from .auth import (
    cancelar_verificacao,
    fazer_login,
    fazer_logout,
    perfil_usuario,
    reenviar_codigo,
    verificar_codigo,
)
from .cadastro import confirmar_cadastro, confirmar_troca_email, reenviar_confirmacao, registrar
from .relatorios import exportar_csv, exportar_pdf, relatorios

__all__ = [
    'acoes_em_lote', 'api_pendencias', 'confirmar_uso', 'marcar_uso', 'recusar_oferta', 'api_calendario', 'api_horarios_ocupados', 'calendario', 'deletar_agendamento', 'desfazer_exclusao', 'disponibilidade', 'editar_agendamento',
    'historico_agendamentos', 'historico_alteracoes', 'home_agendamento', 'pagina_reservas', 'fazer_login', 'fazer_logout', 'perfil_usuario',
    'registrar', 'exportar_csv', 'exportar_pdf', 'relatorios', 'verificar_codigo', 'reenviar_codigo', 'cancelar_verificacao',
    'confirmar_cadastro', 'reenviar_confirmacao', 'confirmar_troca_email',
]
