# Regras do Sistema de Agendamentos

**Rascunho para a coordenação revisar.** Este documento descreve, em linguagem da escola, como o sistema funciona hoje (versão 2.22). Toda regra nova deve entrar aqui **antes** de entrar no sistema. As perguntas que ainda precisam de decisão estão no fim, em "Para decidir".

Os números marcados com ⚙ podem ser mudados pelo administrador em **Configurações**, sem mexer no sistema.

---

## 1. Quem é quem

| Papel | Quem dá | O que pode |
|---|---|---|
| **Visitante (sem login)** | — | Ver os horários livres e ocupados na página pública (sem nomes). **Não reserva.** |
| **Aguardando liberação** | A própria pessoa, ao se cadastrar | Entrar no sistema e consultar a Agenda (a grade do dia). **Não reserva.** |
| **Professor** | Administrador, em Usuários e grupos | Reservar em nome próprio; ver, editar e excluir **as próprias** reservas futuras. Na Agenda, as reservas dos colegas aparecem só como "Reservado". |
| **Coordenação** | Administrador, em Usuários e grupos | Reservar em nome próprio; ver as reservas de todos; editar e excluir qualquer reserva, inclusive as que já aconteceram; ver as Alterações de reservas. |
| **Administrador** | Quem instala o sistema | Tudo o que a coordenação faz, e mais: reservar em nome de um professor, criar reservas que se repetem, reservar sem limite de data, trocar o professor de uma reserva, e cuidar de usuários, turmas, dias sem aula, configurações e backup. |

- A coordenação reserva sempre, mesmo sem estar no grupo **Professores** (decidido em 22/10/2026).
- Uma conta desativada não entra mais, mas as reservas e o histórico dela continuam.

## 2. Fazer uma reserva

Uma reserva é **um ambiente, numa data, num horário**, para uma turma e uma aula.

1. **Não existe reserva dupla:** o mesmo ambiente, na mesma data e no mesmo horário, só pode ter uma reserva.
2. **Não se reserva no passado.** Para hoje, o horário deixa de aceitar reserva **quando a aula começa** ⚙. Pode ser mudado para "durante a aula": aí aceita reserva até **faltarem 15 minutos para a aula terminar**.
3. **Até quando:** professores e coordenação reservam até **60 dias à frente** ⚙. O administrador não tem limite.
4. **Turno da noite:** pode ser desligado ⚙. Desligado, ninguém reserva à noite; as reservas da noite já feitas continuam valendo.
5. **Dias sem aula:** não há reserva aos **domingos** ⚙ nem nos dias marcados em **Dias sem aula** (feriados, recessos e férias).
6. **Turma:** precisa estar ativa e ser do **ano letivo da data** da reserva (a turma "71" de 2026 não serve para uma data de 2027). O segmento (EF I, EF II, EM, Outros) vem da turma.
7. **Vários horários no mesmo dia:** dá para reservar vários horários do mesmo ambiente de uma vez. Se algum já estiver ocupado, o sistema mostra quais e deixa criar só os livres.
8. **Reservas que se repetem** (só o administrador): diárias ou semanais, até 365 vezes. Dias sem aula são pulados e não contam. Se alguma data estiver ocupada, o sistema lista e pergunta se deve criar só as livres. A série é gravada inteira ou nada.
9. **Em nome de outro professor** (só o administrador): a reserva fica com o professor escolhido, que recebe um e-mail.

## 3. Alterar uma reserva

1. Só reservas que **ainda não aconteceram** podem ser alteradas.
2. O professor altera só as próprias; a coordenação e o administrador, qualquer uma.
3. Mudar a data ou o horário passa pelas mesmas regras de uma reserva nova (item 2).
4. O administrador pode **passar a reserva para outro professor**; os dois recebem aviso.
5. Quando a coordenação ou o administrador alteram a reserva de outra pessoa, o dono recebe um e-mail com o que mudou.

## 4. Excluir uma reserva

1. O professor exclui só as próprias reservas **futuras**. As que já aconteceram fazem parte do histórico, e só a coordenação as exclui.
2. Numa série, dá para excluir só a reserva escolhida ou ela e as seguintes. As que já aconteceram nunca são excluídas junto.
3. Excluir uma reserva é na hora, sem janela de confirmação: o aviso no rodapé traz **Desfazer**, que vale por **10 minutos**. Numa série, a janela abre para perguntar se as seguintes vão junto. Sem JavaScript, continua a página de confirmação. A reserva volta só se o horário ainda estiver livre e não tiver passado.
4. Quando a coordenação exclui a reserva de outra pessoa, o dono recebe um e-mail; se ela desfizer, o dono é avisado de novo.

