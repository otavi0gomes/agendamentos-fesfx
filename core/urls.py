from django.contrib import admin
from django.templatetags.static import static
from django.urls import include, path
from django.views.generic import RedirectView

admin.site.site_header = 'Agendamentos CSFX'
admin.site.site_title = 'Agendamentos CSFX'
admin.site.index_title = 'Administração'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('favicon.ico', RedirectView.as_view(url=static('agendamentos/images/logo fsfx.png'), permanent=True)),
    path('', include('agendamentos.urls')),
]
