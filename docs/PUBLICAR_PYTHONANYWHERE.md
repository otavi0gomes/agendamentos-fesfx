# Publicar no PythonAnywhere (conta gratuita)

Guia para colocar o sistema no ar em `https://SEUUSUARIO.pythonanywhere.com`, sem custo.
Onde aparecer **`SEUUSUARIO`**, use o nome de usuário escolhido no PythonAnywhere.

> **Antes de começar, saiba:**
> - O endereço é `SEUUSUARIO.pythonanywhere.com`. Domínio próprio só no plano pago.
> - A conta gratuita **não tem MySQL** (desde 2026). O sistema usa **SQLite**: um banco que é um único arquivo (`db.sqlite3`) na pasta do projeto. Para o uso de uma escola ele é suficiente, e o backup é copiar esse arquivo.
> - Também não dá para usar um banco externo: o plano gratuito bloqueia conexões de banco para fora do PythonAnywhere.
> - A conta gratuita tem recursos limitados (512 MB de disco, CPU diária limitada) e, desde 2026, suporte só pelo fórum.
> - O PythonAnywhere desativa aplicações de contas gratuitas que ficam muito tempo sem confirmação. Na aba **Web** há um botão para estender o prazo; confira o prazo exibido lá e anote no calendário.
> - O sistema **precisa enviar e-mail** para entrar (código de acesso). Isso é configurado no passo 2.

> **Atalho: assistente de instalação.** Depois do passo 1 (código no PythonAnywhere) e com os dados de e-mail do passo 2 em mãos, rode no console Bash:
>
> ```bash
> python3 ~/agendamentos/scripts/instalar_pythonanywhere.py
> ```
>
> Ele faz perguntas em português e cuida dos passos 3 a 6: ambiente Python, dependências, `.env` com chave secreta nova, banco, arquivos estáticos, administrador, teste de e-mail, aplicação web, arquivo WSGI e tarefa diária. Com domínio próprio, também ativa o HTTPS quando o CNAME estiver valendo (veja [`DOMINIO_FSFX.md`](DOMINIO_FSFX.md)). Para a aplicação web, ele pede o **token da API**: aba **Account → API token → Create a new API token**. Pode ser rodado de novo sem estragar nada: o que já está feito é mantido. Os passos abaixo continuam valendo para quem preferir fazer à mão ou precisar entender o que o assistente fez.

---

## 1. Levar o código para o PythonAnywhere

Escolha **um** dos caminhos.

### Opção A: arquivo .zip (mais rápido)

No computador da escola, gere o pacote a partir da versão desejada (troque a versão pela tag atual, veja `git tag`):

```bash
git archive --format=zip --prefix=agendamentos/ -o publicar/agendamentos.zip v0.9.1-alfa
```

No PythonAnywhere: aba **Files → Upload a file** e envie o `.zip`. Depois, num console **Bash** (Dashboard → `$ Bash`):

```bash
unzip ~/agendamentos.zip -d ~
```

O `.env`, os backups e o arquivo de credenciais **não** entram no pacote.

### Opção B: GitHub (mais fácil de atualizar depois)

1. Crie um repositório **privado** no GitHub, por exemplo `agendamentos`, **sem** README.
2. Na pasta do projeto, no computador da escola (troque `SEU-GITHUB`):

```bash
git remote add origin https://github.com/SEU-GITHUB/agendamentos.git
```

```bash
git push -u origin main --tags
```

3. No console Bash do PythonAnywhere:

```bash
git clone https://github.com/SEU-GITHUB/agendamentos.git ~/agendamentos
```

Como o repositório é privado, use seu usuário do GitHub e, como senha, um **token** (GitHub → Settings → Developer settings → Personal access tokens, com permissão de leitura).

## 2. Preparar o envio de e-mail

O PythonAnywhere gratuito **bloqueia SMTP**, com uma exceção oficial para o **Gmail**. Por isso o caminho recomendado é uma conta Gmail da escola.

### Opção recomendada: Gmail