## 5. Dias sem aula

1. Domingo é sempre fechado ⚙.
2. Feriados, recessos e férias são marcados pelo administrador em **Dias sem aula**, um dia ou um período.
3. Ao marcar um dia (ou um ambiente) sem aula que já tem reservas, essas reservas são **canceladas**: ficam no histórico como excluídas ("Dia sem aula: motivo") e cada professor recebe um e-mail com a lista (decidido em 22/10/2026).

### Mesma turma ou mesmo professor em dois lugares

1. Se a turma da reserva (ou o professor dela) já estiver em **outro ambiente no mesmo dia e horário**, o sistema avisa e pede "Reservar mesmo assim". Às vezes é de propósito (turma dividida); por isso não é proibido.
2. Na edição, só confere se a data, o horário, o ambiente ou a turma mudaram.

### Séries

1. Só o administrador cria reservas que se repetem, sem o limite de antecedência dos professores, mas **no máximo até o fim do ano letivo** (31/12) da primeira data (decidido em 22/10/2026).

### Lista de reservas

1. A lista é separada por dia ("Hoje", "Amanhã", depois o dia da semana). Uma série que se repete (semanal ou diária) aparece uma vez só, na próxima data, com "Toda segunda · 6 vezes" e as datas.
2. Dá para ver em **cards** ou em **lista** compacta; a escolha fica guardada. "Carregar mais" traz as próximas 12.
3. **Ações em lote** (só o administrador): marcar várias reservas e excluir (com "Desfazer") ou passar para outro professor. Só as que ainda vão acontecer mudam de dono; cada professor recebe um e-mail só, com a lista.

### Agenda clássica

1. A Agenda tem duas visões: **Grade** (todos os ambientes lado a lado) e **Clássica** (como a planilha antiga: um ambiente, os turnos em colunas, com Prof., Turma e Aula em cada horário).
2. As regras são as mesmas nas duas: o professor vê as reservas dos colegas só como "Reservado"; a coordenação e o administrador veem tudo.

### Ambiente bloqueado (manutenção)

1. Na tela **Dias sem aula**, o administrador pode escolher um **ambiente**: só ele fica fechado no dia (ou período), e os outros continuam abertos.
2. Ninguém reserva o ambiente bloqueado; na Agenda ele aparece como **Indisponível**, com o motivo.
3. Numa série (reserva que se repete), o dia bloqueado aparece como conflito e pode ser pulado.
4. Reservas que já existiam no dia não são apagadas: a tela avisa quantas são, para a coordenação falar com os professores.

## 6. Turmas e segmentos

1. Cada turma pertence a um segmento e a um ano letivo. Na virada do ano, o administrador copia as turmas para o ano seguinte.
2. Turma desativada some da nova reserva, mas continua nas reservas antigas.
3. Turma com reservas não pode ser excluída, só desativada. O mesmo vale para segmento com turmas.
4. Em **Usuários → Editar**, o administrador pode ligar a pessoa às **turmas** dela. As turmas aparecem separadas por segmento, com um atalho para marcar o segmento inteiro. Na nova reserva (e ao editar), ela vê só essas turmas. Sem nenhuma turma marcada, vê todas, como antes.
   O mesmo vínculo também é feito em **Turmas → Editar**, na lista **Professores da turma** (com filtro pelo nome). Mudar num lugar muda no outro.
5. Vale para professores e coordenação. O administrador vê todas as turmas, inclusive quando reserva em nome de outra pessoa.
6. O sistema também confere ao salvar: a pessoa não grava uma turma que não é dela. Na edição, a turma que a reserva já tinha continua aceita.
7. Na virada do ano, **Copiar turmas** leva junto quem está ligado a cada turma (a turma nova do mesmo nome). Se nenhuma turma ligada à pessoa estiver ativa no ano atual, ela vê todas, para não ficar sem poder reservar.

## 7. Contas e acesso

