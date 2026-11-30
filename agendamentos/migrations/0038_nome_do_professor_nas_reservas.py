"""Acerta o nome do professor guardado em cada reserva para o nome atual da conta.

Antes da 0.80, trocar o nome da conta não mudava as reservas já feitas (a Agenda mostrava o nome antigo).
Daqui em diante um sinal mantém o nome em dia (sinais.atualizar_nome_nas_reservas); esta migração acerta
o que já existe. Não há como voltar aos nomes antigos (e não faz falta): o caminho de volta não faz nada.
Funciona em SQLite e MySQL (só leituras e updates simples).
"""
from django.db import migrations


def nome_exibicao(usuario):
    # A mesma regra de usuarios.nome_exibicao (o modelo histórico não tem get_full_name)
    completo = f'{usuario.first_name} {usuario.last_name}'.strip()
    return completo or usuario.first_name or usuario.email or usuario.username


def acertar_nomes(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    Agendamento = apps.get_model('agendamentos', 'Agendamento')
    donos = Agendamento.objects.values_list('usuario_id', flat=True).distinct()
    for usuario in User.objects.filter(pk__in=donos):
        nome = nome_exibicao(usuario)[:100]
        Agendamento.objects.filter(usuario=usuario).exclude(professor=nome).update(professor=nome)


class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0037_observacao_da_reserva'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(acertar_nomes, migrations.RunPython.noop),
    ]