1. Crie uma conta Gmail só para o sistema (ex.: `agendamentos.suaescola@gmail.com`).
2. Ative a **Verificação em duas etapas** da conta Google (Conta Google → Segurança).
3. Gere uma **senha de app** em https://myaccount.google.com/apppasswords (nome: "Agendamentos"). Guarde os 16 caracteres; eles vão no `.env` **sem espaços**.

O Gmail pessoal tem limite diário de envio (algumas centenas de mensagens). Para uma escola isso costuma bastar, já que cada login gera no máximo um e-mail e o "confiar neste navegador" reduz bastante o volume.

> O PythonAnywhere avisa que a exceção do Gmail usa endereços fixos e **pode falhar**. Se o teste do passo 5 der erro, use a alternativa abaixo.

### Alternativa: Brevo (API, plano gratuito)

1. Crie uma conta em https://www.brevo.com, cadastre e **verifique o remetente** (o e-mail que vai aparecer como "De").
2. Gere uma **chave de API** (SMTP & API → API Keys).
3. No `.env`, use `EMAIL_PROVEDOR=brevo` e `BREVO_API_KEY=...` (veja o passo 4).
4. Teste se o PythonAnywhere gratuito libera o Brevo, num console Bash:

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://api.brevo.com/v3/account
```

`401` significa que o acesso está liberado (só falta a chave). Se aparecer `403` ou um erro de proxy, o site não está na lista do plano gratuito: peça a inclusão no fórum do PythonAnywhere ou use o Gmail.

## 3. Ambiente Python

No console Bash:

```bash
mkvirtualenv --python=python3.13 agendamentos
```

O projeto precisa de Python **3.12 ou mais novo**. Se `python3.13` não existir, tente `python3.12`; se nenhum existir, troque a imagem do sistema em **Account → System image** para a mais recente.

```bash
cd ~/agendamentos && pip install -r requirements.txt
```

A instalação leva alguns minutos. O pacote `mysqlclient` só é usado com MySQL; se ele der erro de compilação, instale o resto sem ele:

```bash
grep -v mysqlclient requirements.txt > /tmp/req.txt && pip install -r /tmp/req.txt
```

## 4. Chave secreta e `.env`

1. Gere uma chave secreta no console Bash e copie o resultado:

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

2. Na aba **Files**, abra a pasta `agendamentos`, crie o arquivo **`.env`** (campo "New file") com o conteúdo abaixo e troque os valores:

```ini
DJANGO_SETTINGS_MODULE=core.settings.prod
DJANGO_SECRET_KEY=cole-aqui-a-chave-gerada
ALLOWED_HOSTS=SEUUSUARIO.pythonanywhere.com

DB_ENGINE=django.db.backends.sqlite3
DB_NAME=/home/SEUUSUARIO/agendamentos/db.sqlite3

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

# Endereço do site (links nos lembretes) e quem recebe um e-mail quando o site dá erro
SITE_URL=https://SEUUSUARIO.pythonanywhere.com
ADMINS=ti@suaescola.com

