import csv

from django.contrib import admin
from django.http import HttpResponse
from django.utils import timezone

from .models import (Agendamento, Ambiente, CodigoVerificacao, DiaSemAula, HistoricoReserva, Horario, InteresseHorario,
                     Segmento, Turma)
from .services import historico
from .utils import celula_csv_segura


@admin.register(Ambiente)
class AmbienteAdmin(admin.ModelAdmin):
    list_display = ('nome', 'codigo', 'capacidade', 'ativo')
    list_editable = ('ativo',)
    search_fields = ('nome', 'codigo')
    list_filter = ('ativo',)


@admin.register(Horario)
class HorarioAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'turno', 'inicio', 'fim', 'ativo')
    list_editable = ('ativo',)
    list_filter = ('turno', 'ativo')
    ordering = ('inicio',)


@admin.register(DiaSemAula)
class DiaSemAulaAdmin(admin.ModelAdmin):
    list_display = ('data', 'ambiente', 'descricao')
    list_filter = ('ambiente',)
    date_hierarchy = 'data'
    search_fields = ('descricao',)


@admin.register(Segmento)
class SegmentoAdmin(admin.ModelAdmin):
    list_display = ('nome', 'codigo', 'ordem', 'ativo')
    list_editable = ('ordem', 'ativo')
    search_fields = ('nome', 'codigo')


@admin.register(Turma)
class TurmaAdmin(admin.ModelAdmin):
    list_display = ('nome', 'segmento', 'ativo')
    list_editable = ('segmento', 'ativo')
    list_filter = ('segmento', 'ativo')
    search_fields = ('nome',)
    list_select_related = ('segmento',)


@admin.action(description='Exportar selecionados para CSV')
def exportar_csv(modeladmin, request, queryset):
    resposta = HttpResponse(content_type='text/csv; charset=utf-8')
    resposta['Content-Disposition'] = f'attachment; filename="agendamentos-{timezone.localdate():%Y-%m-%d}.csv"'
    resposta.write('﻿')  # BOM para o Excel reconhecer acentos
    escritor = csv.writer(resposta, delimiter=';')
    escritor.writerow(['Data', 'Horário', 'Turno', 'Ambiente', 'Professor', 'Turma', 'Aula', 'Segmento', 'Recorrência'])
    for a in queryset.select_related('ambiente', 'horario', 'turma__segmento'):
        escritor.writerow([celula_csv_segura(valor) for valor in (
            a.data.strftime('%d/%m/%Y'), str(a.horario), a.get_turno_display(), a.ambiente.nome,
            a.professor, a.turma.nome, a.aula, a.get_segmento_display(), a.get_recorrencia_display(),
        )])
    return resposta


@admin.register(CodigoVerificacao)
class CodigoVerificacaoAdmin(admin.ModelAdmin):
    """Só consulta: mostra quando códigos foram pedidos e usados (o código em si não é guardado)"""
    list_display = ('usuario', 'criado_em', 'expira_em', 'tentativas', 'usado_em')
    list_filter = ('criado_em',)
    search_fields = ('usuario__email', 'usuario__first_name')
    readonly_fields = ('usuario', 'codigo_hash', 'criado_em', 'expira_em', 'tentativas', 'usado_em')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Agendamento)
class AgendamentoAdmin(admin.ModelAdmin):
    list_display = ('data', 'horario', 'turno_display', 'ambiente', 'professor', 'turma', 'aula', 'segmento_display')
    list_filter = ('ambiente', 'horario__turno', 'turma__segmento', 'turma', 'recorrencia', 'data')
    search_fields = ('professor', 'turma__nome', 'aula', 'usuario__email', 'usuario__first_name', 'usuario__last_name')
    date_hierarchy = 'data'
    list_select_related = ('ambiente', 'horario', 'usuario', 'turma__segmento')
    autocomplete_fields = ('usuario',)
    readonly_fields = ('serie', 'criado_em', 'atualizado_em')
    actions = [exportar_csv]
    list_per_page = 50

    def save_model(self, request, obj, form, change):
        antes = historico.retrato(Agendamento.objects.com_relacionados().get(pk=obj.pk)) if change else None
        super().save_model(request, obj, form, change)
        salvo = Agendamento.objects.com_relacionados().get(pk=obj.pk)
        if change:
            mudancas = historico.diferencas(antes, historico.retrato(salvo))
            if mudancas:
                historico.registrar([salvo], HistoricoReserva.ALTERADA, request.user, f'{mudancas} (painel avançado)')
        else:
            historico.registrar([salvo], HistoricoReserva.CRIADA, request.user, 'Pelo painel avançado')

    def delete_model(self, request, obj):
        historico.registrar([obj], HistoricoReserva.EXCLUIDA, request.user, 'Pelo painel avançado')
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        historico.registrar(list(queryset.select_related('ambiente', 'horario', 'turma__segmento')),
                            HistoricoReserva.EXCLUIDA, request.user, 'Pelo painel avançado')
        super().delete_queryset(request, queryset)

    @admin.display(description='Turno', ordering='horario__turno')
    def turno_display(self, obj):
        return obj.get_turno_display()

    @admin.display(description='Segmento', ordering='turma__segmento__ordem')
    def segmento_display(self, obj):
        return obj.get_segmento_display()


@admin.register(HistoricoReserva)
class HistoricoReservaAdmin(admin.ModelAdmin):
    """Só consulta: o histórico não pode ser editado nem apagado pelo painel"""
    list_display = ('quando', 'acao', 'autor_nome', 'reserva', 'detalhes')
    list_filter = ('acao', 'quando')
    search_fields = ('reserva', 'autor_nome', 'detalhes')
    date_hierarchy = 'quando'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(InteresseHorario)
class InteresseHorarioAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'data', 'ambiente', 'turno', 'criado_em')
    list_filter = ('ambiente', 'turno')