1. O cadastro pede nome, sobrenome, e-mail e senha, e só vale depois de confirmar o e-mail com um código (válido por 1 hora). O cadastro pode ser limitado a e-mails da escola ⚙.
2. Para entrar: e-mail, senha e um código enviado por e-mail. O navegador pode ser marcado como confiável por 30 dias.
3. Depois de 5 tentativas erradas, o login fica bloqueado por 15 minutos.
4. A sessão termina ao fechar o navegador ou depois de 8 horas sem uso.
5. **Ver como:** o administrador pode ver o sistema como qualquer conta ativa que não seja de administrador (botão **Ver como** em Usuários). É só visualização: nenhum formulário é salvo, e uma faixa no topo lembra o modo. "Voltar a ser administrador" ou "Sair" encerram o modo.

## 8. Horários sem login

1. A página **Horários dos ambientes** mostra, para qualquer pessoa, se cada horário está livre, ocupado ou fechado, de hoje até 120 dias à frente.
2. Ela **não mostra** turma, aula nem professor de nenhuma reserva.
3. Para reservar é preciso entrar; depois do login, a reserva abre no horário escolhido.
4. O administrador pode desligar a página em **Configurações** ⚙.

### Card "Hoje" na página Reservas

1. Mostra os horários de hoje em **todos os ambientes, lado a lado**, começando pelo ambiente padrão das Configurações (o Laboratório de Informática). No topo, o **próximo horário livre** em qualquer ambiente, que abre a reserva com um clique.
2. Para cada turno:
   - **até 2 horários ocupados**: "Horários disponíveis hoje", com todos os livres;
   - **mais de 2 ocupados**: "Alguns horários disponíveis hoje", com até 3 livres e "e mais N";
   - **nenhum livre**: "Sem horários disponíveis no turno (Matutino/Vespertino/Noturno)";
   - **todos os horários já passaram**: "Turno encerrado por hoje".
3. Horário que já passou não conta como livre (segue a regra "bloquear ao iniciar" das Configurações). Com essa regra desligada, o horário cuja aula já começou continua livre, marcado "em andamento" (também na Agenda), até faltarem 15 minutos para terminar. O turno da noite só aparece se estiver ligado.
4. Em domingo, feriado ou recesso, o card diz que a escola está fechada.
5. Quem pode reservar clica no horário livre e a nova reserva abre já preenchida.

### "Avise-me se liberar"

1. Quando o card **Hoje** mostra "Sem horários disponíveis no turno", quem pode reservar clica em **Avise-me se liberar**. Os pedidos formam uma **fila**, por ordem de chegada (um por ambiente, dia e turno).
2. Se uma reserva daquele ambiente, dia e turno for **excluída**, o horário fica **guardado para o primeiro da fila por 1 hora** (ou até a aula começar, o que vier antes). O prazo muda em **Configurações → Regras** (de 15 minutos a 4 horas). Ele recebe um e-mail e vê, na página Reservas, os botões **Reservar** e **Não preciso**.
3. Enquanto está guardado, os outros veem o horário como "Guardado para a fila até 14:30" e não conseguem reservar.
4. Se a pessoa reservar, o horário é dela. Se clicar em **Não preciso** ou o prazo acabar, o horário passa para o próximo da fila, com o mesmo prazo; sem ninguém na fila, fica livre para todos.
5. Cada pessoa recebe a oferta uma vez: o pedido dela sai da fila quando o horário é oferecido.
6. Se faltarem menos de 15 minutos para a aula, não há como guardar: todos da fila recebem o e-mail e quem reservar primeiro fica com o horário (como antes).
7. Não avisa quando o horário que liberou já passou, quando o dia ou o ambiente ficou fechado, nem quem excluiu a própria reserva. Equipamentos (abaixo) não têm fila: quem pediu recebe o e-mail quando liberar alguma unidade.
8. Clicar de novo em **Avise-me se liberar** sai da fila. Os pedidos de dias que já passaram são apagados pela tarefa diária.

### Usei / Não usei

