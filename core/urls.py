from django.contrib import admin
from django.urls import path
from agendamentos.views import home_agendamento, registrar, fazer_login, fazer_logout, editar_agendamento, deletar_agendamento, historico_agendamentos, perfil_usuario, exportar_pdf, relatorios, calendario

urlpatterns = [
   path('admin/', admin.site.urls),
   path('', home_agendamento, name='home'),
   path('registrar/', registrar, name='registrar'),
   path('login/', fazer_login, name='login'),
   path('logout/', fazer_logout, name='logout'),
   path('perfil/', perfil_usuario, name='perfil'),
   path('historico/', historico_agendamentos, name='historico'),
   path('relatorios/', relatorios, name='relatorios'),
   path('calendario/', calendario, name='calendario'),
   path('exportar-pdf/', exportar_pdf, name='exportar_pdf'),
   path('agendamento/<int:pk>/editar/', editar_agendamento, name='editar_agendamento'),
   path('agendamento/<int:pk>/deletar/', deletar_agendamento, name='deletar_agendamento'),
]