# Onde ficam as cópias do backup diário (passo "Tarefa diária")
BACKUP_PASTA=/home/SEUUSUARIO/backups
```

Se a conta for da região europeia, o endereço é `SEUUSUARIO.eu.pythonanywhere.com`.

## 5. Preparar o banco, os arquivos e testar o e-mail

No console Bash (os comandos já usam as configurações de produção, porque o `.env` define `DJANGO_SETTINGS_MODULE`):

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

O `migrate` cria o arquivo `db.sqlite3` e já cadastra os 3 ambientes, os 15 horários e o grupo Professores. Use um **e-mail real** no superusuário: é para lá que vai o código de acesso.

Teste o envio de e-mail e só continue quando a mensagem chegar (confira o spam):

```bash
python manage.py testar_email seu-email@exemplo.com
```

## 6. Criar a aplicação web

1. Aba **Web → Add a new web app → Next → Manual configuration** (não use o "Django" automático) e escolha a **mesma versão de Python** do passo 3.
2. Na página da aplicação:
   - **Source code** e **Working directory**: `/home/SEUUSUARIO/agendamentos`
   - **Virtualenv**: `/home/SEUUSUARIO/.virtualenvs/agendamentos`
   - **Static files**: deixe **sem** nenhuma linha para `/static/`. Quem entrega os estilos, scripts, fontes e imagens é o WhiteNoise (já no sistema), que manda o navegador guardar cada arquivo por um ano (o nome do arquivo muda a cada versão, então nunca fica uma cópia velha). Com a linha do PythonAnywhere, os arquivos chegam sem essa instrução e o navegador pergunta por eles de novo a cada página.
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

### Atualizar o sistema com uma versão nova (um comando)

Envie o `.zip` da versão pela aba **Files** (para a pasta de cima, `~`) e, no console Bash:

```bash
cd ~/agendamentos && workon agendamentos
```

```bash
python scripts/atualizar_servidor.py ~/agendamentos-vX.Y.Z.zip
```

O script faz, na ordem, e para no primeiro erro: backup do banco e teste do backup (`testar_backup`), descompacta o código novo por cima (o `.env`, o banco e os backups ficam), instala as dependências, `migrate`, `createcachetable`, `collectstatic`, recarrega o site (pela API do PythonAnywhere, com o token que o console já traz; sem ele, tocando o arquivo WSGI) e confere se `/saude/` responde **com a versão nova**. Se o site continuar na versão antiga, ele recarrega mais uma vez; se nem assim, para e pede para clicar em **Reload** na aba Web (em 07/12/2026 o toque no WSGI não recarregou e o site ficou numa versão antiga sem ninguém perceber). Se algo der errado, ele mostra como voltar ao estado anterior. Para ver os passos sem mudar nada, acrescente `--simular`; pelo GitHub, use `--git vX.Y.Z` no lugar do `.zip`.

### Atualizar à mão (se o script não puder ser usado)

1. Leve o código novo: pelo GitHub (`git push` no computador da escola e `git pull` no Bash do PythonAnywhere) ou por um novo `.zip`. Com `.zip`, descompacte **por cima** da pasta (`unzip -o`): o `.env` e o `db.sqlite3` não estão no pacote e continuam lá.
2. No Bash:

```bash
cd ~/agendamentos && workon agendamentos
```

```bash
pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput
```

3. Clique em **Reload** na aba Web. As mudanças de cada versão estão no `CHANGELOG.md`.

### Atualizar da 0.10 (ou anterior) para a 0.20 ou mais nova

Esta atualização tem **23 migrações**, e quatro delas mexem nos dados. Siga na ordem e não pule o backup.

| Migração | O que faz |
|---|---|
| 0014 | Confirmação de e-mail no cadastro; excluir uma conta não apaga mais as reservas dela |
| 0015 | Turma e segmento viram cadastros: cada reserva passa a apontar para uma turma (converte as reservas existentes) |
| 0016 | Cadastra a lista oficial de turmas (10 a 303, INTEGRAL, OUTROS, INFANTIL, SINTESE) e desativa as antigas |
| 0017 | Nomes em português nos cadastros e nas permissões |
| 0018 | Tabela de dias sem aula (feriados e recessos) |
| 0019 | Ano letivo nas turmas e cor de cada segmento |
| 0020 | Tabela da tela Configurações |
| 0021 | Histórico de alterações das reservas |
| 0022 | Liga/desliga da página de horários sem login |
| 0023 | Liga/desliga do turno da noite |
| 0024 | Bloqueio de um ambiente só (manutenção), lembrete na véspera e "Avise-me se liberar" |
| 0025 | Preferências de e-mail e calendário por assinatura em Meu perfil |
| 0026 | Número da reserva em cada linha do histórico (preenche as linhas que já existem) |
| 0027 | Usei / Não usei, lista de espera com horário guardado e equipamentos com unidades (a regra "uma reserva por horário" passa a valer por vaga; nos ambientes comuns nada muda) |
| 0028 | Confirmação de uso ao entrar e prazo da lista de espera em Configurações → Regras |
| 0029 | Troca de horário entre professores e lista de computadores para ligar antes da aula |
| 0030 | Segmentos ligados a cada conta (a reserva mostra só as turmas deles) |
| 0031 | Troca o vínculo por segmento pelo vínculo por turma (converte o que já existir) |
| 0032 | Retira a troca de horário entre professores (apaga a tabela de pedidos) |
| 0033 | Nome por extenso do segmento (Ensino Fundamental 1...) para os relatórios |
| 0034 | Retira os equipamentos com unidades. Para (sem apagar nada) se houver horário com mais de uma reserva |
| 0035 | Cria a tabela do registro de segurança |
| 0036 | Opções "Resumo da semana" e "Enviar o backup por e-mail" em Configurações |
| 0037 | Observação da reserva (só acrescenta uma coluna, vazia nas reservas que já existem) |
| 0043 | Lista de equipamentos dos chamados (só as opções do campo; nenhum dado muda) |
| 0044 | Segmento da sala de aula (campo novo, vazio nas salas que já existem) |
| 0045 | Pedido de reserva (campo "aguardando aprovação", desligado nas reservas que já existem) e **retira a lista de espera**: apaga as tabelas dos avisos "Avise-me" e dos horários guardados para a fila, e o prazo da lista de espera em Configurações. O backup antes da atualização guarda esses dados |
| 0046 | Só o texto de ajuda de dois campos de Configurações ("administrador" virou "Tecnologia Educacional"); não mexe nos dados |
| 0047 | Tipo de incidente do chamado (Usuário, Técnico, Manutenção): campo novo, vazio nos chamados que já existem |
| 0048 | "O que aconteceu" do chamado passa a ser opcional; não mexe nos dados |
| 0049 | Tira "Ligar os computadores" (a lista de computadores de cada ambiente e as duas opções em Configurações) e os domínios aceitos no cadastro. O backup antes da atualização guarda esses dados |

**1. Backup do banco** (no Bash do PythonAnywhere):

```bash
cd ~/agendamentos && workon agendamentos && python -c "import sqlite3; o=sqlite3.connect('db.sqlite3'); d=sqlite3.connect('backup-antes-2.20.sqlite3'); o.backup(d); d.close(); o.close()" && ls -lh backup-antes-2.20.sqlite3
```

O arquivo `backup-antes-2.20.sqlite3` precisa aparecer na listagem, com tamanho maior que zero.

**2. Código novo.** Na aba **Files**, envie `agendamentos-v0.89.21-alfa.zip` para a pasta `publicar`. Depois, no Bash:

```bash
cd ~ && unzip -o -q publicar/agendamentos-v0.89.21-alfa.zip
```

O `-o` sobrescreve os arquivos do sistema; o `.env` e o `db.sqlite3` não estão no pacote e continuam como estão.

**3. Dependências, migrações e arquivos estáticos:**

```bash
cd ~/agendamentos && workon agendamentos && pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput
```

No fim do `migrate` devem aparecer as linhas `Applying agendamentos.0014...` até `0037... OK`, sem erro.

**4. Conferir antes de abrir para todos:**

```bash
python manage.py check --deploy && python manage.py shell -c "from agendamentos.models import Turma, Agendamento; print(Turma.objects.filter(ativo=True).count(), 'turmas ativas;', Agendamento.objects.count(), 'reservas')"
```

Devem aparecer **56 turmas ativas** e o mesmo número de reservas que havia antes.

**5.** Clique em **Reload** na aba Web e entre como administrador. Todos vão precisar entrar de novo, porque a sessão agora termina ao fechar o navegador.

**6. Depois de publicar**, no menu do usuário:
- **Configurações → Regras**: confira a antecedência, os dias da semana sem aula, o ambiente padrão, o turno da noite e o lembrete na véspera. O que for salvo ali vale no lugar do `.env`.
- **Configurações → Dias sem aula**: marque os feriados e recessos do ano.
- **Turmas e segmentos**: confira a lista; ajuste nomes e cores se quiser.
- Crie a **tarefa diária** (backup e lembretes; veja "Tarefa diária" abaixo) e acrescente `SITE_URL`, `ADMINS` e `BACKUP_PASTA` ao `.env`.

**Se algo der errado**, volte ao estado anterior: copie o backup por cima do banco, descompacte o `.zip` da versão antiga e clique em **Reload**.

```bash
cd ~/agendamentos && cp backup-antes-2.20.sqlite3 db.sqlite3 && cd ~ && unzip -o -q publicar/PACOTE-ANTERIOR.zip
```

(Troque `PACOTE-ANTERIOR.zip` pelo nome do pacote que estava publicado antes, por exemplo `agendamentos-v0.89.21-alfa.zip`.)

### Tarefa de hora em hora: chamados atrasados

Na aba **Tasks**, crie uma tarefa **Hourly** com:

```bash
cd ~/agendamentos && ~/.virtualenvs/agendamentos/bin/python manage.py verificar_chamados
```

Ela manda um e-mail para a equipe de Tecnologia Educacional (e o push, se ligado) quando um chamado passa do prazo, uma vez por prazo. Com alguém da equipe com o sistema aberto, a verificação também roda a cada 2 minutos, sem esperar a hora.

### Notificação push dos chamados (opcional)

Para o aviso de chamado novo e de atraso chegar no celular ou no computador **mesmo com o sistema fechado**:

1. No console Bash: `python manage.py gerar_chaves_push`.
2. Cole as duas linhas no `.env` (`WEBPUSH_CHAVE_PUBLICA` e `WEBPUSH_CHAVE_PRIVADA`; a privada é segredo) e clique em **Reload**.
3. Cada pessoa da equipe abre o **Painel de controle** no aparelho dela e clica em **Ativar som e notificação** (o navegador pede licença uma vez). O botão passa a dizer "Ligados, também com o sistema fechado".

Sem as chaves, continua funcionando como antes: som e notificação com uma página do sistema aberta. Trocar as chaves depois faz todos precisarem ativar de novo.

### Cópia de teste (homologação)

Para testar uma versão antes de publicar, monte um segundo site (outra aplicação web no PythonAnywhere, se o plano permitir, ou outro computador) com uma **cópia do banco** e, no `.env` dele, `AMBIENTE_AVISO=HOMOLOGAÇÃO`: todas as páginas ganham uma faixa listrada no topo e o título da aba começa com [HOMOLOGAÇÃO]. Não ligue as tarefas agendadas nem o e-mail de verdade na cópia (use `EMAIL_PROVEDOR` vazio), para os professores não receberem avisos dela.

### Tarefa diária: backup, lembretes e limpeza

> **Atenção (novembro de 2026):** a aba **Tasks** agora diz que as tarefas agendadas são só para contas pagas. Na conta gratuita, a tarefa diária não roda sozinha: use um computador da escola para chamar a tarefa uma vez por dia (passo a passo em `docs/TAREFA_DIARIA_REMOTA.md`), rode o comando abaixo no Bash quando quiser ou assine um plano pago.

A tarefa diária faz estas coisas:
1. **backup do banco**, guardando as últimas 7 cópias em `BACKUP_PASTA`, e uma **cópia compactada por e-mail** para cada administrador (pode ser desligada em **Configurações**);
2. **lembrete por e-mail** a cada professor com as reservas do próximo dia de aula, com o convite para o calendário (pode ser desligado em **Configurações**);
3. no **domingo**, o **resumo da semana** de cada professor (pode ser desligado em **Configurações**);
4. limpeza dos pedidos de "Avise-me se liberar" de dias que já passaram e do registro de segurança com mais de 180 dias.

Na aba **Tasks**, em "Scheduled tasks", crie uma tarefa diária, de preferência no fim da tarde (o horário da tela é UTC: 21:00 UTC = 18:00 em Brasília), com o comando:

```bash
cd /home/SEUUSUARIO/agendamentos && /home/SEUUSUARIO/.virtualenvs/agendamentos/bin/python manage.py tarefas_diarias
```

O resultado de cada execução aparece no log da tarefa. Para testar na hora, rode o mesmo comando no Bash.

### Backup do banco

A tarefa diária já guarda as últimas 7 cópias. Para fazer uma cópia na hora, mesmo com o site no ar:

```bash
cd ~/agendamentos && workon agendamentos && python manage.py backup_banco
```

As cópias ficam no PythonAnywhere. Com **Enviar o backup por e-mail** ligado em Configurações, cada administrador recebe todo dia uma cópia compactada (`.zip`), guardada fora do servidor. Sem isso, de vez em quando baixe uma cópia pela aba **Files**.

### Restaurar um backup

Use quando o banco estragar ou for preciso voltar a um dia anterior.

1. Descompacte o `.zip` do e-mail (ou baixe a cópia da pasta `BACKUP_PASTA`). Dentro há um arquivo `agendamentos-AAAAMMDD-HHMMSS.sqlite3`.
2. Na aba **Files**, envie esse arquivo para `/home/SEUUSUARIO/agendamentos/`.
3. No **Bash**, guarde o banco atual e coloque a cópia no lugar (troque o nome do arquivo):

```bash
cd ~/agendamentos && cp db.sqlite3 db-antes-de-restaurar.sqlite3 && cp agendamentos-AAAAMMDD-HHMMSS.sqlite3 db.sqlite3 && workon agendamentos && python manage.py migrate
```

4. Na aba **Web**, clique em **Reload**. As reservas feitas depois do horário do backup se perdem.

### Mais segurança (recomendado)

- **Force HTTPS:** na aba **Web**, em "Security", ligue **Force HTTPS**. Assim quem digitar `http://` vai sempre para `https://`.
- **Endereço do admin:** acrescente ao `.env` uma linha como `ADMIN_URL=painel-interno` (escolha o seu nome) e clique em **Reload**. As telas internas passam para `https://SEUUSUARIO.pythonanywhere.com/painel-interno/`; o botão "Abrir administração" em Configurações já leva para o endereço novo.

