from urllib.parse import urlencode

from django.contrib import admin
from django.shortcuts import redirect
from django.templatetags.static import static
from django.urls import include, path, reverse

admin.site.site_header = 'Agendamentos CSFX'
admin.site.site_title = 'Agendamentos CSFX'
admin.site.index_title = 'Administração'


def favicon(request):
    # Calculado a cada pedido: em produção o nome do arquivo vem do manifesto do collectstatic
    return redirect(static('agendamentos/images/logo fsfx.png'), permanent=True)


def login_do_admin(request):
    """O admin usa o login do sistema, que tem a verificação por código no e-mail"""
    destino = request.GET.get('next') or reverse('admin:index')
    return redirect(f"{reverse('login')}?{urlencode({'next': destino})}")


urlpatterns = [
    path('admin/login/', login_do_admin),
    path('admin/', admin.site.urls),
    path('favicon.ico', favicon),
    path('', include('agendamentos.urls')),
]
