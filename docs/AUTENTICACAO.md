# Acesso e permissões

## Quem pode fazer o quê

| Perfil | Como obter | Pode |
|---|---|---|
| **Aguardando liberação** | Cria a conta em `/registrar/` com nome, e-mail e senha e confirma o e-mail com o código recebido | Entrar, ver a disponibilidade dos ambientes, editar o próprio perfil |
| **Professor** | Administrador escolhe o papel **Professor** em **Usuários e grupos** (é o grupo **Professores**) | Tudo acima + criar, editar e excluir as próprias reservas futuras, até 60 dias à frente (`RESERVA_MAX_DIAS`); as que já aconteceram ficam no histórico. Vê **só as próprias** reservas; na Agenda (grade do dia), as de outras pessoas aparecem apenas como "Reservado" |
| **Coordenação** (`is_staff`) | Papel **Coordenação** em **Usuários e grupos** | Criar reservas em nome próprio (mesmo sem estar em Professores); ver sempre as reservas de todos (o seletor "Meus \| Todos" saiu em 11/12/2026), editar/excluir qualquer reserva (inclusive passadas; o dono recebe um e-mail avisando), ver **Alterações de reservas** e o **Painel de controle** dos chamados das salas, só para acompanhar (não assume nem resolve: isso é da Tecnologia Educacional e do administrador). **Não** entra no painel de administração (`/admin/`): ele é só do administrador |
| **Tecnologia Educacional** | Administrador marca o grupo **Tecnologia Educacional** em **Usuários e grupos** (pode ser junto com outro papel) | Ver e atender todos os **chamados das salas de aula** (assumir, resolver, fechar, reabrir). Sozinho, o grupo não reserva nem vê as reservas dos outros |
| **Administrador** (`is_superuser`) | `python manage.py createsuperuser` | Tudo + as telas **Usuários e grupos**, **Turmas e segmentos**, **Dias sem aula** e **Configurações**, o botão **Baixar backup** (em Configurações), reservar sem limite de antecedência, trocar o professor de uma reserva, abrir as telas já em "Todos", criar reservas recorrentes (diárias ou semanais), reservar em nome de um professor e alterar uma reserva clicando nela na grade da Agenda |

Uma conta nova **não agenda** até ser liberada. A tela inicial explica isso para o usuário.

### Tela "Usuários e grupos" (administrador)

No menu do usuário (canto superior direito), **Usuários e grupos** abre `/usuarios/`:

