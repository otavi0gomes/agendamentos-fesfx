# Endereço próprio: agendamentos.fsfx.com.br

Passo a passo para o sistema deixar de usar `SEUUSUARIO.pythonanywhere.com` e passar a responder em **`https://agendamentos.fsfx.com.br`**, usando o domínio da FSFX registrado no Registro.br.

> **Atalho:** o assistente `python3 ~/agendamentos/scripts/instalar_pythonanywhere.py` faz os passos 1, 3 e 4 sozinho: na pergunta "Endereço", responda `agendamentos.fsfx.com.br`. Depois que a TI criar o CNAME (passo 2), rode `python3 ~/agendamentos/scripts/instalar_pythonanywhere.py --so-https` para ativar o HTTPS. O passo a passo abaixo é o caminho manual.

> As imagens são **ilustrações** das telas, com os pontos importantes numerados. Os nomes dos botões podem mudar um pouco nos sites do PythonAnywhere e do Registro.br.

![Como o endereço chega ao sistema](img/dominio/1-visao-geral.svg)

## Antes de começar

| O que | Por quê |
|---|---|
| **Plano pago no PythonAnywhere** (Developer ou superior) | O plano gratuito não aceita domínio próprio. |
| **Contato com a TI da FSFX** (ou quem tem acesso ao Registro.br do CNPJ) | Só quem administra o domínio pode criar o registro no DNS. |
| **Backup do banco** | `python manage.py backup_banco` no console Bash do PythonAnywhere. |
| **Horário sem aula** | O sistema fica fora do ar por alguns minutos no passo 1. |

**Quem faz o quê:**

| Etapa | Quem | Onde |
|---|---|---|
| 1. Criar o app com o domínio novo | Administrador do sistema | PythonAnywhere |
| 2. Criar o registro CNAME | TI da FSFX | Registro.br |
| 3. Ajustar o `.env` | Administrador do sistema | PythonAnywhere |
| 4. Ativar o HTTPS | Administrador do sistema | PythonAnywhere |
| 5. Conferir e avisar os professores | Administrador do sistema | Navegador |

---

## 1. PythonAnywhere: criar o app com o domínio novo

O plano Developer permite **uma** aplicação web, e o PythonAnywhere não troca o endereço de um app que já existe. Por isso apagamos a configuração antiga e criamos outra.

> **Apagar o app não apaga o código, o banco, o `.env` nem os backups.** Só a configuração da aba Web sai. Mesmo assim, faça o backup antes.

1. Na aba **Web**, **anote** (ou tire um print) destes itens do app atual:
   - **Source code** e **Virtualenv**
   - **Static files**: URL `/static/` → `/home/SEUUSUARIO/agendamentos/staticfiles`
   - O conteúdo do **WSGI configuration file**: abra o link e copie tudo para um bloco de notas.
2. Role até o fim da página e clique em **Delete** (apaga só a configuração do app). A partir daqui, o endereço `pythonanywhere.com` para de funcionar.
3. Clique em **Add a new web app** ①, escolha usar um domínio próprio e digite `agendamentos.fsfx.com.br` ②.
4. Escolha **Manual configuration** e a **mesma versão do Python** do virtualenv ③ (não use a opção "Django" automática).

![Criar o app com o domínio da FSFX](img/dominio/2-pa-novo-app.svg)

5. Na página do app novo, preencha de novo o que anotou:
   - **Source code**: `/home/SEUUSUARIO/agendamentos`
   - **Virtualenv**: `/home/SEUUSUARIO/.virtualenvs/agendamentos`
   - **Static files**: URL `/static/` → `/home/SEUUSUARIO/agendamentos/staticfiles`
   - **WSGI configuration file**: o nome do arquivo agora é outro (`/var/www/agendamentos_fsfx_com_br_wsgi.py`). Abra, apague tudo e cole o conteúdo que copiou.
6. No topo da página aparece o quadro **DNS setup** com o valor do CNAME, algo como `webapp-1234567.pythonanywhere.com` ④. **Copie esse valor**: ele vai no pedido para a TI.

![Valor do CNAME na aba Web](img/dominio/3-pa-cname.svg)

---

## 2. Registro.br: criar o registro CNAME (TI da FSFX)

Mande para a TI da FSFX um pedido como este:

> Preciso de um subdomínio no DNS de **fsfx.com.br** para o sistema de agendamentos da escola:
>
> - **Tipo:** CNAME
> - **Nome:** `agendamentos`
> - **Valor:** `webapp-1234567.pythonanywhere.com` *(o valor copiado no passo 1)*
>
> Não altera o site nem os e-mails da FSFX: só cria o endereço `agendamentos.fsfx.com.br`.
> Se a zona tiver registros CAA, por favor liberem também `letsencrypt.org` (para o certificado HTTPS).

