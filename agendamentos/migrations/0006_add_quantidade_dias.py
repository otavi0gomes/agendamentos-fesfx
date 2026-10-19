from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0005_alter_agendamento_segmento'),
    ]

    operations = [
        migrations.AddField(
            model_name='agendamento',
            name='quantidade_dias',
            field=models.PositiveIntegerField(
                default=1,
                verbose_name='Quantidade de dias (recorrente)',
                help_text='Número de dias para repetição diária (apenas admin)'
            ),
        ),
    ]
