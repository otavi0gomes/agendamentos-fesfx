import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth.models import User

# Criar usuário de teste
if not User.objects.filter(username='teste').exists():
    user = User.objects.create_user(
        username='teste',
        email='teste@example.com',
        password='teste123456',
        first_name='Usuário Teste'
    )
    print('✓ Usuário criado com sucesso!')
else:
    print('✓ Usuário "teste" já existe')

# Listar usuários
users = User.objects.all()
print(f'\n📋 Usuários cadastrados ({users.count()}):')
for u in users:
    print(f'  └─ Username: {u.username}')
    print(f'     Email: {u.email}')
    print(f'     Nome: {u.first_name}\n')
