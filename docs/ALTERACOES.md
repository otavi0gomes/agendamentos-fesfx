# Alterações em relação ao projeto original

Comparação entre o projeto como foi recebido (antes de qualquer alteração, em 19/10/2026) e a versão atual (**0.9.1-alfa**).

O projeto original não estava sob controle de versão. A tag `v0.0.1-alfa` já inclui as primeiras correções (seção 1). Por isso, o `git diff v0.0.1-alfa v0.9.1-alfa` mostra tudo, **exceto** essas correções.

## Resumo

| | Original | Atual |
|---|---|---|
| Versionamento | nenhum | git, com tags `v0.0.1-alfa`, `v0.0.2-alfa`, `v0.0.3-alfa`, `v0.1.0-alfa`, `v0.1.1-alfa`, `v0.2.0-alfa`, `v0.3.0-alfa`, `v0.4.0-alfa`, `v0.5.0-alfa`, `v0.6.0-alfa`, `v0.7.0-alfa`, `v0.8.0-alfa`, `v0.9.0-alfa` e `v0.9.1-alfa` |
| Testes automatizados | 20 | 135 |
| Python (`.py`) | ~1.550 linhas | ~2.130 linhas |
| Templates (`.html`) | ~2.800 linhas, 9 páginas independentes | ~780 linhas: 3 layouts base, 14 páginas e 7 partes reaproveitadas |
| CSS | ~2.180 linhas (`style.css`, 54 KB) + CSS dentro de 6 templates + Bootstrap na página inicial | ~380 linhas (`app.css`) |
| JavaScript | ~100 linhas em arquivos + scripts dentro de cada template | ~350 linhas em 5 arquivos, nenhum script nos templates |
| Configuração | um `settings.py` | `core/settings/` com `dev`, `prod` e `test` |
| Ambientes e horários | fixos no código | cadastrados no banco, editáveis pelo admin |

## Ação necessária para quem já usa o sistema

1. **Rodar `python manage.py migrate`.** As migrações convertem os agendamentos existentes. No banco local isso já foi feito, depois de um backup em `backups/`.
2. **Revisar quem é "Membro da equipe" (`is_staff`).** Antes, `is_staff` só significava "pode agendar". Agora significa **coordenação**: vê e altera as reservas de todos e acessa o admin. A migração colocou os 2 professores que eram `is_staff` no grupo **Professores**. Se eles não forem da coordenação, desmarque `is_staff` no admin.
3. **Liberar novas contas** adicionando-as ao grupo **Professores**. Quem se registra não agenda até ser liberado.
4. **Trocar a `DJANGO_SECRET_KEY`** do `.env` por uma chave longa e aleatória. A atual é fraca.
5. **Rodar os testes** com `--settings=core.settings.test` (o antigo `core.test_settings` deixou de existir).

---

## 1. Bugs do projeto original corrigidos

| Problema no original | Como ficou |
|---|---|
| Relatórios, Calendário e Exportar PDF davam **404** para quem não estava logado: mandavam para `/accounts/login/`, que não existe | `LOGIN_URL = 'login'`; todas as páginas protegidas levam ao login do sistema |
| **Recorrência diária criava só 1 dia**: o campo `quantidade_dias` não estava no formulário | Quantidade de repetições no formulário (1 a 365), recorrência diária e semanal |
| A mensagem "X agendamentos criados" aparecia mesmo com **0** criados, e o e-mail era enviado assim mesmo | Mensagem e e-mail só quando algo é criado; conflitos são informados |
| Data vazia ou inválida no formulário causava **erro 500** (`None < date`) | Validação trata data ausente e mostra o erro no campo |
| Histórico, PDF e Relatórios usavam a **hora em UTC** (3h de diferença): à noite, reservas iam para o lado errado entre "passado" e "futuro" | Hora local de São Paulo em todo o sistema |
| Comparava o horário como **texto** (`'07:00-07:50' < '10:30:00'`) para decidir o que já passou | Horários com início e fim do tipo hora; "passado" é quando a aula **terminou** |
| A mesma reserva podia aparecer ao mesmo tempo na página inicial (critério só pela data) e no histórico (critério por data e hora) | Um único critério para futuros e passados |
| O histórico mostrava "Nenhum agendamento passado encontrado" **mesmo havendo agendamentos** (faltava um `{% else %}`) | Mensagem só quando a lista está vazia |
| Os cartões "Agendamentos" e "Próximos" da página inicial mostravam **o mesmo número** | Cartões de hoje, próximos 7 dias, total de futuras e próxima aula |
| A paginação **perdia os filtros** ao trocar de página | Os filtros são mantidos |
| No registro, o erro aparecia como **`password1: Este campo é obrigatório.`**, repetido para cada senha | No topo, uma única mensagem "O campo senha é obrigatório."; junto de cada campo, "Este campo é obrigatório." |
| O e-mail do perfil **aceitava qualquer texto**, inclusive vazio | E-mail validado e único (sem diferenciar maiúsculas) |
| O login **ignorava o `?next=`** e sempre ia para a página inicial | Volta para a página que a pessoa tentou abrir, aceitando só endereços do próprio site |
| A busca sem acento ("informatica") percorria **todos** os agendamentos em Python | A busca roda no banco; só os poucos ambientes e turnos são comparados sem acento |
| A regra de unicidade incluía o turno, permitindo no banco um horário de um turno gravado com outro | Unicidade em data + ambiente + horário; o turno vem do horário |
| O Bootstrap era carregado só na página inicial e conflitava com o CSS próprio | Removido; um único CSS para todas as páginas |
| O Chart.js era carregado **sem versão fixa** | Versão 4.4.1 fixada |

