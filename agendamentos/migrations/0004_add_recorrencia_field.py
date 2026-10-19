from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0003_alter_agendamento_horario'),
    ]

    operations = [
        migrations.AddField(
            model_name='agendamento',
            name='recorrencia',
            field=models.CharField(
                max_length=10,
                choices=[('NENHUMA', 'Não recorrente'), ('DIARIA', 'Diário')],
                default='NENHUMA',
                verbose_name='Recorrência',
            ),
        ),
    ]
