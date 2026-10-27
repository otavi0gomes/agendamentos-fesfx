# A conta passa a ser ligada a turmas, não a segmentos. Quem estava ligado a um segmento
# fica ligado às turmas ativas dele do ano atual em diante (e, ao voltar, aos segmentos dessas turmas).

import datetime

from django.db import migrations, models


def segmentos_para_turmas(apps, schema_editor):
    PerfilUsuario = apps.get_model('agendamentos', 'PerfilUsuario')
    Turma = apps.get_model('agendamentos', 'Turma')
    ano = datetime.date.today().year
    for perfil in PerfilUsuario.objects.prefetch_related('segmentos'):
        segmentos = [s.pk for s in perfil.segmentos.all()]
        if segmentos:
            perfil.turmas.set(Turma.objects.filter(segmento_id__in=segmentos, ativo=True, ano__gte=ano))


def turmas_para_segmentos(apps, schema_editor):
    PerfilUsuario = apps.get_model('agendamentos', 'PerfilUsuario')
    for perfil in PerfilUsuario.objects.prefetch_related('turmas'):
        segmentos = {t.segmento_id for t in perfil.turmas.all()}
        if segmentos:
            perfil.segmentos.set(segmentos)


class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0030_segmentos_do_professor'),
    ]

    operations = [
        migrations.AddField(
            model_name='perfilusuario',
            name='turmas',
            field=models.ManyToManyField(blank=True, help_text='Na nova reserva aparecem só estas turmas. Nenhuma marcada: todas.', related_name='perfis', to='agendamentos.turma'),
        ),
        migrations.RunPython(segmentos_para_turmas, turmas_para_segmentos),
        migrations.RemoveField(
            model_name='perfilusuario',
            name='segmentos',
        ),
    ]
