from django.db import migrations, models


class Migration(migrations.Migration):
    """Observação da reserva (o que o professor vai precisar). Só acrescenta a coluna, vazia nas
    reservas que já existem; desfazer a migração tira a coluna. Funciona em SQLite e MySQL."""

    dependencies = [
        ('agendamentos', '0036_resumo_semanal_e_backup_por_email'),
    ]

    operations = [
        migrations.AddField(
            model_name='agendamento',
            name='observacao',
            field=models.CharField(blank=True, default='', max_length=300, verbose_name='observação'),
        ),
    ]
