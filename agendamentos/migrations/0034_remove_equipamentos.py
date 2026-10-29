# Retira os equipamentos com unidades: cada ambiente volta a ter uma reserva por dia e horário.

from django.db import migrations, models
from django.db.models import Count


def conferir_que_nao_ha_horario_dividido(apps, schema_editor):
    """Equipamentos permitiam mais de uma reserva no mesmo horário. Se ainda houver alguma, para aqui
    (sem apagar nada) e diz quais são, para a escola decidir qual fica."""
    Agendamento = apps.get_model('agendamentos', 'Agendamento')
    divididos = list(Agendamento.objects.values('data', 'ambiente_id', 'horario_id')
                     .annotate(n=Count('pk')).filter(n__gt=1)[:10])
    if divididos:
        lista = '; '.join(f"{d['data']:%d/%m/%Y}, ambiente {d['ambiente_id']}, horário {d['horario_id']}" for d in divididos)
        raise RuntimeError(
            'Há horários com mais de uma reserva (equipamento com unidades): ' + lista +
            '. Exclua as reservas a mais (deixe uma por horário) e rode a migração de novo.')


class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0033_segmento_por_extenso'),
    ]

    operations = [
        migrations.RunPython(conferir_que_nao_ha_horario_dividido, migrations.RunPython.noop),
        # A regra nova entra antes de a antiga sair: o banco nunca fica sem a proteção contra duas reservas
        migrations.AddConstraint(
            model_name='agendamento',
            constraint=models.UniqueConstraint(fields=('data', 'ambiente', 'horario'), name='agendamento_unico_por_horario'),
        ),
        migrations.RemoveConstraint(
            model_name='agendamento',
            name='agendamento_unico_por_vaga',
        ),
        migrations.RemoveField(
            model_name='agendamento',
            name='vaga',
        ),
        migrations.RemoveField(
            model_name='agendamento',
            name='unidades',
        ),
        migrations.RemoveField(
            model_name='ambiente',
            name='unidades',
        ),
    ]
