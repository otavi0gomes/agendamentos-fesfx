# Publicar no PythonAnywhere (conta gratuita)

Guia para colocar o sistema no ar em `https://SEUUSUARIO.pythonanywhere.com`, sem custo.
Onde aparecer **`SEUUSUARIO`**, use o nome de usuário escolhido no PythonAnywhere.

> **Antes de começar, saiba:**
> - O endereço é `SEUUSUARIO.pythonanywhere.com`. Domínio próprio só no plano pago.
> - A conta gratuita tem recursos limitados e, desde 2026, suporte só pelo fórum.
> - O PythonAnywhere desativa aplicações de contas gratuitas que ficam muito tempo sem confirmação. Na aba **Web** há um botão para estender o prazo; confira o prazo exibido lá e anote no calendário.
> - O sistema **precisa enviar e-mail** para entrar (código de acesso). Isso é configurado no passo 2.

---

## 1. Enviar o código para o GitHub (no computador da escola)

1. Crie uma conta em https://github.com (se ainda não tiver) e um repositório **privado**, por exemplo `agendamentos`, **sem** README.
2. Na pasta do projeto, rode (troque `SEU-GITHUB`):

```bash
git remote add origin https://github.com/SEU-GITHUB/agendamentos.git
```

```bash
git push -u origin main --tags
```

O Git abre o navegador para você entrar no GitHub na primeira vez. O `.env`, os backups e o arquivo de credenciais **não** vão (estão no `.gitignore`).

## 2. Preparar o envio de e-mail

O PythonAnywhere gratuito **bloqueia SMTP**, com uma exceção oficial para o **Gmail**. Por isso o caminho recomendado é uma conta Gmail da escola.

### Opção recomendada: Gmail

1. Crie uma conta Gmail só para o sistema (ex.: `agendamentos.suaescola@gmail.com`).
2. Ative a **Verificação em duas etapas** da conta Google (Conta Google → Segurança).
3. Gere uma **senha de app** em https://myaccount.google.com/apppasswords (nome: "Agendamentos"). Guarde os 16 caracteres; eles vão no `.env` **sem espaços**.

O Gmail pessoal tem limite diário de envio (algumas centenas de mensagens). Para uma escola isso costuma bastar, já que cada login gera no máximo um e-mail e o "confiar neste navegador" reduz bastante o volume.

> O PythonAnywhere avisa que a exceção do Gmail usa endereços fixos e **pode falhar**. Se o teste do passo 6 der erro, use a alternativa abaixo.

### Alternativa: Brevo (API, plano gratuito)

1. Crie uma conta em https://www.brevo.com, cadastre e **verifique o remetente** (o e-mail que vai aparecer como "De").
2. Gere uma **chave de API** (SMTP & API → API Keys).
3. No `.env`, use `EMAIL_PROVEDOR=brevo` e `BREVO_API_KEY=...` (veja o passo 4).
4. Teste se o PythonAnywhere gratuito libera o Brevo, num console Bash (passo 3):

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://api.brevo.com/v3/account
```

`401` significa que o acesso está liberado (só falta a chave). Se aparecer `403` ou um erro de proxy, o site não está na lista do plano gratuito: peça a inclusão no fórum do PythonAnywhere ou use o Gmail.

## 3. Criar a conta e o ambiente no PythonAnywhere

1. Crie a conta gratuita (**Beginner**) em https://www.pythonanywhere.com. O nome de usuário vira o endereço do site.
2. Abra **Consoles → Bash** e rode, um por vez (troque `SEU-GITHUB`):

```bash
git clone https://github.com/SEU-GITHUB/agendamentos.git ~/agendamentos
```

Como o repositório é privado, o Git pede usuário e senha: use seu usuário do GitHub e, como senha, um **token** criado em GitHub → Settings → Developer settings → Personal access tokens (com permissão de leitura do repositório).

```bash
mkvirtualenv --python=python3.13 agendamentos
```

O projeto precisa de Python **3.12 ou mais novo**. Se `python3.13` não existir, tente `python3.12`; se nenhum existir, troque a imagem do sistema em **Account → System image** para a mais recente.

```bash
cd ~/agendamentos && pip install -r requirements.txt
```

## 4. Banco de dados e `.env`

1. Na aba **Databases**, defina uma senha para o MySQL e crie um banco chamado `agenda`. O nome completo fica `SEUUSUARIO$agenda`.
2. Ainda na aba Databases, abra o console do banco e rode (acentos e emojis):

```sql
ALTER DATABASE `SEUUSUARIO$agenda` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

3. Gere uma chave secreta no console Bash e copie o resultado:

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

4. Na aba **Files**, abra a pasta `agendamentos` e crie o arquivo **`.env`** com o conteúdo abaixo, trocando os valores:

