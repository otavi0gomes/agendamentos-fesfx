from django.db import migrations

NOME_GRUPO = 'Professores'
PERMISSOES = ['add_agendamento', 'change_agendamento', 'delete_agendamento', 'view_agendamento']


def criar_grupo(apps, schema_editor):
    """Cria o grupo Professores e coloca nele quem já era professor pela regra antiga (is_staff)"""
    from django.contrib.auth.management import create_permissions

    # Garante que as permissões do app existem antes de associá-las
    app_config = apps.get_app_config('agendamentos')
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None

    Group = apps.get_model('auth', 'Group')
    Permission = apps.get_model('auth', 'Permission')
    User = apps.get_model('auth', 'User')

    grupo, _ = Group.objects.get_or_create(name=NOME_GRUPO)
    grupo.permissions.set(Permission.objects.filter(content_type__app_label='agendamentos', codename__in=PERMISSOES))

    for usuario in User.objects.filter(is_staff=True, is_superuser=False):
        usuario.groups.add(grupo)


def remover_grupo(apps, schema_editor):
    apps.get_model('auth', 'Group').objects.filter(name=NOME_GRUPO).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0010_agendamento_remove_campos_texto'),
        ('auth', '0012_alter_user_first_name_max_length'),
        ('contenttypes', '0002_remove_content_type_name'),
    ]

    operations = [
        migrations.RunPython(criar_grupo, remover_grupo),
    ]
