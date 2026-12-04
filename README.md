<div align="center">

<img src="agendamentos/static/agendamentos/images/icone-192.png" alt="FESFX" width="96">

# Sistema de Agendamentos FESFX

**Reserva de ambientes da escola** (Laboratório de Informática, Sala Invertida, Anfiteatro e outros que forem cadastrados) por data, turno e horário de aula.

[![Testes](https://github.com/otavi0gomes/agendamentos-fesfx/actions/workflows/testes.yml/badge.svg)](https://github.com/otavi0gomes/agendamentos-fesfx/actions/workflows/testes.yml)
[![Versão](https://img.shields.io/github/v/tag/otavi0gomes/agendamentos-fesfx?include_prereleases&sort=semver&label=versão&color=orange)](CHANGELOG.md)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.0-092E20?logo=django&logoColor=white)
![Banco](https://img.shields.io/badge/banco-SQLite-003B57?logo=sqlite&logoColor=white)
![Idioma](https://img.shields.io/badge/idioma-português-009C3B)

[📸 Telas](#-telas) · [✨ Funcionalidades](#-funcionalidades) · [🚀 Instalação](#-instalação) · [🧪 Testes](#-testes) · [🌐 Publicar](#-publicar-na-web) · [📚 Documentação](#-documentação)

</div>

---

## 📸 Telas

> Os prints usam dados fictícios, gerados por `python manage.py popular_demo`.

### Início do professor
A aula de agora, os horários livres de hoje em cada ambiente e as aulas que ainda pedem check-in.

![Início do professor](docs/img/telas/inicio.png)

### Agenda do dia
Todos os ambientes e horários numa grade. Um clique num horário **Livre** já abre a reserva preenchida.

![Agenda do dia](docs/img/telas/agenda-dia.png)

<table>
  <tr>
    <td width="50%" valign="top">
      <b>🗓️ Agenda do mês</b><br>
      <sub>Dias fechados em vermelho; um clique abre a grade do dia.</sub><br><br>
      <img src="docs/img/telas/agenda-mes.png" alt="Agenda do mês">
    </td>
    <td width="50%" valign="top">
      <b>📋 Reservas</b><br>
      <sub>Busca, filtros rápidos, cards ou lista, e ações em lote.</sub><br><br>
      <img src="docs/img/telas/reservas.png" alt="Reservas">
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <b>🌙 Tema escuro</b><br>
      <sub>Troca com um clique e fica guardado no navegador.</sub><br><br>
      <img src="docs/img/telas/agenda-escuro.png" alt="Agenda no tema escuro">
    </td>
    <td width="50%" valign="top">
      <b>🔓 Horários sem login</b><br>
      <sub>Livre, ocupado ou fechado, sem mostrar nomes.</sub><br><br>
      <img src="docs/img/telas/agenda-publica.png" alt="Horários dos ambientes, sem login">
    </td>
  </tr>
</table>

### 📱 No celular

<p align="center">
  <img src="docs/img/telas/celular.png" alt="Início no celular" width="260">
  &nbsp;&nbsp;&nbsp;
  <img src="docs/img/telas/celular-agenda.png" alt="Agenda no celular" width="260">
</p>

---

## ✨ Funcionalidades

| | |
|---|---|
| 🏠 **Início** (`/`) | A aula de agora, os horários livres de hoje e o check-in das aulas que já aconteceram. |
| 📋 **Reservas** (`/reservas/`) | Próximas reservas, busca (turma, aula, professor, ambiente, turno ou segmento, com ou sem acento), filtros, **Repetir** na semana seguinte e **Desfazer** uma exclusão. |
| 🗓️ **Agenda** (`/disponibilidade/`) | Grade do dia com todos os ambientes; um clique num horário livre abre a reserva já preenchida, e "Selecionar vários horários" reserva vários de uma vez. Visões **Dia · Semana · Mês**. |
| 🧠 **Formulário inteligente** | Mostra só horários e turmas possíveis, marca os ocupados e reserva vários horários do mesmo dia de uma vez. |
| 🔁 **Recorrência** | Diária (com opção de pular fins de semana) ou semanal; avisa os conflitos e cria só as datas livres. A série é excluída junta. |
| 📊 **Histórico e relatórios** | Uso por ambiente, turno, dia da semana e turma, com check-in e "Não utilizado". **PDF** com logo e **CSV**. |
| 👥 **Papéis** | Professores veem só as próprias reservas; a **coordenação** vê e gerencia todas, e o dono recebe um e-mail quando a reserva dele é alterada. |
| ⏳ **Prazo para reservar** | De manhã, o professor reserva com um horário de antecedência; à tarde, até as 9h30 do dia. Depois disso, a reserva vira um pedido que a Tecnologia Educacional aprova em "Reservas para aprovação", no Painel. |
| 🔔 **Avisos por e-mail** | Lembrete na véspera, resumo da semana e convite para o calendário (Google Agenda, Outlook). |
| 🔓 **Horários sem login** (`/agenda-publica/`) | Livre, ocupado ou fechado, sem nomes; para reservar, entra e cai direto na janela de reserva. |
| 🏫 **Turmas e segmentos** | Por ano letivo, cadastro de várias de uma vez, cópia para o ano seguinte e cor de cada segmento. |
| 📅 **Dias sem aula** | Feriados, recessos e férias fecham a Agenda e as reservas. Domingo é fechado sempre. |
| ⚙️ **Configurações** | Antecedência, bloqueio de horário, dias sem aula da semana, ambiente padrão e domínios do cadastro, sem mexer no `.env`. |
| 🕵️ **Alterações de reservas** | Quem criou, alterou, excluiu ou restaurou cada reserva, e o que mudou. |
| 🧑‍💼 **Usuários e grupos** | Liberar quem se cadastrou, criar contas, mudar papéis, desativar sem perder o histórico e **baixar backup**. |
| 🔐 **Segurança** | Código de 6 dígitos por e-mail a cada login (com "confiar neste navegador"), bloqueio após tentativas erradas, senhas com Argon2, CSP em todas as páginas. |
| 🎨 **Acessibilidade e tema** | Tema claro e escuro, layout para celular com barra inferior e botão de acessibilidade. |

Permissões e acesso: [docs/AUTENTICACAO.md](docs/AUTENTICACAO.md). Regras do sistema: [docs/REGRAS.md](docs/REGRAS.md).

---

## 🚀 Instalação

> 📘 **Guia completo**, passo a passo, com a explicação de cada etapa e uma tabela de problemas comuns: **[docs/INSTALACAO.md](docs/INSTALACAO.md)**.

Requisito: **Python 3.12+**. O banco é **SQLite**: um único arquivo (`db.sqlite3`) na pasta do projeto, sem servidor de banco para instalar.

```powershell
git clone https://github.com/otavi0gomes/agendamentos-fesfx.git
cd agendamentos-fesfx
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

No `.env`, troque a `DJANGO_SECRET_KEY` por um texto longo. O banco já vem configurado:

```ini
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=db.sqlite3
```

Crie o banco, um administrador e ligue o servidor:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Acesse **http://127.0.0.1:8000**. 💡 Em desenvolvimento, o código de acesso "enviado por e-mail" aparece no terminal do `runserver` e na pasta `emails_dev/`. A migração já cadastra os 3 ambientes, os 15 horários de aula e as turmas.

**Dados de exemplo:**

| Comando | O que faz |
|---|---|
| `python manage.py popular_demo` | 🎲 Cria professores e cerca de 80 reservas fictícias (os professores `demo_` não conseguem entrar) |
| `python manage.py popular_demo --realista` | 📈 Enche o mês atual com o perfil de uso de uma escola de verdade |
| `python manage.py popular_demo --limpar` | 🧹 Remove só os dados de exemplo |
| `python manage.py criar_usuario_teste --email E-MAIL` | 👩‍🏫 Cria um professor de teste que entra de verdade (a senha aparece no terminal) |

---

## 🧪 Testes

```powershell
python manage.py test agendamentos --settings=core.settings.test
```

Os testes usam SQLite em memória e não tocam no seu banco. Rodam com o relógio parado numa quarta-feira às 06:30, para não dependerem do dia. No GitHub, rodam sozinhos a cada envio, junto com a verificação de segurança das bibliotecas (o selo **Testes** lá em cima mostra o resultado).

| | |
|---|---|
| 🟨 JavaScript | Com o Node.js instalado, rodam junto; sozinhos: `node --test tests_js/regras.test.js` |
| 🖱️ Ponta a ponta | Um navegador de verdade clica nas telas. Precisam de `pip install -r requirements-dev.txt` (usa o Edge ou o Chrome já instalados) |
| 🧹 Qualidade | `python -m ruff check .` (imports sem uso, nomes errados) |

---

## ⚙️ Configurações

| Módulo | Uso |
|---|---|
| `core.settings.dev` | 🛠️ Desenvolvimento (padrão do `manage.py`). `DEBUG` ligado, e-mails no terminal. |
| `core.settings.prod` | 🌐 Produção (padrão do `wsgi.py`/`asgi.py`). Exige `DJANGO_SECRET_KEY`; HTTPS, cookies seguros e HSTS. |
| `core.settings.test` | 🧪 Testes automatizados. |

Todas as opções do `.env`, comentadas, estão no [`.env.example`](.env.example). Em produção, rode também `python manage.py collectstatic` e `python manage.py createcachetable`; os arquivos estáticos são servidos pelo WhiteNoise.

---

## 🌐 Publicar na web

Passo a passo para o PythonAnywhere, com um **assistente de instalação** que faz quase tudo sozinho: [docs/PUBLICAR_PYTHONANYWHERE.md](docs/PUBLICAR_PYTHONANYWHERE.md). Endereço próprio da escola: [docs/DOMINIO_FSFX.md](docs/DOMINIO_FSFX.md).

⚠️ Antes de publicar, confira o envio de e-mail com `python manage.py testar_email seu@email.com`: sem e-mail, ninguém recebe o código de acesso.

---

## 🗂️ Estrutura

```
core/settings/         configurações por ambiente (dev, prod, test)
agendamentos/
  models.py            Ambiente, Horario, Agendamento, Turma...
  forms.py             formulários (agendamento, registro, perfil, filtros)
  permissoes.py        quem pode agendar, ver tudo e alterar
  services/            recorrência, PDF, avisos e proteção do login
  views/               um arquivo por tela (Início, Reservas, Agenda...)
  management/commands/ comandos (popular_demo, backup_banco, tarefas_diarias...)
  templates/agendamentos/
  static/agendamentos/ estilos em css/01-base.css ... 08-celular-ajustes.css (nessa ordem) e scripts por página
  tests/               testes automatizados
tests_js/              testes de JavaScript
scripts/               entrega de versão e assistente do PythonAnywhere
docs/                  guias e regras
```

---

## 🏷️ Versionamento

Cada versão tem uma tag no git (`git tag` lista todas), uma seção no [CHANGELOG.md](CHANGELOG.md) e o número em `VERSAO`, em `core/settings/base.py`. A entrega de uma versão é feita por um script, que troca a versão, roda os testes, faz o commit, a tag e o pacote:

```powershell
python scripts/entregar.py 0.X.Y-alfa "resumo"
```

---

## 💾 Backup do banco

O administrador baixa um backup pelo menu do usuário (**Baixar backup**). Pelo terminal, mesmo com o sistema em uso:

```powershell
python manage.py backup_banco
```

A tarefa diária (`python manage.py tarefas_diarias`) faz o backup sozinha, guarda as últimas 7 cópias e pode enviar uma por e-mail. A pasta `backups/` não vai para o git.

---

## 📚 Documentação

| Documento | Para quê |
|---|---|
| 📘 [INSTALACAO.md](docs/INSTALACAO.md) | Instalar do zero, passo a passo |
| 🏡 [TRABALHAR_EM_CASA.md](docs/TRABALHAR_EM_CASA.md) | Trabalhar em dois computadores com o git |
| 🌐 [PUBLICAR_PYTHONANYWHERE.md](docs/PUBLICAR_PYTHONANYWHERE.md) | Colocar o sistema no ar |
| 📏 [REGRAS.md](docs/REGRAS.md) | Regras de negócio |
| 🔐 [AUTENTICACAO.md](docs/AUTENTICACAO.md) | Papéis, permissões e login |
| 👩‍🏫 [TESTE_USABILIDADE.md](docs/TESTE_USABILIDADE.md) | Roteiro de teste com professores |
| 📝 [CHANGELOG.md](CHANGELOG.md) | O que mudou em cada versão |
