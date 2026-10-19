from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views

senha = 'agendamentos/auth/'

urlpatterns = [
    path('', views.home_agendamento, name='home'),
    path('disponibilidade/', views.disponibilidade, name='disponibilidade'),
    path('calendario/', views.calendario, name='calendario'),
    path('historico/', views.historico_agendamentos, name='historico'),
    path('relatorios/', views.relatorios, name='relatorios'),
    path('exportar-pdf/', views.exportar_pdf, name='exportar_pdf'),
    path('agendamento/<int:pk>/editar/', views.editar_agendamento, name='editar_agendamento'),
    path('agendamento/<int:pk>/deletar/', views.deletar_agendamento, name='deletar_agendamento'),
    path('api/horarios-ocupados/', views.api_horarios_ocupados, name='api_horarios_ocupados'),

    path('registrar/', views.registrar, name='registrar'),
    path('login/', views.fazer_login, name='login'),
    path('login/codigo/', views.verificar_codigo, name='verificar_codigo'),
    path('login/codigo/reenviar/', views.reenviar_codigo, name='reenviar_codigo'),
    path('login/codigo/cancelar/', views.cancelar_verificacao, name='cancelar_verificacao'),
    path('logout/', views.fazer_logout, name='logout'),
    path('perfil/', views.perfil_usuario, name='perfil'),

    # Recuperação de senha por e-mail (views prontas do Django com templates próprios)
    path('senha/recuperar/', auth_views.PasswordResetView.as_view(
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
