from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views
from .views import push as push_views
from .views import turmas_professor
from .views import avisos, chamados, configuracoes, dias, novidades, painel, publico, repetir, saude, turmas, usuarios, ver_como
from .views import relatorio_chamados
from .views.relatorios import resumo_do_mes
from .views import agenda as agenda_views
from .views import historico as historico_views
from .views import alterar as alterar_views
from .views.auth import RecuperarSenhaView

senha = 'agendamentos/auth/'

urlpatterns = [
    path('', views.home_agendamento, name='home'),
    path('reservas/', views.pagina_reservas, name='reservas'),
    path('agenda-publica/', publico.agenda_publica, name='agenda_publica'),
    path('manifest.json', publico.manifesto, name='manifesto'),
    path('saude/', saude.saude, name='saude'),
    path('privacidade/', publico.privacidade, name='privacidade'),
    path('reservas/repetir-semana/', repetir.repetir_semana, name='repetir_semana'),
    path('disponibilidade/', views.disponibilidade, name='disponibilidade'),
    path('painel/', painel.painel, name='painel'),
    path('novidades/', novidades.novidades, name='novidades'),
    path('calendario/', views.calendario, name='calendario'),
    path('historico/', views.historico_agendamentos, name='historico'),
    path('relatorios/', views.relatorios, name='relatorios'),
    path('exportar-pdf/', views.exportar_pdf, name='exportar_pdf'),
    path('relatorios/resumo-do-mes/', resumo_do_mes, name='resumo_do_mes'),
    path('relatorios/chamados/', relatorio_chamados.relatorio_chamados_pagina, name='relatorio_chamados'),
    path('relatorios/chamados/planilha/', relatorio_chamados.relatorio_chamados_planilha, name='relatorio_chamados_planilha'),
    path('relatorios/chamados/pdf/', relatorio_chamados.relatorio_chamados_pdf, name='relatorio_chamados_pdf'),
    path('exportar-csv/', views.exportar_csv, name='exportar_csv'),
    path('agendamento/<int:pk>/editar/', views.editar_agendamento, name='editar_agendamento'),
    path('agendamento/<int:pk>/edicao-rapida/', alterar_views.edicao_rapida, name='edicao_rapida'),
    path('agendamento/<int:pk>/deletar/', views.deletar_agendamento, name='deletar_agendamento'),
    path('agendamento/desfazer/', views.desfazer_exclusao, name='desfazer_exclusao'),
    path('reservas/lote/', views.acoes_em_lote, name='acoes_em_lote'),
    path('agendamento/<int:pk>/uso/', views.marcar_uso, name='marcar_uso'),
    path('confirmar-uso/', views.confirmar_uso, name='confirmar_uso'),
    path('api/tarefas-diarias/', configuracoes.api_tarefas_diarias, name='api_tarefas_diarias'),
    path('alteracoes/', views.historico_alteracoes, name='historico_alteracoes'),
    path('reserva/<int:numero>/historico/', historico_views.historico_da_reserva, name='historico_da_reserva'),
    path('agendamento/<int:pk>/calendario.ics', avisos.convite_calendario, name='convite_calendario'),
    path('minhas-reservas.ics', avisos.convite_calendario, name='convite_minhas_reservas'),
    path('calendario/assinatura/<str:token>.ics', avisos.calendario_assinatura, name='calendario_assinatura'),
    path('api/horarios-ocupados/', views.api_horarios_ocupados, name='api_horarios_ocupados'),
    path('agenda/reserva-rapida/', agenda_views.reserva_rapida, name='reserva_rapida'),
    path('api/calendario/', views.api_calendario, name='api_calendario'),
    path('api/pendencias/', views.api_pendencias, name='api_pendencias'),

    # Usuários, grupos e backup (só superusuário)
    path('usuarios/', usuarios.lista_usuarios, name='lista_usuarios'),
    path('usuarios/novo/', usuarios.novo_usuario, name='novo_usuario'),
    path('usuarios/<int:pk>/', usuarios.editar_usuario, name='editar_usuario'),
    path('usuarios/<int:pk>/liberar/', usuarios.liberar_usuario, name='liberar_usuario'),
    path('usuarios/<int:pk>/desativar/', usuarios.desativar_usuario, name='desativar_usuario'),
    path('usuarios/<int:pk>/reativar/', usuarios.reativar_usuario, name='reativar_usuario'),
    path('usuarios/<int:pk>/ver-como/', ver_como.ver_como, name='ver_como'),
    path('ver-como/sair/', ver_como.parar_ver_como, name='parar_ver_como'),
    path('usuarios/<int:pk>/link-senha/', usuarios.enviar_link_senha, name='enviar_link_senha'),
    path('usuarios/grupos/', usuarios.lista_grupos, name='lista_grupos'),
    path('usuarios/grupos/novo/', usuarios.editar_grupo, name='novo_grupo'),
    path('usuarios/grupos/<int:pk>/', usuarios.editar_grupo, name='editar_grupo'),
    path('usuarios/grupos/<int:pk>/excluir/', usuarios.excluir_grupo, name='excluir_grupo'),
    path('turmas/', turmas.lista_turmas, name='lista_turmas'),
    path('turmas/nova/', turmas.editar_turma, name='nova_turma'),
    path('turmas/varias/', turmas.varias_turmas, name='varias_turmas'),
    path('turmas/copiar/', turmas.copiar_turmas, name='copiar_turmas'),
    path('turmas/<int:pk>/', turmas.editar_turma, name='editar_turma'),
    path('turmas/<int:pk>/situacao/', turmas.alternar_turma, name='alternar_turma'),
    path('turmas/<int:pk>/excluir/', turmas.excluir_turma, name='excluir_turma'),
    path('turmas/segmentos/', turmas.lista_segmentos, name='lista_segmentos'),
    path('turmas/segmentos/novo/', turmas.editar_segmento, name='novo_segmento'),
    path('turmas/segmentos/<int:pk>/', turmas.editar_segmento, name='editar_segmento'),
    path('turmas/segmentos/<int:pk>/excluir/', turmas.excluir_segmento, name='excluir_segmento'),
    path('dias-sem-aula/', dias.lista_dias_sem_aula, name='lista_dias_sem_aula'),
    path('dias-sem-aula/<int:pk>/excluir/', dias.excluir_dia_sem_aula, name='excluir_dia_sem_aula'),
    path('configuracoes/', configuracoes.configuracoes, name='configuracoes'),
    path('configuracoes/backup/', configuracoes.manutencao, name='manutencao'),
    path('configuracoes/seguranca/', configuracoes.registro_seguranca, name='registro_seguranca'),
    path('configuracoes/ambientes/', configuracoes.lista_ambientes, name='lista_ambientes'),
    path('configuracoes/ambientes/<int:pk>/', configuracoes.lista_ambientes, name='editar_ambiente'),
    path('configuracoes/ambientes/<int:pk>/situacao/', configuracoes.alternar_ambiente, name='alternar_ambiente'),
    path('configuracoes/ambientes/<int:pk>/qr/', configuracoes.qr_ambiente, name='qr_ambiente'),
    path('configuracoes/ambientes/placas/', configuracoes.placas_ambientes, name='placas_ambientes'),
    path('a/<slug:codigo>/', configuracoes.porta_ambiente, name='porta_ambiente'),
    path('backup/', usuarios.baixar_backup, name='baixar_backup'),
    # Chamados das salas de aula (QR em cada sala)
    path('s/<slug:codigo>/', chamados.abrir_chamado, name='abrir_chamado'),
    path('painel-de-controle/', chamados.painel_controle, name='painel_controle'),
    path('painel-de-controle/reservas-para-aprovacao/', chamados.reservas_para_aprovacao, name='reservas_para_aprovacao'),
    path('painel-de-controle/registrar-atendimento/', chamados.registrar_atendimento, name='registrar_atendimento'),
    path('pedidos-de-reserva/<int:pk>/', chamados.responder_pedido, name='responder_pedido'),
    path('api/chamados-novos/', chamados.api_chamados_novos, name='api_chamados_novos'),
    # Notificação push dos chamados (chega com o sistema fechado)
    path('sw.js', push_views.service_worker, name='service_worker'),
    path('api/push/inscrever/', push_views.inscrever, name='push_inscrever'),
    path('api/push/cancelar/', push_views.cancelar, name='push_cancelar'),
    path('chamados/', chamados.lista_chamados, name='lista_chamados'),
    path('chamados/<int:pk>/', chamados.detalhe_chamado, name='detalhe_chamado'),
    path('chamados/<int:pk>/excluir/', chamados.excluir_chamado, name='excluir_chamado'),
    path('configuracoes/salas/', chamados.lista_salas, name='lista_salas'),
    path('configuracoes/salas/placas/', chamados.placas_salas, name='placas_salas'),
    path('configuracoes/salas/<int:pk>/', chamados.lista_salas, name='editar_sala'),
    path('configuracoes/salas/<int:pk>/situacao/', chamados.alternar_sala, name='alternar_sala'),
    path('configuracoes/salas/<int:pk>/qr/', chamados.qr_sala, name='qr_sala'),
    path('configuracoes/salas/<int:pk>/novo-qr/', chamados.novo_qr_sala, name='novo_qr_sala'),
    path('configuracoes/salas/redes/<int:pk>/desbloquear/', chamados.desbloquear_rede, name='desbloquear_rede'),

    path('registrar/', views.registrar, name='registrar'),
    path('registrar/confirmar/', views.confirmar_cadastro, name='confirmar_cadastro'),
    path('registrar/confirmar/reenviar/', views.reenviar_confirmacao, name='reenviar_confirmacao'),
    path('perfil/confirmar-email/', views.confirmar_troca_email, name='confirmar_troca_email'),
    path('login/', views.fazer_login, name='login'),
    path('login/codigo/', views.verificar_codigo, name='verificar_codigo'),
    path('login/codigo/reenviar/', views.reenviar_codigo, name='reenviar_codigo'),
    path('login/codigo/cancelar/', views.cancelar_verificacao, name='cancelar_verificacao'),
    path('logout/', views.fazer_logout, name='logout'),
    path('perfil/', views.perfil_usuario, name='perfil'),
    path('primeiro-acesso/turmas/', turmas_professor.escolher_turmas, name='escolher_turmas'),

    # Recuperação de senha por e-mail (views prontas do Django com templates próprios)
    path('senha/recuperar/', RecuperarSenhaView.as_view(
        template_name=senha + 'senha_recuperar.html',
        email_template_name=senha + 'senha_email.txt',
        subject_template_name=senha + 'senha_assunto.txt',
        success_url=reverse_lazy('senha_enviada'),
    ), name='senha_recuperar'),
    path('senha/enviada/', auth_views.PasswordResetDoneView.as_view(
        template_name=senha + 'senha_enviada.html',
    ), name='senha_enviada'),
    path('senha/nova/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name=senha + 'senha_nova.html',
        success_url=reverse_lazy('senha_alterada'),
    ), name='senha_nova'),
    path('senha/alterada/', auth_views.PasswordResetCompleteView.as_view(
        template_name=senha + 'senha_alterada.html',
    ), name='senha_alterada'),
]
