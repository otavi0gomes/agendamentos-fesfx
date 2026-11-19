# Tarefa diária pelo computador da escola

A tarefa diária faz o backup do banco, manda a cópia por e-mail aos administradores, os lembretes da véspera, o resumo de domingo e a limpeza (veja `docs/PUBLICAR_PYTHONANYWHERE.md`). Na conta gratuita do PythonAnywhere não há tarefa agendada, então um computador da escola, que fica ligado, pede ao site uma vez por dia para rodá-la.

O site só aceita o pedido com a chave `TAREFAS_CHAVE` do `.env`. Sem a chave, o endereço nem existe. A tarefa roda no máximo uma vez por dia; se der erro, pode tentar de novo.

## 1. Criar a chave no site

No Bash do PythonAnywhere, uma vez só (cria a chave e põe no `.env` sem ela aparecer na tela):

```bash
cd ~/agendamentos && python -c "import secrets; print('TAREFAS_CHAVE=' + secrets.token_urlsafe(32))" >> .env
```

Depois, **Reload** na aba Web.

## 2. Guardar a mesma chave no computador da escola

Crie o arquivo `%USERPROFILE%\.agendamentos-tarefas-chave` (por exemplo `C:\Users\TI\.agendamentos-tarefas-chave`) com a chave numa linha só, sem `TAREFAS_CHAVE=`. Esse arquivo não vai para o git.

Para conferir a chave do site: `grep TAREFAS_CHAVE ~/agendamentos/.env` no Bash do PythonAnywhere.

## 3. Testar

No computador da escola, na pasta do projeto:

```bash
python scripts/tarefa_diaria_remota.py --site https://SEUUSUARIO.pythonanywhere.com
```

Deve aparecer `OK` e as linhas da tarefa (Backup, Lembretes...). Cada execução fica anotada em `%USERPROFILE%\agendamentos-tarefa-diaria.log`. Rodar de novo no mesmo dia responde "já rodou hoje", o que não é erro.

## 4. Agendar no Windows

No Prompt de Comando (troque o caminho do Python e do projeto se forem outros):

```bat
schtasks /Create /TN "Agendamentos FESFX - tarefa diaria" /SC DAILY /ST 18:00 /F /TR "\"C:\Users\TI\Downloads\ProjetoTE\.venv\Scripts\python.exe\" \"C:\Users\TI\Downloads\ProjetoTE\scripts\tarefa_diaria_remota.py\" --site https://SEUUSUARIO.pythonanywhere.com"
```

Para ver se rodou: **Agendador de Tarefas** → "Agendamentos FESFX - tarefa diaria" (coluna "Resultado da última execução": `0x0` é sucesso) ou o arquivo de log.

O computador precisa estar ligado às 18:00. Se ele estiver desligado nesse horário, marque nas propriedades da tarefa "Executar a tarefa assim que possível após uma inicialização agendada ter sido perdida".

## Trocar a chave

Repita o passo 1 depois de apagar a linha `TAREFAS_CHAVE=` antiga do `.env`, e atualize o arquivo do passo 2.
