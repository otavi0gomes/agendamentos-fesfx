"""Lista oficial de turmas da escola, com o segmento de cada uma.

Os códigos são ano + número da turma: 10 a 53 são do EF I (1º ao 5º ano),
60 a 94 do EF II (6º ao 9º ano) e 100 a 303 do EM (1ª à 3ª série).
INTEGRAL, OUTROS, INFANTIL e SINTESE ficam no segmento novo "Outros".

As turmas que não estão na lista são desativadas: somem da nova reserva, mas
as reservas já feitas continuam com elas no histórico.
"""

from django.db import migrations

TURMAS = {
    'EF_I': ['10', '11', '12', '20', '21', '22', '23', '30', '31', '32', '33',
             '40', '41', '42', '43', '50', '51', '52', '53', '54'],
    'EF_II': ['60', '61', '62', '63', '64', '70', '71', '72', '73', '74',
              '80', '81', '82', '83', '84', '90', '91', '92', '93', '94'],
    'EM': ['100', '101', '102', '103', '200', '201', '202', '203', '300', '301', '302', '303'],
    'OUTROS': ['INTEGRAL', 'OUTROS', 'INFANTIL', 'SINTESE'],
}


def aplicar(apps, schema_editor):
    Segmento = apps.get_model('agendamentos', 'Segmento')
    Turma = apps.get_model('agendamentos', 'Turma')

    Segmento.objects.get_or_create(codigo='OUTROS', defaults={'nome': 'Outros', 'ordem': 4})
    segmentos = {s.codigo: s for s in Segmento.objects.all()}

    nomes = []
    for codigo, lista in TURMAS.items():
        for nome in lista:
            nomes.append(nome)
            turma = Turma.objects.filter(nome__iexact=nome).first()
            if turma:
                turma.nome, turma.segmento, turma.ativo = nome, segmentos[codigo], True
                turma.save()
            else:
                Turma.objects.create(nome=nome, segmento=segmentos[codigo])

    Turma.objects.exclude(nome__in=nomes).update(ativo=False)


def desfazer(apps, schema_editor):
    """Volta a ativar as turmas antigas e apaga as novas que ainda não têm reservas"""
    Turma = apps.get_model('agendamentos', 'Turma')
    Segmento = apps.get_model('agendamentos', 'Segmento')
    nomes = [nome for lista in TURMAS.values() for nome in lista]
    Turma.objects.filter(nome__in=nomes, agendamentos__isnull=True).delete()
    Turma.objects.exclude(nome__in=nomes).update(ativo=True)
    Segmento.objects.filter(codigo='OUTROS', turmas__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0015_segmento_turma'),
    ]

    operations = [
        migrations.RunPython(aplicar, desfazer),
    ]
