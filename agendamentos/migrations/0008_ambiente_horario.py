from datetime import time

from django.db import migrations, models

AMBIENTES_INICIAIS = [
    ('LAB_INFO', 'Laboratório de Informática'),
    ('SALA_INVER', 'Sala Invertida'),
    ('ANFIT', 'Anfiteatro'),
]

HORARIOS_INICIAIS = [
    ('MATUTINO', [(7, 0, 7, 50), (7, 50, 8, 40), (8, 40, 9, 30), (9, 50, 10, 40), (10, 40, 11, 30), (11, 30, 12, 20)]),
    ('VESPERTINO', [(13, 0, 13, 50), (13, 50, 14, 40), (14, 40, 15, 30), (15, 50, 16, 40), (16, 40, 17, 30), (17, 30, 18, 20)]),
    ('NOTURNO', [(19, 0, 19, 50), (19, 50, 20, 40), (20, 40, 21, 30)]),
]


def criar_dados_iniciais(apps, schema_editor):
    Ambiente = apps.get_model('agendamentos', 'Ambiente')
    Horario = apps.get_model('agendamentos', 'Horario')
    for codigo, nome in AMBIENTES_INICIAIS:
        Ambiente.objects.get_or_create(codigo=codigo, defaults={'nome': nome})
    for turno, faixas in HORARIOS_INICIAIS:
        for h1, m1, h2, m2 in faixas:
            Horario.objects.get_or_create(inicio=time(h1, m1), fim=time(h2, m2), defaults={'turno': turno})


class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0007_merge_20260220_0922'),
    ]

    operations = [
        migrations.CreateModel(
            name='Ambiente',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.SlugField(help_text='Identificador curto, ex.: LAB_INFO', max_length=20, unique=True)),
                ('nome', models.CharField(max_length=100)),
                ('capacidade', models.PositiveIntegerField(blank=True, null=True)),
                ('descricao', models.TextField(blank=True)),
                ('ativo', models.BooleanField(default=True, help_text='Ambientes inativos não aparecem para novas reservas')),
            ],
            options={'ordering': ['nome']},
        ),
        migrations.CreateModel(
            name='Horario',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('turno', models.CharField(choices=[('MATUTINO', 'Matutino'), ('VESPERTINO', 'Vespertino'), ('NOTURNO', 'Noturno')], max_length=10)),
                ('inicio', models.TimeField()),
                ('fim', models.TimeField()),
                ('ativo', models.BooleanField(default=True)),
            ],
            options={
                'ordering': ['inicio'],
                'constraints': [
                    models.UniqueConstraint(fields=('inicio', 'fim'), name='horario_unico'),
                    models.CheckConstraint(condition=models.Q(('fim__gt', models.F('inicio'))), name='horario_fim_apos_inicio'),
                ],
            },
        ),
        migrations.RunPython(criar_dados_iniciais, migrations.RunPython.noop),
    ]