- **Liberar um professor**: filtre por "Aguardando liberação" e clique em **Liberar**. Ou abra a pessoa, escolha o papel e salve.
- **Criar conta**: **+ Novo usuário**, com nome, e-mail e papel. A pessoa recebe por e-mail um link para definir a própria senha (o link pode ser reenviado na tela da pessoa).
- **Desativar** em vez de excluir: a pessoa não entra mais, o histórico fica, e dá para liberar as reservas futuras dela na mesma hora. **Reativar** desfaz.
- **Grupos**: criar, renomear, escolher membros e permissões. O grupo **Professores** é o que dá o direito de agendar e não pode ser excluído nem renomeado.
- O sistema não deixa o administrador tirar o próprio acesso nem rebaixar ou desativar o último administrador.
- **Baixar backup** (Configurações → Backup e administração) gera um JSON com usuários, grupos, ambientes, horários, turmas, segmentos e reservas, que pode ser restaurado com `python manage.py loaddata`. O administrador confirma a própria senha antes de baixar, e cada download fica no registro de segurança.
- **Backup por e-mail** (Configurações → Regras, ligado de fábrica): a tarefa diária manda a cópia compactada do banco só para os **administradores** ativos. O arquivo traz todas as contas.
- **Senhas** guardadas com **Argon2** (`PASSWORD_HASHERS`); as antigas, em PBKDF2, são convertidas no próximo login.
- **Telas internas do Django** em `/admin/`, ou no endereço de `ADMIN_URL` no `.env` (ex.: `ADMIN_URL=painel-interno`). O login delas é o do sistema, com o código por e-mail.
- **/saude/** responde sem login se o site e o banco estão no ar, sem nenhum dado de conta ou reserva.
- **Registro de segurança** (Configurações → Segurança): entradas, senhas e códigos errados, bloqueios, pedidos de nova senha, "Ver como", backups e mudanças de conta, por 180 dias.

O painel avançado do Django (`/admin/`) continua disponível em **Administração (avançado)**.

Na migração para a versão 0.0.2-alfa, quem já era professor pela regra antiga (`is_staff`) foi colocado no grupo automaticamente.

## Ações em lote

Na página Reservas, o administrador marca várias reservas (numa série agrupada, a série inteira) e escolhe **Excluir** ou **Passar** para outro professor. Tudo fica no histórico de alterações, os professores recebem um e-mail com a lista, e a exclusão pode ser desfeita por alguns minutos.

## Ver como outra pessoa

O administrador confere o que cada papel enxerga pelo botão **Ver como**, na lista de usuários ou na tela de edição de um usuário:

- o sistema passa a se comportar como aquela pessoa (menus, permissões, "Minhas reservas", páginas fechadas);
- é **só visualização**: qualquer envio (reservar, editar, excluir, salvar) é recusado com um aviso, para nada ser feito em nome de outra pessoa;
- não vale para outras contas de administrador nem para contas desativadas;
- uma faixa no topo mostra o modo, com **Voltar a ser administrador**; "Sair" também encerra.

## Identificação e login

- Usuários comuns (professores, coordenação, contas aguardando liberação) **não têm nome de usuário**: são identificados pelo **e-mail**. O cadastro pede só nome, e-mail e senha.
- **O cadastro confirma o e-mail**: a conta só passa a valer depois do código de 6 dígitos enviado para o endereço informado (prazo de 1 hora). Quem fechou a página pode entrar com o e-mail e a senha para receber um código novo.
- O cadastro **não revela** se um e-mail já tem conta: nesse caso, o dono do e-mail recebe um aviso e a tela é a mesma.
- O cadastro aceita qualquer e-mail: a conta nova fica "Aguardando liberação" até o administrador liberar (a restrição por domínio, `CADASTRO_DOMINIOS`, saiu em 04/12/2026).
- `/login/` com **e-mail e senha** (sem diferenciar maiúsculas).
- Só o **administrador** (superusuário) tem nome de usuário: pode entrar com ele ou com o e-mail. Um nome de usuário digitado por quem não é administrador é recusado.
- Internamente o Django exige um nome de usuário único; para usuários comuns ele é preenchido automaticamente com o e-mail e acompanha o e-mail quando ele muda no perfil. A migração 0012 converteu as contas que já existiam.
- Senhas erradas bloqueiam o login por **15 minutos** (`LOGIN_BLOQUEIO_MINUTOS`) em três casos:
  - **5** na mesma conta, da mesma rede (`LOGIN_MAX_TENTATIVAS`): bloqueia só essa conta nessa rede;
  - **15** na mesma conta, de qualquer rede (`LOGIN_MAX_POR_CONTA`);
  - **100** de uma mesma rede, em qualquer conta (`LOGIN_MAX_POR_REDE`).
  A escola toda sai para a internet pelo mesmo endereço: assim, os erros de uma pessoa não travam as outras. Entrar com a senha certa zera a contagem daquela conta.
- O bloqueio fica no cache em memória do processo. Com vários processos em produção, troque `CACHES` por um cache compartilhado (Redis ou banco).

## Verificação em duas etapas (código por e-mail)

Vale para **todos os usuários**, inclusive o administrador e o login do `/admin/`.

1. A pessoa entra com e-mail e senha.
2. Com a senha certa, o sistema envia um **código de 6 dígitos** para o e-mail da conta e abre a tela "Confirme que é você". Até digitar o código, ela **não está logada**.
3. Com o código certo, o acesso é liberado.

| Regra | Padrão | Variável no `.env` |
|---|---|---|
| Validade do código | 10 minutos | `MFA_CODIGO_MINUTOS` |
| Tentativas por código | 5 | `MFA_MAX_TENTATIVAS` |
| Espera para reenviar | 60 segundos | `MFA_REENVIO_SEGUNDOS` |
| Códigos por hora, por conta | 6 | `MFA_MAX_CODIGOS_POR_HORA` |
| "Confiar neste navegador" | 30 dias | `MFA_CONFIAR_DIAS` |
| Liga/desliga a verificação | ligada | `MFA_ATIVO` |

- O código é de uso único, e pedir um novo invalida o anterior. O banco guarda só o hash do código.
- **Navegador confiável:** marcando a opção na tela do código, aquele navegador não pede código para aquela conta pelo período configurado. Trocar a senha cancela a confiança em todos os navegadores.
- **Desenvolvimento:** o e-mail com o código aparece no terminal do `runserver`.
- **Produção:** configure o SMTP no `.env` antes de publicar. Sem envio de e-mail, ninguém entra.
- **Emergência:** se o envio de e-mail parar, `MFA_ATIVO=false` no `.env` (e reiniciar o servidor) volta ao login só com senha. Ligue de novo assim que o e-mail voltar.
- Contas sem e-mail não conseguem entrar. A coordenação precisa cadastrar o e-mail no admin.

## Recuperação de senha

`/senha/recuperar/` envia um link por e-mail para criar uma nova senha.

- Em desenvolvimento, o e-mail aparece no **terminal** do `runserver` (backend de console).
- Em produção, configure o SMTP no `.env` (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`).

## Perfil

Em `/perfil/` o usuário altera o **nome** e o **e-mail** (validado e único; é o que ele usa para entrar) e a própria senha.

Trocar o e-mail pede o código enviado para o **endereço novo**; enquanto não for confirmado, o login continua sendo o e-mail antigo, que recebe um aviso da troca.

## Segurança

- Senhas com hash PBKDF2 (padrão do Django) e validadores de força.
- Token CSRF em todos os formulários; logout só por POST.
- O redirecionamento `?next=` após o login só aceita endereços do próprio site.
- Textos digitados pelos usuários são escapados nas páginas, no calendário e no PDF.
- Em produção (`core.settings.prod`): HTTPS obrigatório, cookies seguros, HSTS e `X-Frame-Options: DENY`.
- **Sessão curta**: termina ao fechar o navegador e depois de 8 horas sem uso (`SESSAO_HORAS`, `SESSAO_FECHA_COM_NAVEGADOR`). Os computadores da escola são compartilhados.
- **Política de segurança de conteúdo (CSP)** em todas as páginas: só rodam scripts do próprio sistema (o do tema leva um nonce) e o Chart.js do cdnjs, conferido por hash (SRI). Nenhuma página usa `onclick=` ou `style=` no HTML. Se um texto malicioso escapasse para a página, o navegador não o executaria.
