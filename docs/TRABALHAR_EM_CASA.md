# Trabalhar no projeto em outro computador

O projeto está no GitHub, em repositório **público**:
https://github.com/otavi0gomes/agendamentos-fesfx

O `.env` (senhas), o banco de dados, os backups e os e-mails de teste **não estão** no GitHub, de propósito. Em casa você usa um banco próprio, com dados de exemplo.

## Na primeira vez

O que cada passo faz, e o que fazer quando um deles dá erro, está no [guia de instalação](INSTALACAO.md).

1. Instale o **Git** (git-scm.com) e o **Python 3.13 ou mais novo** (python.org; marque "Add python.exe to PATH").
2. Instale o **Claude** (claude.ai/download, aba Code) e entre com a mesma conta.
3. Baixe o projeto (não precisa de conta). Para enviar mudanças com `git push`, o Git pede para entrar no GitHub na primeira vez; use a conta `otavi0gomes`.

```bash
git clone https://github.com/otavi0gomes/agendamentos-fesfx.git
```

4. Entre na pasta, crie o ambiente Python e instale as dependências:

```bash
cd agendamentos-fesfx
```

```bash
python -m venv venv
```

```bash
venv\Scripts\pip install -r requirements.txt
```

5. Crie o arquivo `.env` copiando o `.env.example` e troque a `DJANGO_SECRET_KEY` por qualquer texto longo. O banco SQLite já vem configurado:

```
DJANGO_SECRET_KEY=qualquer-texto-longo-so-para-casa-1234567890
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=db.sqlite3
```

6. Crie o banco, um administrador e dados de exemplo:

```bash
venv\Scripts\python manage.py migrate
```

```bash
venv\Scripts\python manage.py createsuperuser
```

```bash
venv\Scripts\python manage.py popular_demo
```

7. Para ver o site: `venv\Scripts\python manage.py runserver` e abra http://127.0.0.1:8000. O código de acesso do login aparece no terminal e na pasta `emails_dev/`.

8. Abra a pasta do projeto no Claude. Ele lê o `CLAUDE.md` e já sabe como o projeto funciona e que deve responder em português.

## No dia a dia

- **Ao começar** (em casa ou na escola), traga as mudanças do outro computador:

```bash
git pull
```

- **Ao terminar**, peça ao Claude "faça o commit e envie para o GitHub", ou rode `git push`.
- Não trabalhe nos dois computadores ao mesmo tempo sem dar `git pull` antes.

## Sem instalar nada

Em claude.ai/code dá para abrir o repositório direto no navegador e pedir mudanças. Bom para ajustes rápidos; para ver o site rodando, use a instalação acima.
