# Instruções para o Claude neste projeto

## Idioma

- **Responda sempre em português do Brasil**: mensagens, resumos, listas de tarefas, perguntas e botões.
- Commits, comentários no código, mensagens das telas e documentação também em português.

## O que é

Agenda FESFX: reserva de ambientes da escola (laboratório, sala invertida, anfiteatro) por data e horário de aula. Django 6, Python 3.13+. Telas principais: **Início** (endereço `/`), **Reservas** (`/reservas/`, a lista com busca e filtros), **Agenda** (`/disponibilidade/`: a grade do dia e, no seletor Dia · Semana · Mês, o antigo Calendário), Histórico e Relatórios; cada uma tem seu arquivo em `agendamentos/views/`. O administrador tem também Usuários e grupos, Turmas e segmentos, Dias sem aula, Configurações e Alterações de reservas.

Código no GitHub (público): https://github.com/otavi0gomes/agendamentos-fesfx. Ao começar, `git pull`; ao terminar, commit e `git push`. Guia de instalação (passo a passo explicado e problemas comuns): `docs/INSTALACAO.md`; dia a dia em outro computador: `docs/TRABALHAR_EM_CASA.md`.

Leia antes de mudar regras: `docs/REGRAS.md` (regras de negócio, com perguntas ainda abertas), `CHANGELOG.md` (o que mudou em cada versão) e `docs/AUTENTICACAO.md` (papéis e acesso).

## Ambiente

- Configurações em `core/settings/`: `dev` (padrão do `manage.py`), `prod` (publicação) e `test` (testes, SQLite em memória).
- Segredos e banco ficam no `.env`, que **não vai para o git** (modelo: `.env.example`). Na escola o banco local é MySQL; em casa, use SQLite (`DB_ENGINE=django.db.backends.sqlite3`, `DB_NAME=db.sqlite3`).
- Em desenvolvimento os e-mails (inclusive o código de acesso) aparecem no terminal do servidor e em `emails_dev/`.
- Dados de exemplo: `python manage.py popular_demo` (e `--limpar` para remover). Para apresentar: `python scripts/demonstracao.py preparar` (site de demonstração com banco próprio; roteiro em `docs/APRESENTACAO.md`).

## Comandos

```bash
python manage.py test agendamentos --settings=core.settings.test   # todos os testes (os de JavaScript precisam do Node; os de ponta a ponta, do Playwright)
node --test tests_js/regras.test.js                                 # só os de JavaScript
pip install -r requirements-dev.txt                                 # uma vez: Playwright, para os testes de ponta a ponta
python manage.py test agendamentos.tests.test_e2e --settings=core.settings.test   # só os de ponta a ponta (navegador de verdade)
python -m ruff check .                                              # qualidade do código (imports sem uso, nomes errados)
python manage.py runserver                                          # servidor de desenvolvimento
python manage.py makemigrations agendamentos && python manage.py migrate
python manage.py tarefas_diarias                                    # backup, lembretes da véspera e limpeza (tarefa agendada)
python manage.py backup_banco                                       # só o backup (SQLite ou MySQL)
python scripts/entregar.py X.Y.Z "resumo"                            # entrega de versão (veja abaixo)
python3 scripts/instalar_pythonanywhere.py                          # assistente de instalação (no console do PythonAnywhere)
```

Os testes rodam com o relógio fixo numa quarta-feira às 06:30 (`core/executor_testes.py`); `TESTES_RELOGIO_REAL=1` usa o de verdade. No GitHub, os testes rodam sozinhos a cada envio (`.github/workflows/testes.yml`).

## Como trabalhar aqui

- Rode os testes e o `ruff check .` antes de cada commit; todos precisam passar. Cada mudança nova ganha testes.
- Mudanças de regra entram primeiro em `docs/REGRAS.md`.
- Mudança que os professores vão notar: acrescente também um bloco no topo de `NOVIDADES` em `agendamentos/novidades.py` (página Novidades, em linguagem simples, por papel). Toda entrega: uma linha da versão no topo de `VERSOES`, no mesmo arquivo.
- Fase alfa: as versões são `0.X.Y-alfa` (ex.: `python scripts/entregar.py 0.55.0-alfa "resumo"`). Na beta, as versões serão `0.9X.Y-beta`, começando em `0.90.0-beta` (a `1.0.0` só no fim da beta). O plano para sair dela (congelamento, teste com professores e critérios da beta) está em `docs/SAIDA_DA_ALFA.md`: durante o congelamento, só correções de erro e de texto; pedidos novos vão para a lista "Depois da beta" do mesmo arquivo.
- A versão fica em `VERSAO` (`core/settings/base.py`) e vai no endereço do CSS/JS para o navegador baixar os arquivos novos. A cada entrega: escrever no `CHANGELOG.md` a seção da versão e rodar `python scripts/entregar.py X.Y.Z "resumo"`, que troca `VERSAO`, roda os testes, faz o commit, a tag, o pacote e o envio.
- Pacote para publicar: `git archive --format=zip --prefix=agendamentos/ -o publicar/agendamentos-vX.Y.Z.zip vX.Y.Z`. O passo a passo da publicação no PythonAnywhere (SQLite) está em `docs/PUBLICAR_PYTHONANYWHERE.md`.
- Migrações que mexem em dados precisam funcionar em SQLite (produção) e MySQL, e ter caminho de volta. Antes de migrar um banco com dados reais, faça backup.
- Política de segurança (CSP): nada de `<script>` sem nonce, `onclick=` ou `style=` no HTML; scripts em `agendamentos/static/agendamentos/js/`.
- Nunca coloque senhas, chaves ou o `.env` em commits, arquivos do projeto ou mensagens.
