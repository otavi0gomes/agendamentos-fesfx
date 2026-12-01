# Sistema de Agendamentos FESFX

Reserva de ambientes da escola (Laboratório de Informática, Sala Invertida, Anfiteatro e outros que forem cadastrados) por data, turno e horário de aula.

## Funcionalidades

- **Reservas** (endereço `/`): próximas reservas, busca (turma, aula, professor, ambiente, turno ou segmento, com ou sem acento), filtros, criação de reserva, **Repetir** uma reserva na semana seguinte e **Desfazer** uma exclusão.
- **Agenda** (endereço `/disponibilidade/`): grade do dia com todos os ambientes e horários. Um clique num horário livre abre ali mesmo a janela de reserva já preenchida, e "Selecionar vários horários" reserva vários de uma vez; o professor clica na própria reserva para alterá-la, e o superusuário, em qualquer uma. Professores veem só as próprias reservas; as dos outros aparecem como "Reservado".
- **Formulário inteligente**: lista os horários e as turmas sem precisar escolher turno nem segmento (eles aparecem ao lado do rótulo conforme a escolha), e marca como "(reservado)" os que já estão ocupados. O botão "+ Adicionar horário" reserva vários horários do mesmo dia de uma vez.
- **Recorrência** (administradores): diária, com opção de pular fins de semana, ou semanal. Se alguma data estiver ocupada, o sistema lista os conflitos e pergunta se deve criar só as livres. A série inteira é salva de uma vez e pode ser excluída junta.
- **Calendário** mensal, **histórico** e **relatórios** (por ambiente, turno, dia da semana e turma) com filtro de período.
- **PDF** das reservas com logo e filtros; **CSV** pelo admin.
- **Coordenação** vê e gerencia as reservas de todos; o dono recebe um e-mail quando a coordenação altera ou exclui a reserva dele.
- **Turmas e segmentos** (administrador): turmas por ano letivo e segmento, cadastro de várias de uma vez, cópia para o ano seguinte e cor de cada segmento.
- **Horários dos ambientes** (`/agenda-publica/`, sem login): livre, ocupado ou fechado, sem nomes; para reservar, entra e já cai na janela de reserva.
- **Configurações** (administrador): antecedência, bloqueio de horário, dias sem aula da semana, ambiente padrão e domínios do cadastro, sem mexer no `.env`.
- **Alterações de reservas** (coordenação e administrador): quem criou, alterou, excluiu ou restaurou cada reserva, e o que mudou.
- **Dias sem aula** (administrador): feriados, recessos e férias fecham a Agenda, o Calendário e as reservas. Domingo é fechado sempre.
- **Usuários e grupos** (administrador): liberar quem se cadastrou, criar contas, mudar papéis, desativar sem perder o histórico, gerenciar grupos e **baixar backup**.
- **Verificação em duas etapas**: código de 6 dígitos enviado por e-mail a cada login, com opção de confiar no navegador por 30 dias.
- Cadastro só com nome e e-mail, confirmado por código; login pelo e-mail (só o administrador tem nome de usuário), recuperação de senha por e-mail, troca de senha no perfil, bloqueio após tentativas de login erradas.
- Tema claro/escuro e layout para celular. Sessão termina ao fechar o navegador; CSP em todas as páginas.

Permissões e acesso: [docs/AUTENTICACAO.md](docs/AUTENTICACAO.md). Teste com professores: [docs/TESTE_USABILIDADE.md](docs/TESTE_USABILIDADE.md). Regras do sistema: [docs/REGRAS.md](docs/REGRAS.md). Instalação: [docs/INSTALACAO.md](docs/INSTALACAO.md). Trabalhar em outro computador: [docs/TRABALHAR_EM_CASA.md](docs/TRABALHAR_EM_CASA.md). Histórico de versões: [CHANGELOG.md](CHANGELOG.md).

## Instalação

Guia completo, passo a passo e com a explicação de cada etapa: [docs/INSTALACAO.md](docs/INSTALACAO.md). Resumo:

Requisitos: Python 3.12+ e MySQL 8 (ou SQLite, usado na publicação gratuita: `DB_ENGINE=django.db.backends.sqlite3`).

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edite o `.env` com os dados do banco e crie as tabelas:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Acesse http://localhost:8000. Em desenvolvimento, o código de acesso enviado por e-mail aparece no terminal do `runserver` e fica salvo na pasta `emails_dev/` (um arquivo por e-mail). A migração já cadastra os 3 ambientes e os 15 horários de aula. Para mudar ambientes e horários, use `/admin/`.

Para criar uma conta de professor de teste, que entra com o e-mail informado em `--email` (a senha é gerada e exibida):

```bash
python manage.py criar_usuario_teste
```

Para ver o sistema com dados, gere professores e agendamentos fictícios: 5 professores com prefixo `demo_`, que não conseguem entrar, cerca de 80 reservas nas 3 semanas anteriores e nas 3 seguintes, e 2 séries semanais.

```bash
python manage.py popular_demo
```

Para remover só esses dados, mantendo o resto:

```bash
python manage.py popular_demo --limpar
```

## Testes

```bash
python manage.py test agendamentos --settings=core.settings.test
```

Os testes usam SQLite em memória e não tocam no MySQL. Com o Node.js instalado, os testes de JavaScript (`tests_js/`) rodam junto; sozinhos:

```bash
node --test tests_js/regras.test.js
```

## Configurações

| Módulo | Uso |
|---|---|
| `core.settings.dev` | Desenvolvimento (padrão do `manage.py`). `DEBUG` ligado, e-mails no terminal. |
| `core.settings.prod` | Produção (padrão do `wsgi.py`/`asgi.py`). Exige `DJANGO_SECRET_KEY`; HTTPS, cookies seguros e HSTS. |
| `core.settings.test` | Testes automatizados. |

Em produção, rode também `python manage.py collectstatic` e `python manage.py createcachetable`. Os arquivos estáticos são servidos pelo WhiteNoise.

## Publicar na web

Passo a passo para o PythonAnywhere (gratuito): [docs/PUBLICAR_PYTHONANYWHERE.md](docs/PUBLICAR_PYTHONANYWHERE.md). Antes de publicar, confira o envio de e-mail com `python manage.py testar_email seu@email.com`: sem e-mail, ninguém recebe o código de acesso.

## Estrutura

```
core/settings/         configurações por ambiente
agendamentos/
  models.py            Ambiente, Horario, Agendamento
  forms.py             formulários (agendamento, registro, perfil, filtros)
  permissoes.py        quem pode agendar, ver tudo e alterar
  services/            recorrência, PDF e proteção do login
  views/               agenda, autenticação e relatórios
  templates/agendamentos/
    base*.html         layouts com menu e mensagens
    partials/          pedaços reaproveitados
  static/agendamentos/ app.css e scripts por página
  tests/               testes automatizados
```

## Versionamento

O projeto usa git com tags de versão semântica (`git tag` lista as versões). Cada mudança relevante é registrada no [CHANGELOG.md](CHANGELOG.md), e o número da versão fica em `VERSAO`, em `core/settings/base.py`.

Para lançar uma nova versão:

1. Atualize `VERSAO` e o `CHANGELOG.md`.
2. Faça o commit.
3. Crie a tag: `git tag -a vX.Y.Z -m "descrição"`.

## Backup do banco

O administrador baixa um backup pelo menu do usuário (**Baixar backup**). Pelo terminal, antes de migrações que alteram dados:

```bash
python manage.py dumpdata --natural-foreign --indent 2 -o backups/backup.json
```

A pasta `backups/` não vai para o git.