1. Depois que a aula começa, o dono da reserva pode marcar **Usei** ou **Não usei**. A coordenação e o administrador podem marcar por qualquer professor.
2. Na página Reservas aparece o card **Confirme o uso** com as aulas dos últimos 14 dias ainda sem resposta (até 5); o Histórico mostra a coluna **Uso** e o filtro "Sem resposta".
3. Dá para trocar a resposta depois. Marcar não muda nada na reserva: serve para saber o uso de verdade.
4. Em Relatórios aparecem as reservas usadas, as não usadas e as sem resposta, e a taxa de uso (usadas ÷ respondidas).
5. **Obrigatório ao entrar:** quem entra no sistema e tem aulas suas **já terminadas** nos últimos 14 dias sem resposta vê o card **Confirme o uso** por cima da página. O card não fecha (sem X, Esc ou clique fora) até todas serem respondidas; cada resposta some da lista na hora. Há o botão "Marcar todas como Usei". Enquanto o card está aberto, dá para ver as páginas, mas nada mais é salvo (reservar, excluir etc. esperam as respostas).
6. Vale uma vez por login: uma aula que termina enquanto a pessoa está no sistema não bloqueia nada (aparece no card e fica para o próximo login). O modo "Ver como" do administrador não é bloqueado.
7. Dá para desligar em **Configurações → Regras** ("Pedir a confirmação de uso ao entrar"). Enquanto a tela nunca foi salva, vale o `.env` (`CONFIRMAR_USO_NO_LOGIN`).
8. Em **Relatórios**, a coordenação e o administrador veem a tabela **Não usadas por professor**: para cada professor, as aulas que já terminaram no filtro, quantas foram usadas, não usadas e sem resposta, em ordem de mais não usadas.

### Equipamentos com quantidade

1. Um ambiente pode ser um **equipamento com unidades** (ex.: carrinho com 30 notebooks). Em **Configurações → Ambientes**, preencha "Unidades"; vazio é um ambiente comum (uma reserva por horário).
2. Na reserva de um equipamento, a pessoa diz **quantas unidades** quer (de 1 até o total). Várias turmas podem usar o mesmo equipamento no mesmo horário, desde que a soma não passe do total.
3. A Agenda mostra quem já reservou e quantas unidades sobram ("Livre: 15 de 30"). O horário só fica ocupado quando não sobra nenhuma unidade.
4. Nas séries e em "+ Adicionar horário", todas as reservas pedem a mesma quantidade; onde não couber, é conflito.
5. Diminuir as unidades de um equipamento não cancela reservas: as que já existem continuam, e as novas só entram se couberem no novo total.
6. Duas pessoas reservando o mesmo equipamento no mesmo instante: a segunda espera a primeira terminar de gravar e confere de novo o que sobrou, para a soma nunca passar do total.

### QR code na porta

1. Em **Configurações → Ambientes**, cada ambiente tem o botão **QR da porta**: uma página para imprimir com o nome do ambiente e um QR code.
2. Quem escaneia abre a **Agenda do dia daquele ambiente** (com o endereço curto `/a/CODIGO/`). Sem login, o sistema pede para entrar e depois leva para lá.
3. O endereço usa o `SITE_URL` do `.env`; sem ele, o endereço com que a página foi aberta. Imprima a placa a partir do site publicado, não do computador local.

### Troca de horário entre professores

1. Na **Agenda**, um horário reservado por outro professor tem o botão **Propor troca**. O professor escolhe uma reserva sua para oferecer em troca e pode deixar um recado.
2. Só entram reservas que ainda não começaram, de **ambientes comuns** (equipamentos com unidades ficam de fora) e com dono. Não dá para trocar com uma reserva própria.
3. Quem propõe não fica sabendo o nome do outro professor antes da resposta (o professor continua vendo só "Reservado" nos horários dos outros).
4. Cada reserva pode estar em **um pedido de troca aberto por vez**, oferecida por quem a reservou. Uma reserva pode receber vários pedidos.
5. O outro professor recebe um e-mail e vê o pedido na página **Reservas**, com **Aceitar** e **Recusar**. Quem propôs vê o pedido lá também e pode **Cancelar**.
6. Ao aceitar, as duas reservas **trocam de dia, horário e ambiente na hora**. Cada uma continua com a turma, a aula e o professor dela. Fica registrado no histórico das duas, e quem propôs recebe um e-mail com a resposta.
7. Se a turma ou o professor já estiver em outro ambiente no horário novo, o sistema avisa e pede **"Propor mesmo assim"** (como na reserva).
8. O pedido deixa de valer se uma das aulas começar, se uma das reservas for excluída ou alterada (dia, horário ou ambiente), ou se uma delas for trocada em outro pedido.

### Ligar os computadores antes da aula

