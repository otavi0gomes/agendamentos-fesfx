from urllib.parse import urlencode

from django.conf import settings
from django.contrib import admin
from django.http import HttpResponseServerError
from django.shortcuts import redirect
from django.template import loader
from django.templatetags.static import static
from django.middleware.csp import get_nonce
from django.urls import include, path, reverse

admin.site.site_header = 'Agendamentos FESFX'
admin.site.site_title = 'Agendamentos FESFX'
admin.site.index_title = 'Administração'
# Só o administrador entra no painel. A coordenação tem is_staff (é como o papel é marcado),
# mas não tem permissão para nada lá dentro: sem isto, ela abria um painel vazio.
admin.site.has_permission = lambda request: request.user.is_active and request.user.is_superuser


def favicon(request):
    # Calculado a cada pedido: em produção o nome do arquivo vem do manifesto do collectstatic
    return redirect(static('agendamentos/images/logo fsfx.png'), permanent=True)


def login_do_admin(request):
    """O admin usa o login do sistema, que tem a verificação por código no e-mail"""
    destino = request.GET.get('next') or reverse('admin:index')
    return redirect(f"{reverse('login')}?{urlencode({'next': destino})}")


def erro_500(request):
    """Página de erro 500 com o nonce da CSP (o padrão do Django desenha sem a requisição e o
    script do tema era bloqueado). Sem os outros processadores de contexto: o erro pode ser o banco."""
    html = loader.get_template('500.html').render({'csp_nonce': get_nonce(request), 'versao': settings.VERSAO})
    return HttpResponseServerError(html)


handler500 = erro_500

urlpatterns = [
    path(f'{settings.ADMIN_URL}login/', login_do_admin),
    path(settings.ADMIN_URL, admin.site.urls),
    path('favicon.ico', favicon),
    path('', include('agendamentos.urls')),
]
