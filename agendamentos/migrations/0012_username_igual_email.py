from django.db import migrations


def username_igual_email(apps, schema_editor):
    """Usuários comuns passam a ser identificados só pelo e-mail.

    O nome de usuário interno vira o próprio e-mail (em minúsculas). O
    administrador (superusuário) mantém o nome de usuário dele. Contas sem
    e-mail, ou cujo e-mail já esteja em uso por outra conta, ficam como estão.
    """
    User = apps.get_model('auth', 'User')
    for usuario in User.objects.filter(is_superuser=False).exclude(email=''):
        email = usuario.email.strip().lower()
        conflito = User.objects.exclude(pk=usuario.pk).filter(username__iexact=email).exists()
        if conflito or usuario.username == email:
            continue
        usuario.username = email
        usuario.email = email
        usuario.save(update_fields=['username', 'email'])


class Migration(migrations.Migration):

    dependencies = [
        ('agendamentos', '0011_grupo_professores'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(username_igual_email, migrations.RunPython.noop),
    ]