1. Em **Configurações → Ambientes**, cada ambiente pode ter a lista dos computadores (o endereço MAC de cada um, um por linha).
2. Ligado em **Configurações → Regras**, o sistema manda o sinal de ligar (Wake-on-LAN) aos computadores do ambiente **alguns minutos antes de cada aula reservada** (padrão: 10 minutos; de 5 a 60).
3. O sinal só chega pela rede da escola. Com o sistema publicado fora dela (PythonAnywhere), um computador da escola roda o programa `scripts/ligar_computadores.py`, que pergunta ao site o que ligar e manda o sinal. O site só responde com a chave `WOL_CHAVE` do `.env`.
4. Os computadores precisam estar com o Wake-on-LAN ligado na BIOS e na placa de rede. Desligar no fim do dia fica para depois.

### Lembretes e calendário

1. Na véspera, cada professor recebe por e-mail as reservas do próximo dia de aula, com um arquivo de calendário (.ics) anexo. Liga e desliga em **Configurações**; depende da tarefa diária no servidor.
2. Cada reserva tem o botão **Calendário**, que baixa o arquivo para o Google Agenda, Outlook ou celular. As reservas feitas pelo administrador em nome de alguém já levam o arquivo no e-mail.

### Ocupação (Relatórios)

1. A coordenação e o administrador veem, em **Relatórios**, a parte dos horários de aula que foi reservada em cada ambiente e turno.
2. A conta usa todas as reservas do período (o filtro De/Até; sem filtro, o mês atual). Ficam de fora os dias sem aula e os dias em que o ambiente esteve bloqueado.

## 9. Registro de tudo

0. Cada reserva tem um **número interno** (o do banco de dados), mostrado como **#245**. Clicar no número mostra o resumo e todo o histórico dela. O número continua no histórico depois que a reserva é excluída, e o "Desfazer" devolve a reserva com o mesmo número. O dono vê o histórico das próprias reservas; a coordenação e o administrador, de todas, inclusive das excluídas.

1. Cada reserva criada, alterada, passada para outro professor, excluída ou restaurada fica registrada, com quem fez, quando e o que mudou.
2. O registro continua mesmo depois que a reserva é excluída e não pode ser apagado pelo sistema.
3. A coordenação e o administrador veem tudo em **Alterações de reservas**; cada reserva mostra o próprio histórico na tela de edição.

---

## Para decidir

Perguntas que o sistema ainda não responde, ou responde de um jeito que talvez não seja o desejado. Anote a decisão ao lado de cada uma.

1. **Coordenação reserva?** Hoje a coordenação só cria reservas se também estiver no grupo Professores. Ela deveria poder reservar sempre? E reservar em nome de um professor, como o administrador?
2. **Dia sem aula com reservas:** ao marcar um feriado num dia que já tem reservas, o sistema deveria **cancelar** essas reservas e avisar os professores automaticamente?
3. **Séries do administrador** podem passar dos 60 dias (por exemplo, uma aula semanal o semestre inteiro). Está certo assim?
4. **Limite por professor:** deve existir um máximo de horários por semana para cada professor em cada ambiente? Qual?
5. **Ambientes com aprovação:** algum ambiente (ex.: o Anfiteatro) deve exigir aprovação da coordenação antes de a reserva valer?
6. **Cancelamento em cima da hora:** deve haver um prazo mínimo para cancelar (ex.: até 2 horas antes)? E registrar quando o professor **não compareceu**?
7. **Desfazer:** 10 minutos para desfazer uma exclusão é suficiente?
8. **Quem vê o quê:** professores devem continuar vendo só "Reservado" nas reservas dos colegas, ou ver também a turma e o nome do professor?

| Pergunta | Decisão | Quem decidiu | Data |
|---|---|---|---|
| 1 | Sim, a coordenação reserva sempre (sem precisar estar em Professores) | Coordenação | 22/10/2026 |
| 2 | Cancelar as reservas do dia e avisar cada professor por e-mail | Coordenação | 22/10/2026 |
| 3 | Sim, mas no máximo até o fim do ano letivo (31/12) | Coordenação | 22/10/2026 |
| 4 | Não: sem limite por professor | Coordenação | 22/10/2026 |
| 5 | Nenhum ambiente exige aprovação | Coordenação | 22/10/2026 |
| 6 | Sem prazo mínimo para cancelar | Coordenação | 22/10/2026 |
| 7 | Sim, 10 minutos | Coordenação | 22/10/2026 |
| 8 | Continuam vendo só "Reservado" | Coordenação | 22/10/2026 |