```ini
DJANGO_SETTINGS_MODULE=core.settings.prod
DJANGO_SECRET_KEY=cole-aqui-a-chave-gerada
ALLOWED_HOSTS=SEUUSUARIO.pythonanywhere.com

DB_ENGINE=django.db.backends.mysql
DB_NAME=SEUUSUARIO$agenda
DB_USER=SEUUSUARIO
DB_PASSWORD=senha-do-mysql-definida-na-aba-Databases
DB_HOST=SEUUSUARIO.mysql.pythonanywhere-services.com
DB_PORT=3306

# E-mail pelo Gmail (passo 2)
EMAIL_PROVEDOR=smtp
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_HOST_USER=agendamentos.suaescola@gmail.com
EMAIL_HOST_PASSWORD=senhadeappsemespacos
DEFAULT_FROM_EMAIL=agendamentos.suaescola@gmail.com

# Se usar o Brevo, troque o bloco acima por:
# EMAIL_PROVEDOR=brevo
# BREVO_API_KEY=xkeysib-...
# DEFAULT_FROM_EMAIL=remetente-verificado-no-brevo@...
```

Se a conta for da região europeia, o endereço é `SEUUSUARIO.eu.pythonanywhere.com` e o banco fica em `SEUUSUARIO.mysql.eu.pythonanywhere-services.com`.

## 5. Preparar o banco e os arquivos

No console Bash:

```bash
cd ~/agendamentos && workon agendamentos
```

```bash
python manage.py migrate
```

```bash
python manage.py createcachetable
```

```bash
python manage.py collectstatic --noinput
```

```bash
python manage.py createsuperuser
```

Os comandos já usam as configurações de produção, porque o `.env` define `DJANGO_SETTINGS_MODULE`. O `migrate` já cadastra os 3 ambientes, os 15 horários e o grupo Professores. Use um **e-mail real** no superusuário: é para lá que vai o código de acesso.

## 6. Testar o envio de e-mail

```bash
python manage.py testar_email seu-email@exemplo.com
```

Só continue quando a mensagem chegar (confira o spam). Sem e-mail funcionando, ninguém consegue entrar.

## 7. Criar a aplicação web

1. Aba **Web → Add a new web app → Next → Manual configuration** (não use o "Django" automático) e escolha a **mesma versão de Python** do passo 3.
2. Na página da aplicação:
   - **Source code** e **Working directory**: `/home/SEUUSUARIO/agendamentos`
   - **Virtualenv**: `/home/SEUUSUARIO/.virtualenvs/agendamentos`
   - **Static files** (opcional, deixa mais rápido): URL `/static/` → diretório `/home/SEUUSUARIO/agendamentos/staticfiles`
   - **Security → Force HTTPS**: **Enabled**
3. Clique no link do **WSGI configuration file**, apague todo o conteúdo e cole (trocando `SEUUSUARIO`):

```python
import os
import sys

caminho = '/home/SEUUSUARIO/agendamentos'
if caminho not in sys.path:
    sys.path.insert(0, caminho)

os.environ['DJANGO_SETTINGS_MODULE'] = 'core.settings.prod'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

4. Salve e clique em **Reload** no topo da aba Web.
5. Abra `https://SEUUSUARIO.pythonanywhere.com`, entre com o superusuário e o código que chegar por e-mail.

Se aparecer uma página de erro, veja o **Error log** na aba Web.

## Depois de publicado

### Atualizar o sistema com uma versão nova

No computador da escola, depois de mudanças: `git push`. No console Bash do PythonAnywhere:

```bash
cd ~/agendamentos && workon agendamentos && git pull
```

```bash
pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput
```

E clique em **Reload** na aba Web. As mudanças de cada versão estão no `CHANGELOG.md`.

### Backup do banco

```bash
mysqldump -u SEUUSUARIO -h SEUUSUARIO.mysql.pythonanywhere-services.com --no-tablespaces --set-gtid-purged=OFF 'SEUUSUARIO$agenda' > ~/backup-$(date +%F).sql
```

Baixe o arquivo pela aba **Files** e guarde fora do PythonAnywhere.

### Se o e-mail parar de funcionar

Ninguém consegue entrar enquanto o e-mail estiver fora. Para liberar o acesso temporariamente só com senha, acrescente `MFA_ATIVO=false` ao `.env` e clique em **Reload**. Volte para `true` assim que o envio voltar.

### Avisos do `check --deploy`

`python manage.py check --deploy` mostra três avisos que são esperados neste ambiente:

- **W005 (HSTS em subdomínios):** o domínio `pythonanywhere.com` não é da escola.
- **W008 (redirecionamento HTTPS):** quem força o HTTPS é a opção "Force HTTPS" da aba Web.
- **W021 (HSTS preload):** opcional.