**Onde a TI faz isso** depende de onde fica o DNS do domínio. O Registro.br mostra isso na página do domínio:

- **DNS do próprio Registro.br** Ⓐ: em **Configurar zona DNS** Ⓑ, adicionar uma **Nova entrada** Ⓒ do tipo CNAME e **Salvar** Ⓓ. Se o domínio usar o modo básico, é preciso passar para o **modo avançado**, que permite CNAME. A mudança pode levar algumas horas para valer.
- **DNS em outro lugar** (Cloudflare, empresa que mantém o site, provedor): o registro é criado **nesse outro lugar**, com os mesmos dados. Na Cloudflare, deixe o registro como **"DNS only"** (nuvem cinza); com o proxy ligado, o certificado do PythonAnywhere não é emitido.

![Novo registro CNAME na zona do Registro.br](img/dominio/4-registrobr-cname.svg)

**Os registros existentes não mudam.** O site da FSFX (registro A), os e-mails (MX) e o `www` continuam como estão.

---

## 3. PythonAnywhere: ajustar o `.env`

Num console **Bash** do PythonAnywhere:

```bash
cd ~/agendamentos
nano .env
```

Troque a linha do `ALLOWED_HOSTS` por:

```
ALLOWED_HOSTS=agendamentos.fsfx.com.br
```

Salve (`Ctrl+O`, `Enter`, `Ctrl+X`). O `CSRF_TRUSTED_ORIGINS` não precisa de mudança: `core/settings/prod.py` monta esse valor sozinho a partir do `ALLOWED_HOSTS`.

Se houver no `.env` outros valores com o endereço antigo (por exemplo, um link usado nos e-mails), troque também.

---

## 4. PythonAnywhere: ativar o HTTPS

Espere a TI confirmar que criou o registro e confira se ele já está valendo. No console Bash:

```bash
dig +short agendamentos.fsfx.com.br
```

Tem que aparecer `webapp-1234567.pythonanywhere.com.` (e um número de IP). Se não aparecer nada, espere mais um pouco: costuma levar de minutos a algumas horas.

Depois, na aba **Web**, seção **Security**:

1. Em **HTTPS certificate**, clique no lápis ⑤, escolha **Auto-renewed Let's Encrypt certificate** e **Save**. O certificado é gratuito e renovado sozinho.
2. Ligue o **Force HTTPS** ⑥.
3. Clique em **Reload** ⑦ no topo da página.

![Certificado HTTPS e Force HTTPS](img/dominio/5-pa-https.svg)

---

## 5. Conferir e avisar

- [ ] `https://agendamentos.fsfx.com.br` abre com o cadeado e mostra a tela de entrada.
- [ ] `http://agendamentos.fsfx.com.br` (sem o "s") leva para o endereço com `https`.
- [ ] O login funciona e o **código de acesso chega por e-mail**.
- [ ] O CSS e o JavaScript carregam (a tela não aparece "sem formatação").
- [ ] A **tarefa agendada** da aba Tasks continua igual. Ela roda no servidor e não depende do endereço.
- [ ] Se a tarefa diária for chamada de fora (`docs/TAREFA_DIARIA_REMOTA.md`), troque o endereço nela.
- [ ] Avise os professores do endereço novo. Favoritos e links em e-mails antigos com `pythonanywhere.com` param de funcionar.

## Se algo der errado

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| "Bad Request (400)" | `ALLOWED_HOSTS` errado | Confira o `.env` (passo 3) e clique em **Reload**. |
| "Coming Soon" ou página do PythonAnywhere | Configuração do app incompleta | Confira Source code, Virtualenv e o WSGI (passo 1.5) e clique em **Reload**. |
| O endereço não abre (site não encontrado) | O CNAME ainda não propagou ou está errado | Rode o `dig` do passo 4. Se não aparecer o `webapp-...`, peça para a TI conferir o registro. |
| O certificado HTTPS não é emitido | O DNS ainda não propagou, um registro CAA bloqueia o Let's Encrypt, ou o proxy da Cloudflare está ligado | Espere e tente de novo. Se continuar, peça para a TI conferir CAA e proxy (passo 2). |
| A tela aparece sem formatação | Falta o mapeamento de arquivos estáticos | Refaça o **Static files** (passo 1.5) e clique em **Reload**. |
| Erro "CSRF verification failed" ao entrar | O endereço no `.env` não bate com o que está no navegador | Confira o `ALLOWED_HOSTS` e clique em **Reload**. |

Para voltar ao endereço antigo, repita o passo 1 escolhendo `SEUUSUARIO.pythonanywhere.com` e ponha esse endereço de volta no `ALLOWED_HOSTS`.
