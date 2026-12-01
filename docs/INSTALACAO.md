# Guia de instalação

Este guia instala o Sistema de Agendamentos FESFX do zero, explicando **o que** cada passo faz e **por que** ele é necessário. Ele serve para quem vai desenvolver o sistema, para quem vai instalá-lo num computador da escola e como ponto de partida para quem vai publicá-lo na internet.

Ao final você terá o sistema rodando em `http://127.0.0.1:8000`, com um administrador, dados de exemplo e os testes passando.

> **Convenções deste guia**
> - Os comandos são para o **PowerShell do Windows**. Quando o Linux ou o macOS forem diferentes, há uma observação.
> - Todos os comandos rodam **dentro da pasta do projeto** (a que tem o arquivo `manage.py`).
> - Texto em `MAIÚSCULAS` dentro de um comando é para você trocar pelo seu valor.

---

## Sumário

1. [Como o sistema funciona (visão geral)](#1-como-o-sistema-funciona-visão-geral)
2. [Escolha o seu caminho](#2-escolha-o-seu-caminho)
3. [Pré-requisitos](#3-pré-requisitos)
4. [Baixar o código](#4-baixar-o-código)
5. [Ambiente virtual do Python](#5-ambiente-virtual-do-python)
6. [Instalar as dependências](#6-instalar-as-dependências)
7. [O arquivo `.env`](#7-o-arquivo-env)
8. [Criar o banco de dados](#8-criar-o-banco-de-dados)
9. [Primeiro acesso](#9-primeiro-acesso)
10. [Dados de exemplo e contas de teste](#10-dados-de-exemplo-e-contas-de-teste)
11. [Conferir a instalação](#11-conferir-a-instalação)
12. [Envio de e-mail de verdade](#12-envio-de-e-mail-de-verdade)
13. [Da instalação local para a produção](#13-da-instalação-local-para-a-produção)
14. [Problemas comuns](#14-problemas-comuns)
15. [Referência rápida](#15-referência-rápida)

---

## 1. Como o sistema funciona (visão geral)

O sistema é uma aplicação web em **Django** (um framework de Python). Entender as peças ajuda a saber onde mexer quando algo dá errado:

```
  Navegador  ──►  Django (manage.py runserver, ou o servidor WSGI em produção)
                    │
                    ├── core/settings/       qual configuração usar: dev, prod ou test
                    │      └── lê o .env      segredos e escolhas desta instalação
                    │
                    ├── agendamentos/        o sistema em si (telas, regras, testes)
                    │
                    ├── Banco de dados       SQLite (um arquivo) ou MySQL (um servidor)
                    │
                    └── E-mail               código de acesso, avisos e lembretes
```

Três ideias importantes:

- **O código é igual em todo lugar; o que muda é o `.env`.** O mesmo código roda no seu computador, no da escola e no servidor. O que muda de um para outro (senha do banco, chave secreta, como enviar e-mail) fica no arquivo `.env`, que **nunca** vai para o Git.
- **Há três conjuntos de configurações**, em `core/settings/`:

  | Módulo | Quando é usado | O que ele faz de diferente |
  |---|---|---|
  | `core.settings.dev` | Padrão do `manage.py` | Mostra os erros em detalhe; e-mails aparecem no terminal; gera uma chave secreta se faltar |
  | `core.settings.prod` | Servidor publicado | Exige chave secreta; liga HTTPS, cookies seguros e cache no banco |
  | `core.settings.test` | Testes automáticos | Banco SQLite na memória, apagado no fim |

- **Entrar no sistema exige e-mail.** Todo login pede um código de 6 dígitos enviado por e-mail (verificação em duas etapas). Em desenvolvimento isso é simulado: o "e-mail" aparece no terminal. Em produção, sem e-mail configurado, **ninguém entra**.

---

## 2. Escolha o seu caminho

| Situação | Banco | Siga |
|---|---|---|
| Desenvolver ou experimentar no seu computador | **SQLite** (nada para instalar) | Este guia, seções 3 a 11 |
| Computador da escola, com MySQL já instalado | **MySQL** | Este guia, com a variante MySQL da seção 7 |
| Publicar na internet (PythonAnywhere) | SQLite | Seções 1 a 7 para entender e depois [`PUBLICAR_PYTHONANYWHERE.md`](PUBLICAR_PYTHONANYWHERE.md) |

**Na dúvida, use SQLite.** É um banco que mora num único arquivo (`db.sqlite3`), vem junto com o Python e é o mesmo usado na publicação.

---

## 3. Pré-requisitos

| Programa | Versão | Obrigatório? | Para quê |
|---|---|---|---|
| **Python** | 3.12 ou mais novo (recomendado 3.13) | Sim | Rodar o sistema. O Django 6 não funciona em versões anteriores |
| **Git** | qualquer recente | Sim, para baixar e atualizar o código | Controle de versões |
| **Node.js** | 18 ou mais novo | Não | Rodar os testes de JavaScript (sem ele, esses testes são pulados) |
| **MySQL** | 8 | Só no caminho MySQL | Banco de dados da escola |
| **Edge ou Chrome** | qualquer | Não | Testes de ponta a ponta (um navegador de verdade clica nas telas) |

### Instalando no Windows

1. **Python:** baixe em [python.org/downloads](https://www.python.org/downloads/). Na primeira tela do instalador, **marque "Add python.exe to PATH"**. Sem isso, o comando `python` não é encontrado.
2. **Git:** baixe em [git-scm.com](https://git-scm.com/) e aceite as opções padrão.
3. **Node.js** (opcional): baixe a versão LTS em [nodejs.org](https://nodejs.org/).

Feche e abra o PowerShell depois de instalar (o PATH só é lido quando o terminal abre) e confira:

```powershell
python --version
```

```powershell
git --version
```

O primeiro deve mostrar `Python 3.12` ou mais novo. Se mostrar uma versão antiga ou abrir a Microsoft Store, veja [Problemas comuns](#14-problemas-comuns).

> **Linux e macOS:** use o gerenciador de pacotes (`apt install python3 python3-venv git` no Ubuntu; `brew install python git` no macOS). Nesses sistemas o comando costuma ser `python3` em vez de `python`.

---

## 4. Baixar o código

O código está num repositório **privado** do GitHub. Você precisa de uma conta com acesso a ele.

```powershell
git clone https://github.com/otaviogomes1000-debug/agendamentos-csfx.git
```

```powershell
cd agendamentos-csfx
```

Na primeira vez, o Git abre uma janela para entrar no GitHub. Se você recebeu o projeto como `.zip`, basta descompactar e entrar na pasta.

**O que não vem junto, de propósito:** o `.env` (senhas), o banco de dados, os backups e os e-mails de teste. Eles são de cada instalação e estão listados no `.gitignore`.

---

## 5. Ambiente virtual do Python

Um **ambiente virtual** (venv) é uma pasta com um Python só deste projeto. As bibliotecas instaladas nele não se misturam com as de outros projetos nem com as do sistema; se algo estragar, basta apagar a pasta e criar de novo.

```powershell
python -m venv venv
```

Isso cria a pasta `venv/`. Para usá-la, **ative** o ambiente:

```powershell
venv\Scripts\Activate.ps1
```

O início da linha do terminal passa a mostrar `(venv)`. A partir daí, `python` e `pip` são os do ambiente virtual. **Ative de novo toda vez que abrir um terminal novo.**

> **Se a ativação for bloqueada** ("a execução de scripts foi desabilitada neste sistema"), você tem duas saídas:
> - liberar scripts só para o seu usuário: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`; ou
> - não ativar e chamar o Python do ambiente pelo caminho: `venv\Scripts\python manage.py runserver`. Funciona igual.
>
> **Linux e macOS:** `python3 -m venv venv` e `source venv/bin/activate`.

---

## 6. Instalar as dependências

```powershell
pip install -r requirements.txt
```

O `requirements.txt` lista as bibliotecas com a versão exata, para que todas as instalações fiquem iguais:

| Biblioteca | Para que serve |
|---|---|
| `Django` | O framework: telas, banco, login, administração |
| `argon2-cffi` | Guarda as senhas de forma resistente a quem roubar o banco |
| `mysqlclient` | Conversa com o MySQL (não é usado com SQLite, mas é instalado mesmo assim) |
| `python-dotenv` | Lê o arquivo `.env` |
| `reportlab` | Gera os PDFs das reservas |
| `whitenoise` | Entrega CSS, JavaScript e imagens em produção |
| `django-anymail` | Envia e-mail pelas APIs do Brevo ou do Mailgun |
| `segno` | Gera QR codes |

Se você vai **desenvolver** (rodar todos os testes e a verificação de qualidade), instale também:

```powershell
pip install -r requirements-dev.txt
```

Ele traz o **Playwright** (testes de ponta a ponta, que usam o Edge ou o Chrome já instalados) e o **ruff** (aponta imports sem uso e nomes errados). Não instale isso no servidor publicado.

> **Linux e macOS:** o `mysqlclient` precisa das bibliotecas do MySQL para compilar (`sudo apt install libmysqlclient-dev pkg-config` no Ubuntu; `brew install mysql-client pkg-config` no macOS). Se for usar só SQLite e ele der erro, instale o resto sem ele: `grep -v mysqlclient requirements.txt > /tmp/req.txt && pip install -r /tmp/req.txt`.

---

## 7. O arquivo `.env`

O `.env` é um arquivo de texto com uma configuração por linha, no formato `NOME=valor`. O Django lê esse arquivo ao iniciar (o `manage.py` e o `core/settings/base.py` cuidam disso). O projeto traz um modelo comentado, o `.env.example`, com **todas** as opções e o que cada uma faz.

Crie o seu a partir do modelo:

```powershell
copy .env.example .env
```

Depois abra o `.env` num editor (Bloco de Notas, VS Code) e ajuste conforme o caminho escolhido.

### Variante SQLite (desenvolvimento, recomendado)

Troque o bloco `# Banco de dados (MySQL)` inteiro por estas linhas e ajuste a chave:

```ini
DJANGO_SECRET_KEY=qualquer-texto-longo-so-para-desenvolvimento-1234567890
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=db.sqlite3
```

`DB_NAME=db.sqlite3` é um caminho relativo à pasta do projeto: o arquivo do banco será criado ao lado do `manage.py` na seção 8.

### Variante MySQL (computador da escola)

Primeiro crie o banco e um usuário só para o sistema. No cliente do MySQL (MySQL Workbench ou `mysql -u root -p`):

```sql
CREATE DATABASE agenda_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'agenda'@'localhost' IDENTIFIED BY 'TROQUE-ESTA-SENHA';
GRANT ALL PRIVILEGES ON agenda_db.* TO 'agenda'@'localhost';
```

Por que assim:
- **`utf8mb4`** guarda qualquer caractere (acentos, emojis). Mesmo que o banco tenha sido criado de outro jeito, o sistema já pede `utf8mb4` ao conectar.
- **Um usuário próprio** em vez do `root`: se a senha vazar, o estrago fica restrito a este banco.

No `.env`:

```ini
DJANGO_SECRET_KEY=COLE-AQUI-UMA-CHAVE-LONGA
DB_ENGINE=django.db.backends.mysql
DB_NAME=agenda_db
DB_USER=agenda
DB_PASSWORD=TROQUE-ESTA-SENHA
DB_HOST=localhost
DB_PORT=3306
```

### A chave secreta (`DJANGO_SECRET_KEY`)

O Django usa essa chave para assinar sessões, links de recuperação de senha e formulários. Quem a conhece consegue forjar um login. Por isso:

- em desenvolvimento, qualquer texto longo serve (e, se faltar, o sistema gera uma a cada início, o que só faz você precisar entrar de novo);
- em qualquer instalação com dados reais, gere uma chave aleatória e não a reaproveite:

```powershell
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

### E o resto das opções?

Para desenvolver, nada mais é necessário. As demais opções do `.env.example` (e-mail, limites de login, turno da noite, lembretes, backup) têm valores padrão razoáveis. Várias delas também podem ser mudadas depois pela tela **Configurações** do sistema; o que for salvo lá vale no lugar do `.env`.

> **Nunca** envie o `.env` para o Git, por e-mail ou em mensagens. Se uma senha dele vazar, troque-a.

---

## 8. Criar o banco de dados

```powershell
python manage.py migrate
```

O Django guarda a estrutura do banco em **migrações** (arquivos em `agendamentos/migrations/`), numeradas em ordem. O `migrate` aplica as que ainda não foram aplicadas. Num banco vazio, ele:

- cria todas as tabelas;
- cadastra os dados iniciais: os **3 ambientes** (Laboratório de Informática, Sala Invertida, Anfiteatro), os **15 horários de aula**, o grupo **Professores** e a lista de **turmas**.

O mesmo comando é usado para **atualizar** um banco quando chega uma versão nova do código: ele aplica só as migrações novas e mantém os dados. Antes de migrar um banco com dados reais, **faça backup** (`python manage.py backup_banco`).

---

## 9. Primeiro acesso

### Crie o administrador

```powershell
python manage.py createsuperuser
```

O comando pede nome de usuário, e-mail e senha (a senha não aparece enquanto você digita; é normal). Use um **e-mail real** se for uma instalação de verdade: é para lá que vai o código de acesso.

### Ligue o servidor

```powershell
python manage.py runserver
```

Abra **http://127.0.0.1:8000** no navegador e entre com o administrador. O terminal precisa ficar aberto enquanto você usa o sistema; para desligar, `Ctrl+C`.

### Onde está o código de acesso?

Depois da senha, o sistema pede um código de 6 dígitos "enviado por e-mail". Em desenvolvimento, nenhum e-mail sai de verdade: a mensagem aparece **no terminal do `runserver`** e é salva na pasta **`emails_dev/`** (um arquivo por mensagem). Copie o código de lá.

Pronto: o sistema está funcionando. As telas principais são **Início** (`/`), **Reservas** (`/reservas/`) e **Agenda** (`/disponibilidade/`). As telas internas do Django ficam em `/admin/`.

---

## 10. Dados de exemplo e contas de teste

Um sistema vazio não mostra muita coisa. Para preencher com dados fictícios:

```powershell
python manage.py popular_demo
```

Isso cria 5 professores com nome começando em `demo_` (eles **não** conseguem entrar), cerca de 80 reservas nas 3 semanas anteriores e nas 3 seguintes, e 2 séries semanais. Para remover só esses dados, mantendo o resto:

```powershell
python manage.py popular_demo --limpar
```

Para ver o sistema **como um professor**, crie uma conta de teste que entra de verdade (a senha é gerada e mostrada no terminal):

```powershell
python manage.py criar_usuario_teste --email professor@example.com
```

Para cadastrar os professores reais a partir de uma lista de nomes (um por linha, arquivo em UTF-8), use `python manage.py importar_professores ARQUIVO.txt`; com `--mostrar`, ele só mostra o que faria, sem gravar.

---

## 11. Conferir a instalação

Estes comandos são os mesmos que o GitHub roda a cada envio. Se passarem no seu computador, a instalação está completa.

**Testes automáticos** (usam um banco SQLite na memória; não tocam no seu banco):

```powershell
python manage.py test agendamentos --settings=core.settings.test
```

No fim deve aparecer `OK`. Alguns testes podem aparecer como pulados (`skipped`): os de JavaScript sem o Node.js instalado e os de ponta a ponta sem o `requirements-dev.txt`. Os testes rodam com o relógio parado numa quarta-feira às 06:30, para que o resultado não dependa do dia em que você roda; com `$env:TESTES_RELOGIO_REAL=1` antes do comando, usam o relógio de verdade.

**Qualidade do código** (só com o `requirements-dev.txt`):

```powershell
python -m ruff check .
```

**Configuração do Django** (encontra erros de configuração sem abrir o navegador):

```powershell
python manage.py check
```

---

## 12. Envio de e-mail de verdade

Em desenvolvimento, o e-mail simulado basta. Para enviar de verdade (necessário em produção, ou para testar uma conta de e-mail), acrescente ao `.env` um dos blocos comentados do `.env.example`. O mais simples é uma conta **Gmail** só para o sistema, com **senha de app**:

```ini
EMAIL_PROVEDOR=smtp
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_HOST_USER=agendamentos.suaescola@gmail.com
EMAIL_HOST_PASSWORD=senhadeappsemespacos
DEFAULT_FROM_EMAIL=agendamentos.suaescola@gmail.com
```

A senha de app (16 caracteres, escritos aqui sem espaços) é gerada em [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords), com a verificação em duas etapas da conta Google ligada. As alternativas (Brevo e Mailgun, por API) estão no `.env.example` e em [`PUBLICAR_PYTHONANYWHERE.md`](PUBLICAR_PYTHONANYWHERE.md), passo 2.

Teste antes de depender dele:

```powershell
python manage.py testar_email SEU-EMAIL@exemplo.com
```

Só siga em frente quando a mensagem chegar (confira o spam). Para voltar ao e-mail simulado, apague ou comente a linha `EMAIL_PROVEDOR`.

---

## 13. Da instalação local para a produção

A instalação de produção segue os mesmos passos, com estas diferenças:

| | Desenvolvimento | Produção |
|---|---|---|
| Configurações | `core.settings.dev` (padrão) | `DJANGO_SETTINGS_MODULE=core.settings.prod` no `.env` |
| Chave secreta | Qualquer texto | Aleatória e exclusiva, **obrigatória** |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | O endereço do site (ex.: `agendamentos.fsfx.com.br`) |
| E-mail | Simulado no terminal | Real e testado com `testar_email` |
| Servidor | `manage.py runserver` | Servidor WSGI (`core/wsgi.py`), com HTTPS |
| CSS e JavaScript | Servidos pelo Django | `python manage.py collectstatic` e WhiteNoise |
| Cache do limite de login | Na memória | No banco: `python manage.py createcachetable` |
| Tarefa diária | Não precisa | `python manage.py tarefas_diarias` uma vez por dia (backup, lembretes, limpeza) |

O passo a passo completo para o PythonAnywhere, inclusive o **assistente de instalação** (`scripts/instalar_pythonanywhere.py`, que faz quase tudo sozinho), está em [`PUBLICAR_PYTHONANYWHERE.md`](PUBLICAR_PYTHONANYWHERE.md). Endereço próprio da escola: [`DOMINIO_FSFX.md`](DOMINIO_FSFX.md).

Antes de abrir para os professores, rode:

```powershell
python manage.py check --deploy
```

Ele aponta configurações inseguras. Três avisos são esperados no PythonAnywhere (W005, W008 e W021); a explicação está no guia de publicação.

---

## 14. Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| `python` não é reconhecido, ou abre a Microsoft Store | Python fora do PATH | Reinstale marcando "Add python.exe to PATH", ou use `py` no lugar de `python`. Desligue os "aliases de execução de aplicativo" do Python em Configurações do Windows |
| "A execução de scripts foi desabilitada" ao ativar o venv | Política de execução do PowerShell | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, ou use `venv\Scripts\python` sem ativar |
| `ModuleNotFoundError: No module named 'django'` | O ambiente virtual não está ativo | Ative (seção 5) ou chame `venv\Scripts\python` |
| Erro ao instalar o `mysqlclient` | Faltam as bibliotecas do MySQL (Linux/macOS) | Instale-as (seção 6) ou, usando só SQLite, instale sem ele |
| `Access denied for user` | Usuário ou senha do MySQL errados no `.env` | Confira `DB_USER` e `DB_PASSWORD` |
| `Unknown database 'agenda_db'` | O banco não foi criado | Rode o `CREATE DATABASE` da seção 7 |
| `Can't connect to MySQL server` | O serviço do MySQL está parado | Inicie o serviço "MySQL80" em Serviços do Windows |
| `Defina DJANGO_SECRET_KEY no .env para rodar em produção` | Configurações de produção sem chave | Gere a chave (seção 7) e coloque no `.env` |
| `no such table` | Faltou rodar as migrações | `python manage.py migrate` |
| O código de acesso não chega | Em desenvolvimento ele não é enviado | Veja o terminal do `runserver` e a pasta `emails_dev/`. Se definiu `EMAIL_PROVEDOR`, rode `testar_email` |
| "Muitas tentativas" no login | Proteção contra quem tenta adivinhar senhas | Espere 15 minutos. Em desenvolvimento, reiniciar o `runserver` também zera a contagem |
| Erro 400 (Bad Request) | O endereço usado não está em `ALLOWED_HOSTS` | Acrescente o endereço ao `ALLOWED_HOSTS` do `.env` |
| Erro 403 (CSRF) ao enviar formulários em produção | Endereço HTTPS não reconhecido | Confira `ALLOWED_HOSTS` ou defina `CSRF_TRUSTED_ORIGINS` |
| Páginas sem estilo em produção | Faltou juntar os arquivos estáticos | `python manage.py collectstatic --noinput` e recarregue o site |
| `That port is already in use` | Outro `runserver` já está aberto | Feche o outro terminal ou use outra porta: `python manage.py runserver 8001` |

Se o problema não estiver aqui, a mensagem de erro completa (no terminal do `runserver` ou no "Error log" do servidor) quase sempre diz o arquivo e a linha onde começou.

---

## 15. Referência rápida

Instalação completa no Windows com SQLite, do zero:

```powershell
git clone https://github.com/otaviogomes1000-debug/agendamentos-csfx.git
cd agendamentos-csfx
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
copy .env.example .env
# edite o .env: DJANGO_SECRET_KEY, DB_ENGINE=django.db.backends.sqlite3, DB_NAME=db.sqlite3
python manage.py migrate
python manage.py createsuperuser
python manage.py popular_demo
python manage.py test agendamentos --settings=core.settings.test
python manage.py runserver
```

| Comando | O que faz |
|---|---|
| `python manage.py runserver` | Liga o servidor de desenvolvimento |
| `python manage.py migrate` | Cria ou atualiza as tabelas do banco |
| `python manage.py createsuperuser` | Cria um administrador |
| `python manage.py popular_demo` / `--limpar` | Cria / remove dados de exemplo |
| `python manage.py criar_usuario_teste --email E-MAIL` | Cria um professor de teste |
| `python manage.py importar_professores ARQUIVO.txt` | Cadastra professores a partir de uma lista |
| `python manage.py testar_email E-MAIL` | Confere o envio de e-mail |
| `python manage.py backup_banco` | Faz um backup do banco (SQLite ou MySQL) |
| `python manage.py tarefas_diarias` | Backup, lembretes da véspera e limpeza |
| `python manage.py test agendamentos --settings=core.settings.test` | Roda todos os testes |
| `python -m ruff check .` | Verifica a qualidade do código |

**Leia também:** [`REGRAS.md`](REGRAS.md) (regras de negócio), [`AUTENTICACAO.md`](AUTENTICACAO.md) (papéis e acesso), [`TRABALHAR_EM_CASA.md`](TRABALHAR_EM_CASA.md) (dia a dia com Git em dois computadores) e o [`CHANGELOG.md`](../CHANGELOG.md) (o que mudou em cada versão).