### Aviso de erro por e-mail

Quando o site dá erro, chega um e-mail com o que aconteceu (sem senhas nem dados da sessão): para os endereços de `ADMINS` no `.env` ou, sem ele, para os administradores do sistema. O mesmo erro é avisado no máximo a cada 30 minutos. Também chegam as falhas fora das páginas (envio de avisos, tarefa diária).

### Teste do backup

`python manage.py testar_backup` confere se o backup mais recente abre, está íntegro e tem as tabelas e os registros do banco em uso. A tarefa diária roda o teste aos domingos e avisa os administradores por e-mail se algo estiver errado.

### Saber se o site caiu

O endereço `https://SEUUSUARIO.pythonanywhere.com/saude/` responde sem login: `"situacao": "ok"` quando o site e o banco estão no ar, há quantas horas foi o último backup e a versão que está rodando (`"versao"`). Para receber um aviso quando o site cair, cadastre esse endereço num monitor gratuito, por exemplo o **UptimeRobot** (monitor do tipo HTTP(s), a cada 5 minutos, aviso por e-mail). A página não mostra nenhum dado de reserva nem de conta.

### Se o e-mail parar de funcionar

Ninguém consegue entrar enquanto o e-mail estiver fora. Para liberar o acesso temporariamente só com senha, acrescente `MFA_ATIVO=false` ao `.env` e clique em **Reload**. Volte para `true` assim que o envio voltar.

### Avisos do `check --deploy`

`python manage.py check --deploy` mostra três avisos que são esperados neste ambiente:

- **W005 (HSTS em subdomínios):** o domínio `pythonanywhere.com` não é da escola.
- **W008 (redirecionamento HTTPS):** quem força o HTTPS é a opção "Force HTTPS" da aba Web.
- **W021 (HSTS preload):** opcional.

### Endereço próprio (agendamentos.fsfx.com.br)

Com um plano pago, o sistema pode usar um endereço do domínio da escola em vez de `SEUUSUARIO.pythonanywhere.com`. O passo a passo, com imagens e o pedido pronto para a TI da FSFX, está em [`DOMINIO_FSFX.md`](DOMINIO_FSFX.md). Depois da troca, use o endereço novo também no monitor de `/saude/`.

### Se o sistema crescer

Se um dia o SQLite ficar lento (muitas pessoas gravando ao mesmo tempo), um plano pago do PythonAnywhere libera o MySQL. O sistema já funciona com MySQL: basta trocar as variáveis `DB_*` do `.env`, rodar `migrate` e copiar os dados (`dumpdata`/`loaddata`).
