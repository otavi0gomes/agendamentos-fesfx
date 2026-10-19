# 🔐 Sistema de Autenticação - Documentação

## ✅ Status: Implementado

Um sistema completo de autenticação foi implementado no Django. Agora o sistema de agendamentos **requer cadastro e login** para ser acessado.

---

## 📋 Funcionalidades Implementadas

### 1. **Registro de Novo Usuário**
- **URL**: `http://localhost:8000/registrar/`
- **Campos**:
  - Nome completo
  - Nome de usuário (username)
  - Email (validado para não duplicar)
  - Senha (com validação de força)
  - Confirmação de senha

### 2. **Login**
- **URL**: `http://localhost:8000/login/`
- **Campos**:
  - Nome de usuário ou Email
  - Senha
- **Redirecionamento**: Após login, usuário vai para a página de agendamentos (`/`)

### 3. **Logout**
- **URL**: `http://localhost:8000/logout/`
- **Ação**: Desconecta o usuário e redireciona para página de login

### 4. **Proteção da View de Agendamento**
- A view `home_agendamento` agora está protegida com `@login_required`
- Usuários não autenticados são redirecionados para `/login/?next=/`
- Após login bem-sucedido, são redirecionados de volta para o agendamento

---

## 🎯 Fluxo de Acesso

```
┌─────────────────────────────────────────┐
│   Usuário acessa http://localhost:8000  │
└────────────┬────────────────────────────┘
             │
             ▼
      ┌──────────────┐
      │ Autenticado? │
      └──────┬───────┘
      No     │     Sim
             │     │
      ┌──────▼─┐  │
      │ /login │  │
      └────────┘  │
             │     │
      ┌──────▼─────▼──────┐
   ┌──┤ Primeira vez?     │
   │  └──────┬────────────┘
   │  Sim    │ Não
   │  │      │
   │  ▼      ▼
   │/registrar/  /login/
   │  │      │
   │  └──┬───┘
   │     ▼
   │   /login/
   │     │
   │ Cria banco de dados
   │ de usuário + faz
   │ login
   │     │
   └────►│
         ▼
      / (agendamentos)
```

---

## 📁 Arquivos Criados/Modificados

### Novos Arquivos
| Arquivo | Descrição |
|---------|-----------|
| `agendamentos/templates/agendamentos/login.html` | Página de login |
| `agendamentos/templates/agendamentos/registrar.html` | Página de registro |

### Arquivos Modificados
| Arquivo | Mudanças |
|---------|----------|
| `agendamentos/forms.py` | ✓ Adicionado `RegistroForm` e `LoginForm` |
| `agendamentos/views.py` | ✓ Adicionado `registrar()`, `fazer_login()`, `fazer_logout()`<br>✓ Protegido `home_agendamento()` com `@login_required` |
| `core/urls.py` | ✓ Adicionadas rotas `/registrar/`, `/login/`, `/logout/` |
| `agendamentos/templates/agendamentos/form_agendamento.html` | ✓ Adicionada navbar com info do usuário<br>✓ Botão de logout |
| `agendamentos/static/agendamentos/css/style.css` | ✓ Estilização de navbar e autenticação |

---

## 🧪 Como Testar

### 1. Registrar Novo Usuário
```
1. Acesse: http://localhost:8000/registrar/
2. Preencha:
   - Nome: "João Silva"
   - Usuário: "joao_silva"
   - Email: "joao@exemplo.com"
   - Senha: "SenhaForte123@"
   - Confirmar senha: "SenhaForte123@"
3. Clique em "Criar Conta"
4. Será redirecionado para login
```

### 2. Fazer Login
```
1. Acesse: http://localhost:8000/login/
2. Preencha:
   - Usuário: "joao_silva"
   - Senha: "SenhaForte123@"
3. Clique em "Entrar"
4. Será redirecionado para página de agendamentos
```

### 3. Ver Perfil e Fazer Logout
```
1. Na página de agendamentos, veja a barra superior (navbar)
2. Mostra: "Olá, João!"
3. Clique em "Sair" para fazer logout
4. Será redirecionado para login
```

---

## 🔒 Segurança Implementada

| Aspecto | Implementação |
|---------|---------------|
| **Senhas** | Hashed com PBKDF2 (Django padrão) |
| **Sessões** | CSRF token em todos os forms |
| **Emails** | Validação de duplicação |
| **Username** | Django User model nativo |
| **Login Required** | `@login_required` decorator |
| **Redirecionar** | Usuários logados vão direto para agendamento |

---

## 📊 Banco de Dados

A tabela `auth_user` (padrão do Django) armazenará:
- `id` - ID do usuário
- `username` - Nome de usuário único
- `first_name` - Nome completo
- `email` - Email único
- `password` - Senha hasheada (nunca em plano texto!)
- `is_active` - Se pode fazer login
- `date_joined` - Quando se registrou

---

## 🚀 Próximos Passos Opcionais

1. **Recuperar Senha**: Implementar email de recuperação
2. **Perfil de Usuário**: Página para editar informações
3. **Meus Agendamentos**: Listagem de agendamentos do usuário
4. **2FA**: Autenticação de dois fatores
5. **Providers OAuth**: Login com Google/GitHub

---

## ⚠️ Notas Importantes

### Desenvolvimento
- Senhas são armazenadas com hash PBKDF2 (seguro)
- Não há como recuperar senha original (por design)
- Use `python manage.py createsuperuser` para admin

### Produção
Before deploying:
```bash
# Ativar HTTPS
SECURE_SSL_REDIRECT = True

# Configurar SECRET_KEY seguro via variável de ambiente
# Usar banco de dados robusto (PostgreSQL, MySQL)
# Implementar rate limiting em login
```

---

## 📞 Troubleshooting

### "Usuário ou senha inválidos"
- Verifique se o usuário foi criado corretamente
- Senhas são case-sensitive
- Tenha certeza de que digitou a senha correta no registro

### "Email já cadastrado"
- Cada email pode ser usado uma única vez
- Use um email diferente para cada usuário

### "Recebeu erro 500"
- Verifique se Django está rodando: `python manage.py runserver`
- Confirme se templates existem em `templates/agendamentos/`

---

**Sistema de autenticação está 100% funcional!** ✅
