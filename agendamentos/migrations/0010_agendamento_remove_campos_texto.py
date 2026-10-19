import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0009_agendamento_novos_campos'),
    ]

    operations = [
        migrations.AlterUniqueTogether(name='agendamento', unique_together=set()),
        migrations.RemoveField(model_name='agendamento', name='ambiente'),
        migrations.RemoveField(model_name='agendamento', name='horario'),
        migrations.RemoveField(model_name='agendamento', name='turno'),
        migrations.RemoveField(model_name='agendamento', name='quantidade_dias'),
        migrations.RenameField(model_name='agendamento', old_name='ambiente_novo', new_name='ambiente'),
        migrations.RenameField(model_name='agendamento', old_name='horario_novo', new_name='horario'),
        migrations.AlterField(
            model_name='agendamento',
            name='ambiente',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='agendamentos', to='agendamentos.ambiente'),
        ),
        migrations.AlterField(
            model_name='agendamento',
            name='horario',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='agendamentos', to='agendamentos.horario'),
        ),
        migrations.AlterField(
            model_name='agendamento',
            name='recorrencia',
            field=models.CharField(choices=[('NENHUMA', 'Não recorrente'), ('DIARIA', 'Diária'), ('SEMANAL', 'Semanal')], default='NENHUMA', max_length=10, verbose_name='Recorrência'),
        ),
        migrations.AlterModelOptions(name='agendamento', options={'ordering': ['data', 'horario__inicio']}),
        migrations.AddConstraint(
            model_name='agendamento',
            constraint=models.UniqueConstraint(fields=('data', 'ambiente', 'horario'), name='agendamento_unico_por_horario'),
        ),
        migrations.AddIndex(
            model_name='agendamento',
            index=models.Index(fields=['usuario', 'data'], name='agendamento_usuario_data'),
        ),
        migrations.AddIndex(
            model_name='agendamento',
            index=models.Index(fields=['data', 'ambiente'], name='agendamento_data_ambiente'),
        ),
    ]
