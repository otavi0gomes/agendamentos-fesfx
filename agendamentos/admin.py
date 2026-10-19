from django.contrib import admin
from .models import Agendamento

@admin.register(Agendamento)
class AgendamentoAdmin(admin.ModelAdmin):
   list_display = ('data', 'ambiente', 'turno', 'horario', 'professor')
   
   class Media:
      js = ('agendamentos/js/filtro_horarios.js',)

# Register your models here.
