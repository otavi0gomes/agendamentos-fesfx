"""Turma e segmento passam a ser tabelas próprias.

Antes cada reserva guardava a turma como texto livre e o segmento como código
(EF_I, EF_II, EM). Agora a reserva aponta para uma Turma, e a turma pertence a
um Segmento. A migração:

1. cria os 3 segmentos e uma lista inicial de turmas;
2. cria uma turma para cada nome já usado nas reservas (com o segmento mais
   usado com aquele nome) e liga cada reserva à sua turma;
3. remove os campos de texto antigos.

Dá para voltar (migrate agendamentos 0014): os nomes voltam para o texto.
"""

from collections import Counter

import django.db.models.deletion
from django.db import migrations, models

SEGMENTOS = [('EF_I', 'EF I', 1), ('EF_II', 'EF II', 2), ('EM', 'EM', 3)]

# Turmas iniciais, no mesmo padrão das já usadas. A escola ajusta na administração.
TURMAS_INICIAIS = {
    'EF_I': ['1º A', '2º A', '3º A', '4º A', '5º A'],
    'EF_II': ['6º A', '7º A', '8º A', '9º A'],
    'EM': ['1º EM A', '2º EM A', '3º EM A'],
}


def preencher(apps, schema_editor):
    Segmento = apps.get_model('agendamentos', 'Segmento')
    Turma = apps.get_model('agendamentos', 'Turma')
    Agendamento = apps.get_model('agendamentos', 'Agendamento')

    segmentos = {}
    for codigo, nome, ordem in SEGMENTOS:
        segmentos[codigo], _ = Segmento.objects.get_or_create(codigo=codigo, defaults={'nome': nome, 'ordem': ordem})

    # Segmento mais usado para cada nome de turma já gravado
    usos = {}
    for nome, codigo in Agendamento.objects.values_list('turma_texto', 'segmento_codigo'):
        nome = ' '.join((nome or '').split()) or 'Sem turma'
        usos.setdefault(nome, Counter())[codigo if codigo in segmentos else 'EF_I'] += 1

    turmas = {}
    for codigo, nomes in TURMAS_INICIAIS.items():
        for nome in nomes:
            if nome not in usos:
                turmas[nome] = Turma.objects.create(nome=nome, segmento=segmentos[codigo])
    for nome, contagem in usos.items():
        turmas[nome] = Turma.objects.create(nome=nome, segmento=segmentos[contagem.most_common(1)[0][0]])

    for agendamento in Agendamento.objects.all():
        nome = ' '.join((agendamento.turma_texto or '').split()) or 'Sem turma'
        agendamento.turma = turmas[nome]
        agendamento.save(update_fields=['turma'])


def desfazer(apps, schema_editor):
    Agendamento = apps.get_model('agendamentos', 'Agendamento')
    for agendamento in Agendamento.objects.select_related('turma__segmento'):
        agendamento.turma_texto = agendamento.turma.nome
        agendamento.segmento_codigo = agendamento.turma.segmento.codigo
        agendamento.save(update_fields=['turma_texto', 'segmento_codigo'])


class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0014_perfil_finalidade_historico'),
    ]

    operations = [
        migrations.CreateModel(
            name='Segmento',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.CharField(help_text='Código interno (ex.: EF_I)', max_length=10, unique=True)),
                ('nome', models.CharField(help_text='Como aparece no sistema (ex.: EF I)', max_length=50, unique=True)),
                ('ordem', models.PositiveSmallIntegerField(default=0, help_text='Posição nas listas (menor primeiro)')),
                ('ativo', models.BooleanField(default=True)),
            ],
            options={'ordering': ['ordem', 'nome']},
        ),
        migrations.CreateModel(
            name='Turma',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nome', models.CharField(max_length=50, unique=True)),
                ('ativo', models.BooleanField(default=True, help_text='Turmas inativas não aparecem para novas reservas')),
                ('segmento', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT, related_name='turmas', to='agendamentos.segmento',
                )),
            ],
            options={'ordering': ['segmento__ordem', 'nome']},
        ),
        # Os campos de texto antigos mudam de nome para dar lugar à nova ligação
        migrations.RenameField('agendamento', 'turma', 'turma_texto'),
        migrations.RenameField('agendamento', 'segmento', 'segmento_codigo'),
        migrations.AddField(
            model_name='agendamento',
            name='turma',
            field=models.ForeignKey(
                null=True, on_delete=django.db.models.deletion.PROTECT, related_name='agendamentos',
                to='agendamentos.turma',
            ),
        ),
        migrations.RunPython(preencher, desfazer),
        migrations.AlterField(
            model_name='agendamento',
            name='turma',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, related_name='agendamentos', to='agendamentos.turma',
            ),
        ),
        migrations.RemoveField('agendamento', 'turma_texto'),
        migrations.RemoveField('agendamento', 'segmento_codigo'),
    ]