## 2. Segurança

| Original | Atual |
|---|---|
| **XSS**: turma e aula entravam como HTML no calendário e no modal de edição; o calendário usava `{{ ...|safe }}` | Dados via `json_script` e `textContent`; nada digitado vira HTML |
| Nome e e-mail do usuário entravam sem escape no PDF | Escapados |
| A senha real do banco e a SECRET_KEY antiga estavam escritas no `ANALISE_PROJETO.md` | Arquivo removido (a senha estava exposta: convém trocá-la) |
| `criar_usuario_teste.py` com senha fixa `teste123456` | Comando `python manage.py criar_usuario_teste` com senha aleatória; `popular_demo` gera dados fictícios com usuários que não conseguem entrar |
| Login sem limite de tentativas | Bloqueio por 15 minutos após 5 erros (configurável) |
| Login só com senha | Verificação em duas etapas: código de 6 dígitos por e-mail, inclusive no `/admin/`, com opção de confiar no navegador por 30 dias |
| Sem recuperação de senha | Recuperação por e-mail (`/senha/recuperar/`) e troca de senha no perfil |
| Cadastro e login com nome de usuário | Cadastro só com nome e e-mail; login pelo e-mail. Só o administrador tem nome de usuário |
| Qualquer `is_staff` podia agendar; contas novas não tinham caminho claro | Grupo **Professores** controla quem agenda; a tela avisa quem aguarda liberação |
| Com `DEBUG` ausente do `.env`, o HTTPS forçado ligava até no computador local | `dev` sem HTTPS; `prod` com HTTPS, cookies seguros, HSTS, `nosniff` e `X-Frame-Options: DENY`, e exige `DJANGO_SECRET_KEY` |
| Cadastro aceitava qualquer e-mail e dizia quando ele já tinha conta | E-mail confirmado por código; o cadastro não revela contas existentes; domínios podem ser limitados (`CADASTRO_DOMINIOS`) |
| Sessão de 2 semanas | Termina ao fechar o navegador e após 8 horas sem uso |
| Scripts e estilos escritos no HTML, Chart.js sem conferência | Política de segurança de conteúdo (CSP) em todas as páginas; Chart.js conferido por hash (SRI) |
| `.gitignore` só com `.env` | Ignora também ambientes virtuais, cache do Python, logs, backups e banco SQLite |

## 3. Banco de dados

Migrações novas: `0008` a `0015` (a `0012` faz o login interno de cada usuário comum ser o próprio e-mail; a `0013` cria a tabela dos códigos de verificação; a `0014` cria o perfil com a confirmação de e-mail e faz as reservas sobreviverem à exclusão da conta; a `0015` transforma turma e segmento em cadastros). Foram testadas antes numa cópia do banco, inclusive o caminho de volta (rollback).

- **Novos modelos `Ambiente` e `Horario`.** A migração cria os 3 ambientes e os 15 horários que eram fixos no código. Ambientes e horários podem ser desativados sem apagar o histórico.
- **`Agendamento.ambiente` e `Agendamento.horario`** passaram de texto (`'LAB_INFO'`, `'07:00-07:50'`) para referências a esses modelos. Os 4 agendamentos existentes foram convertidos.
- **Removidos** os campos `turno` (vem do horário) e `quantidade_dias` (era só do formulário).
- **Novos campos:** `serie` (liga as reservas criadas juntas), `criado_em` e `atualizado_em`.
- **Recorrência:** além de "Não recorrente" e "Diária", agora há "Semanal".
- **Índices** por usuário + data e por data + ambiente.
- **Grupo Professores** criado com as permissões de agendamento, já com quem era `is_staff`.
- **Novos modelos `Segmento` e `Turma`.** A turma, que era texto livre, e o segmento, que era um código, viram cadastros; cada turma pertence a um segmento e a reserva aponta para a turma.
- **Histórico preservado**: no original, excluir uma conta apagava todas as reservas dela. Agora as reservas ficam (sem dono).

## 4. Funcionalidades novas

