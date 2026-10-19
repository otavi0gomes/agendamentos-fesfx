from datetime import time

import django.db.models.deletion
from django.db import migrations, models


def converter_codigos(apps, schema_editor):
    """Liga cada agendamento ao Ambiente e Horario equivalentes aos códigos de texto antigos"""
    Agendamento = apps.get_model('agendamentos', 'Agendamento')
    Ambiente = apps.get_model('agendamentos', 'Ambiente')
    Horario = apps.get_model('agendamentos', 'Horario')

    ambientes = {a.codigo: a for a in Ambiente.objects.all()}
    horarios = {f'{h.inicio:%H:%M}-{h.fim:%H:%M}': h for h in Horario.objects.all()}

    for agendamento in Agendamento.objects.all():
        ambiente = ambientes.get(agendamento.ambiente)
        if ambiente is None:
            ambiente = Ambiente.objects.create(codigo=agendamento.ambiente[:20], nome=agendamento.ambiente)
            ambientes[agendamento.ambiente] = ambiente

        horario = horarios.get(agendamento.horario)
        if horario is None:
            inicio, fim = agendamento.horario.split('-')
            horario = Horario.objects.create(
                turno=agendamento.turno,
                inicio=time.fromisoformat(inicio),
                fim=time.fromisoformat(fim),
            )
            horarios[agendamento.horario] = horario

        agendamento.ambiente_novo = ambiente
        agendamento.horario_novo = horario
        agendamento.save(update_fields=['ambiente_novo', 'horario_novo'])


def reverter_codigos(apps, schema_editor):
    Agendamento = apps.get_model('agendamentos', 'Agendamento')
    for agendamento in Agendamento.objects.select_related('ambiente_novo', 'horario_novo'):
        agendamento.ambiente = agendamento.ambiente_novo.codigo
        agendamento.horario = f'{agendamento.horario_novo.inicio:%H:%M}-{agendamento.horario_novo.fim:%H:%M}'
        agendamento.turno = agendamento.horario_novo.turno
        agendamento.save(update_fields=['ambiente', 'horario', 'turno'])


class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0008_ambiente_horario'),
    ]

    operations = [
        migrations.AddField(
            model_name='agendamento',
            name='ambiente_novo',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='agendamentos.ambiente'),
        ),
        migrations.AddField(
            model_name='agendamento',
            name='horario_novo',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='agendamentos.horario'),
        ),
        migrations.AddField(
            model_name='agendamento',
            name='serie',
            field=models.UUIDField(blank=True, db_index=True, help_text='Agendamentos criados juntos por recorrência compartilham o mesmo valor', null=True),
        ),
        migrations.AddField(
            model_name='agendamento',
            name='criado_em',
            field=models.DateTimeField(auto_now_add=True, null=True),
        ),
        migrations.AddField(
            model_name='agendamento',
            name='atualizado_em',
            field=models.DateTimeField(auto_now=True, null=True),
        ),
        migrations.RunPython(converter_codigos, reverter_codigos),
    ]