- **Disponibilidade**: grade do dia com todos os ambientes × horários, mostrando o que está livre ou ocupado. A coordenação vê a turma e o professor de cada reserva; o professor vê os detalhes só das próprias, e as demais aparecem como "Reservado". Um clique num horário livre abre a reserva já preenchida; para o superusuário, um clique num horário ocupado abre a alteração daquela reserva.
- **Horários ocupados no formulário**: ao escolher data e ambiente, os horários já reservados aparecem como "(reservado)" e ficam desabilitados.
- **Vários horários de uma vez**: o botão "+ Adicionar horário" na nova reserva cria uma reserva para cada horário escolhido no mesmo dia e ambiente.
- **Recorrência semanal** e opção de **pular sábados e domingos** na diária.
- **Conflitos em séries**: em vez de criar parte da série em silêncio, o sistema lista as datas ocupadas e pergunta se deve criar só as livres. A série é gravada de uma vez: ou tudo, ou nada.
- **Excluir a série inteira** a partir de qualquer reserva dela.
- **Coordenação** (`is_staff`): seletor "Meus | Todos" na agenda, histórico, calendário e relatórios (o superusuário já abre em "Todos"); pode editar e excluir qualquer reserva.
- **Relatórios** com nomes legíveis ("Laboratório de Informática" em vez de `LAB_INFO`), gráfico por dia da semana, barras por turma e **filtro de período e ambiente**.
- **PDF** em paisagem, com logo, filtros, total e coluna de professor para a coordenação.
- **Admin**: ambientes e horários editáveis; agendamentos com filtros, busca, navegação por data e **exportação para CSV**.
- **Perfil** com troca de senha e lista dos grupos.
- **Usuários e grupos**: tela do administrador para liberar professores, criar e desativar contas, mudar papéis, gerenciar grupos e baixar backup, sem precisar do painel do Django.
- **Cadastro com confirmação de e-mail** e **troca de e-mail com código**; o dono é avisado quando a coordenação muda ou exclui a reserva dele.
- O ícone da aba (`/favicon.ico`) deixou de dar erro 404 em toda página.

## 5. Telas

- **Um layout para todas as páginas**: menu único com indicação da página atual, mensagens padronizadas, relógio, tema e um **menu do usuário** (nome e papel, Meu perfil, Administração e Sair). No original cada página tinha seu próprio topo, e algumas nem tinham link de volta.
- **Tema escuro** que segue a preferência do sistema e fica salvo. A escolha feita na versão antiga é mantida.
- **Celular**: menu recolhível, cartões em duas colunas, tabelas com rolagem própria, sem rolagem horizontal da página.
- **Edição em página própria**, com o mesmo formulário da criação. O modal de edição antigo montava os campos à mão, separado do formulário real.
- **Exclusão** por modal de confirmação, com página de confirmação para quem estiver sem JavaScript.
- **Erros** junto do campo que precisa ser corrigido, sem repetir a mensagem no topo.
- **Páginas de erro** (403, 404, 500...) com o visual do sistema. **Disponibilidade no celular** com coluna de horário fixa e escolha de um ambiente; **calendário** carregado mês a mês.
- Acessibilidade: rótulos nos botões de ícone, foco visível, `Esc` fecha janelas e o calendário é navegável pelo teclado.

## 6. Estrutura do código

| Original | Atual |
|---|---|
| `core/settings.py` + `core/test_settings.py` | `core/settings/base.py`, `dev.py`, `prod.py`, `test.py` |
| `agendamentos/views.py` com 550 linhas | `agendamentos/views/` dividido em `agenda.py`, `auth.py` e `relatorios.py` |
| Regras de negócio dentro das views | `agendamentos/services/`: `recorrencia.py`, `pdf.py` e `seguranca.py` |
| Verificações de permissão espalhadas | `agendamentos/permissoes.py` |
| Todas as rotas em `core/urls.py` | `agendamentos/urls.py`, incluído em `core/urls.py` |
| `tests.py` único | `agendamentos/tests/` com 7 arquivos por assunto |
| Sem versões de dependência | `requirements.txt` com versões fixas |

## 7. Arquivos removidos

- `temp.html` (página salva com um token CSRF antigo) e `output.log`.
- `ANALISE_PROJETO.md` (desatualizado e com a senha do banco).
- `criar_usuario_teste.py` (senha fixa).
- `style.css`, `tema.js`, `filtro_horarios.js` e os 9 templates antigos, todos substituídos.

## 8. Documentação e versionamento

- `README.md`: instalação, testes, configurações, estrutura e como lançar uma nova versão.
- `docs/PUBLICAR_PYTHONANYWHERE.md`: passo a passo para publicar no PythonAnywhere gratuito (banco SQLite, e-mail pelo Gmail ou Brevo).
- `docs/AUTENTICACAO.md` reescrito: perfis, como liberar um professor, login, recuperação de senha e segurança.
- `CHANGELOG.md` com as versões; este documento compara com o original.
- `.env.example` com todas as variáveis, incluindo e-mail e limites de login.
- Versão em `core/settings/base.py` (`VERSAO`), usada também para o navegador baixar CSS/JS novos a cada versão.

## Como conferir no git

```bash
git log --oneline --decorate
git diff --stat v0.0.1-alfa v0.11.0-alfa
```
