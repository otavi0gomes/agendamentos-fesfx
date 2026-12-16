# Regras do Agenda FESFX

**Rascunho para a coordenação revisar.** Este documento descreve, em linguagem da escola, como o sistema funciona hoje (versão 0.89, atualizado em 07/12/2026). Toda regra nova deve entrar aqui **antes** de entrar no sistema. As perguntas que ainda precisam de decisão estão no fim, em "Para decidir".

Os números marcados com ⚙ podem ser mudados pelo administrador em **Configurações**, sem mexer no sistema.

---

## 1. Quem é quem

| Papel | Quem dá | O que pode |
|---|---|---|
| **Visitante (sem login)** | — | Ver os horários livres e ocupados na página pública (sem nomes). **Não reserva.** |
| **Aguardando liberação** | A própria pessoa, ao se cadastrar | Entrar no sistema e consultar a Agenda (a grade do dia). **Não reserva.** |
| **Professor** | Administrador, em Usuários e grupos | Reservar em nome próprio; ver, editar e excluir **as próprias** reservas futuras. Na Agenda, as reservas dos colegas aparecem só como "Reservado". |
| **Coordenação** | Administrador, em Usuários e grupos | Reservar em nome próprio; ver as reservas de todos; editar e excluir qualquer reserva, inclusive as que já aconteceram; ver as Alterações de reservas. Não entra no painel de administração (`/admin/`), que é só do administrador. |
| **Administrador** | Quem instala o sistema | Tudo o que a coordenação faz, e mais: reservar em nome de um professor, criar reservas que se repetem, reservar sem limite de data, trocar o professor de uma reserva, e cuidar de usuários, turmas, dias sem aula, configurações e backup. |

- A coordenação reserva sempre, mesmo sem estar no grupo **Professores** (decidido em 22/10/2026).
- Uma conta desativada não entra mais, mas as reservas e o histórico dela continuam. Se o administrador escolher liberar as reservas futuras dela, cada uma fica em Alterações de reservas como excluída ("Conta desativada").

## 2. Fazer uma reserva

Uma reserva é **um ambiente, numa data, num horário**, para uma turma e uma aula.

1. **Não existe reserva dupla:** o mesmo ambiente, na mesma data e no mesmo horário, só pode ter uma reserva.
2. **Não se reserva no passado.** Para hoje, o horário deixa de aceitar reserva **quando a aula começa** ⚙. Pode ser mudado para "durante a aula": aí aceita reserva até **faltarem 20 minutos para a aula terminar** (eram 15 até 10/12/2026).
3. **Até quando:** professores e coordenação reservam até **60 dias à frente** ⚙. O administrador não tem limite.
4. **Turno da noite:** pode ser desligado ⚙. Desligado, ninguém reserva à noite; as reservas da noite já feitas continuam valendo.
5. **Dias sem aula:** não há reserva aos **domingos** ⚙ nem nos dias marcados em **Dias sem aula** (feriados, recessos e férias).
6. **Turma:** precisa estar ativa e ser do **ano letivo da data** da reserva (a turma "71" de 2026 não serve para uma data de 2027). O segmento (EF I, EF II, EM, Outros) vem da turma. A lista de turmas mostra só as do ano da data escolhida; ao trocar a data para outro ano, a lista troca junto.
7. **Vários horários no mesmo dia:** dá para reservar vários horários do mesmo ambiente de uma vez. Se algum já estiver ocupado, o sistema mostra quais e deixa criar só os livres.
8. **Reservas que se repetem** (só o administrador): diárias ou semanais, até 365 vezes. Dias sem aula são pulados e não contam. Se alguma data estiver ocupada, o sistema lista e pergunta se deve criar só as livres. A série é gravada inteira ou nada.
9. **Em nome de outro professor** (só o administrador): a reserva fica com o professor escolhido, que recebe um e-mail.

## 3. Alterar uma reserva

1. Só reservas que **ainda não aconteceram** podem ser alteradas.
2. O professor altera só as próprias; a coordenação e o administrador, qualquer uma.
3. Mudar a data ou o horário passa pelas mesmas regras de uma reserva nova (item 2).
4. O administrador pode **passar a reserva para outro professor**; os dois recebem aviso.
5. Quando a coordenação ou o administrador alteram a reserva de outra pessoa, o dono recebe um e-mail com o que mudou.
6. **Nome do professor nas reservas:** cada reserva mostra o nome de quem é dona dela. Quando o nome da conta muda (em Usuários e grupos ou em Meu perfil), **todas as reservas dessa pessoa** passam a mostrar o nome novo, inclusive as que já aconteceram: é a mesma pessoa, só com o nome corrigido. O histórico de alterações não muda (ele guarda como a reserva estava em cada momento).

## 4. Excluir uma reserva

0. **Nas telas, a ação se chama "Cancelar horário"** (botões, janela de confirmação, ações em lote, mensagens e o e-mail ao dono). Aqui e no código continua "excluir". Para o professor, quem apaga a reserva está devolvendo o horário; "excluir" soava como apagar um registro. O histórico (Alterações de reservas) continua dizendo "Excluída".

1. O professor exclui só as próprias reservas **futuras**. As que já aconteceram fazem parte do histórico, e só a coordenação as exclui.
2. Numa série, dá para excluir só a reserva escolhida ou ela e as seguintes. As que já aconteceram nunca são excluídas junto.
3. Excluir uma reserva é na hora, sem janela de confirmação: o aviso no rodapé traz **Desfazer**, que vale por **10 minutos**. Numa série, a janela abre para perguntar se as seguintes vão junto. Sem JavaScript, continua a página de confirmação. A reserva volta só se o horário ainda estiver livre e não tiver passado.
4. Quando a coordenação exclui a reserva de outra pessoa, o dono recebe um e-mail; se ela desfizer, o dono é avisado de novo.
5. **Cancelar uma aula que já terminou não apaga a reserva:** ela continua no histórico e fica registrada como **"Não usei"** (com a data e quem marcou). Vale para o botão "Cancelar horário" e para as ações em lote. Em Alterações de reservas aparece como "Alterada", com o detalhe "Cancelada depois da aula: registrada como Não usei". Não há "Desfazer" para isso: para trocar a resposta, use Usei / Não usei.
   - Junto com reservas que ainda não terminaram (ex.: em lote), as que ainda vão acontecer ou estão acontecendo são excluídas, como antes, e só as que já terminaram viram "Não usei".

## 5. Dias sem aula

1. Domingo é sempre fechado ⚙.
2. Feriados, recessos e férias são marcados pelo administrador em **Dias sem aula**, um dia ou um período.
3. Ao marcar um dia (ou um ambiente) sem aula que já tem reservas, essas reservas são **canceladas**: ficam no histórico como excluídas ("Dia sem aula: motivo") e cada professor recebe um e-mail com a lista (decidido em 22/10/2026). Só as reservas que **ainda não terminaram** são canceladas: marcar um dia que já passou não apaga as aulas que já aconteceram (elas são histórico).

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
3. Clicar numa reserva abre a alteração: o professor, só nas próprias; a coordenação e o administrador, em qualquer uma. **Arrastar** (no computador; ao soltar, a janela "Mover a reserva?" do sistema pede a confirmação) uma reserva para outro horário vale para a própria pessoa e para o administrador; a coordenação não arrasta as reservas dos outros (para não mover sem querer).
4. **Preencher como numa planilha** (Clássica, para quem pode reservar): num horário **Livre**, clicar em **Turma** ou **Aula** (ou chegar nelas pelo teclado e apertar Enter ou começar a digitar) transforma a célula em campos.
   - **Prof.**: o administrador digita o professor, com a lista de sugestões (os professores ativos); a reserva fica em nome dele, que recebe o aviso por e-mail, como na janela. Em branco, fica em nome do próprio administrador. Para os outros, Prof. é sempre a própria pessoa (só o administrador reserva em nome de outro).
   - **Turma**: digitar e escolher da lista de sugestões. Valem só as turmas do ano da data e, para quem tem turmas ligadas à conta, só essas.
   - As sugestões aparecem enquanto se digita (ou ao clicar no campo): basta o começo do nome, se só um combinar.
   - **Passar o mouse** num horário livre mostra, apagadas, as sugestões de preenchimento: em Prof., o próprio nome; em Turma, a turma da última reserva da pessoa (se for do ano da data). Deixar o campo em branco aceita a sugestão.
   - **Enter** no Prof. passa para a Turma; **Enter** na Turma passa para a Aula; **Enter** na Aula grava e desce para o próximo horário livre da coluna. **Tab** passa de um campo ao outro; **Esc** desiste.
   - Sair da célula com Turma e Aula preenchidas também grava. Com só uma delas, a célula avisa o que falta e não grava.
   - Valem as mesmas regras da janela de nova reserva: horário que já começou, limite de dias à frente, dia fechado, horário ocupado nesse meio-tempo. Se algo impedir, o motivo aparece na própria célula.
   - Se a mesma turma (ou a mesma pessoa) já estiver em outro ambiente nesse horário, a célula avisa e manda usar a janela completa, que pede a confirmação.
   - As **setas para cima e para baixo** andam entre as células da mesma coluna (Turma com Turma, Aula com Aula).
   - Gravada, a célula vira "Ocupado · você", como as outras reservas. Para mudar depois, clicar em "Ocupado" abre a alteração.
   - **Ctrl+Z desfaz** (10/12/2026): na Agenda clássica, o Ctrl+Z desfaz o que a pessoa fez na página, do mais recente para o mais antigo: a reserva criada na célula (digitada ou colada) é excluída, com o mesmo aviso e histórico de uma exclusão; a reserva mudada na célula volta à Turma, à Aula e ao Prof. de antes. Uma colagem de várias linhas se desfaz com um Ctrl+Z só. Valem as regras de sempre (se o horário já passou, por exemplo, não dá para desfazer, e o aviso diz quantas ações voltaram). Dentro de um campo sendo digitado, o Ctrl+Z desfaz só a digitação. Recarregar ou sair da página esquece o que havia para desfazer.
   - **Mudar ali mesmo** (10/12/2026): num horário ocupado que a pessoa pode alterar (o professor, nas próprias reservas; a coordenação e o administrador, em todas), clicar em **Turma** ou **Aula** (o administrador também em **Prof.**), ou chegar pelo teclado e apertar Enter, F2 ou começar a digitar, vira campo com o valor atual.
     - **Enter** passa para o próximo campo, já selecionado; **Enter** na Aula grava. Sair da célula grava se algo mudou. **Esc** desfaz.
     - Valem as regras de "Alterar reserva": reserva que já aconteceu não muda, a turma precisa existir no ano da data, a aula não fica em branco. Data, horário, ambiente e observação continuam como estão (para mudá-los, "Ocupado" abre a alteração completa).
     - Prof. em branco ou igual mantém o dono. O administrador, ao trocar o Prof., passa a reserva para outra pessoa, com o histórico e os avisos por e-mail de sempre.
     - A reserva recém-criada na célula já pode ser mudada (e copiada) sem recarregar a página.
   - **Copiar e colar, como células** (10/12/2026, no computador, para quem pode reservar):
     - **Copiar:** clicar num horário ocupado (cujos dados a pessoa vê: a coordenação e o administrador, em todos; o professor, nos próprios) seleciona o bloco; **Ctrl+C** copia Prof., Turma e Aula. O bloco fica com a borda tracejada (Esc tira) e o texto vai também para a área de transferência, separado por tabulação, para colar no Excel ou no Google Planilhas.
     - **Colar:** num horário **Livre**, clicar em Turma ou Aula (ou chegar pelo teclado) e apertar **Ctrl+V** cria a reserva com a Turma e a Aula copiadas, com as mesmas regras e avisos da digitação na célula. O Prof. copiado só vale para o administrador; para os outros, a reserva fica em nome de quem cola. A observação não é copiada.
     - **Do Excel ou do Google Planilhas:** dá para colar linhas com as colunas "Turma, Aula" ou "Prof., Turma, Aula". Várias linhas preenchem os próximos horários livres da mesma coluna, de cima para baixo, um por linha; cada célula mostra o próprio erro, se houver. Um texto sem tabulação, numa célula sendo digitada, entra só naquele campo, como numa colagem comum.
     - A turma copiada precisa existir no ano da data em que se cola (pelo nome, se for de outro ano).
5. **"Não usou" em vermelho:** na Clássica, uma reserva marcada como **Não usei** (pelo professor, pela coordenação ou ao cancelar depois da aula) aparece com o bloco em vermelho e o título **"Não usou"** no lugar de "Ocupado". Quem vê é quem já vê os dados da reserva: a coordenação e o administrador, em todas; o professor, nas próprias. Para o professor, a reserva de um colega continua só "Ocupado".
6. **"Encerrado" nas aulas usadas:** depois que a aula termina, uma reserva marcada como **Usei** aparece com o título **"Encerrado"** e o bloco apagado (como os horários livres que já passaram), mas com Prof., Turma e Aula à vista. Quem não vê os dados da reserva (o professor, na reserva de um colega) também vê "Encerrado". Aula que terminou **sem resposta** continua "Ocupado" até alguém marcar Usei ou Não usei.

### Janela de nova reserva

1. O botão de confirmar fica sempre à vista, no rodapé da janela; só o meio rola. Numa tela estreita (celular ou janela pequena), a janela sobe de baixo e tem a **altura do conteúdo** (14/12/2026): o rodapé fica logo depois da Observação, sem um espaço vazio no meio.
2. Acima do botão, um **resumo** do que vai ser reservado, em etiquetas que mudam enquanto a pessoa preenche: "Quarta, 25/11", "08:40 e 09:50", "Anfiteatro", "Turma 64". Enquanto falta algo obrigatório, o resumo diz o quê ("Falta: turma e aula"). O botão de confirmar **não** fica desligado: ao confirmar com algo faltando, o servidor mostra o erro em cada campo (botão desligado não explica por quê, e o leitor de tela pula).
3. **Data:** a janela já vem com **hoje** (ou o próximo dia de aula, se hoje a escola fecha); **a partir das 18h30, com o próximo dia de aula** (09/12/2026), porque à noite a reserva quase sempre é para o dia seguinte. Botões "Hoje", "Amanhã" (ou o próximo dia de aula, se amanhã a escola fecha) e "+1 semana" (o mesmo dia da semana seguinte), na mesma linha do rótulo "Data · dia da semana", à direita (no celular, descem para baixo do rótulo). Setas **‹ ›** dos dois lados do campo (14/12/2026) vão para o dia de aula anterior ou o seguinte, pulando os dias em que a escola fecha. Os botões e as setas respeitam o limite de datas (não voltam antes de hoje nem passam do limite de dias à frente). Aberta por um link com data fora desse limite (16/12/2026), a janela vem com a data mais próxima permitida (hoje, ou o último dia permitido) e um aviso, em vez de abrir na data que daria erro ao confirmar.
4. **Horários:**
   - livre: borda sólida verde; escolhido: azul cheio; ocupado: cinza, riscado e com listras; já passou: cinza. Uma legenda curta ao lado de "Horário" explica as cores.
   - tocar (ou passar o mouse) num horário que não dá para escolher mostra o motivo, abaixo dos horários: "já passou", o motivo do bloqueio do ambiente, ou quem reservou. Quem reservou segue a regra de sempre: a coordenação e o administrador veem o nome; o professor vê "sua reserva" nas próprias e só "reservado" nas dos colegas.
   - dá para tocar em mais de um (por exemplo, duas aulas seguidas) para reservar vários no mesmo dia; o ícone "?" ao lado de "Horário" avisa isso (abre ao passar o mouse ou ao tocar).
   - no celular os botões de horário têm 44 px de altura.
   - **Aberta a partir de um horário escolhido** (no card Hoje do Início ou na Agenda), a janela mostra só os horários do **turno** daquele horário, para caber na tela; o link "Mostrar os outros turnos" traz os demais. Pelo botão "Nova reserva" (ou o "+" do celular), sem horário escolhido, aparecem todos os turnos (09/12/2026).
5. **Turma:** um campo só, de busca: ao tocar abre a lista, ao digitar filtra (sem acento nem maiúscula; "7" mostra 70 a 74), e dá para escolher com as setas e Enter. As 5 turmas que a pessoa mais usou aparecem primeiro, em "Suas mais usadas". Continua valendo só as turmas do ano da data.
6. **Aula:** continua texto livre, porque também serve para eventos e reuniões. As sugestões **Atividade**, **Edify Play** e **Avaliar** ficam no próprio campo (10/12/2026): o placeholder mostra quais são ("Ex.: Atividade, Edify Play, Avaliar") e, enquanto a pessoa digita, o resto da sugestão que começa com o texto aparece em cinza dentro do campo; **Tab** (ou a seta para a direita no fim do texto) completa, Esc dispensa, e dá para continuar escrevendo outra coisa. Sem diferenciar acento e maiúscula. Vale também ao editar uma reserva. A lista fica em `AgendamentoForm.SUGESTOES_AULA`.
7. **Disposição:** em cima, Data e Ambiente; embaixo, à esquerda os Horários e à direita Turma e Aula, uma sob a outra; depois Observação e "Repetir esta reserva". No celular, tudo numa coluna, nessa ordem.
8. **Administrador:** "Professor" (em nome de quem a reserva fica) é o primeiro campo; a repetição fica recolhida em "Repetir esta reserva" e abre sozinha quando já tem repetição escolhida.
9. **Professor e coordenação** (14/12/2026): a nova reserva não mostra o campo "Professor": ela é sempre de quem marca. Ele aparece (só para ler) quando a coordenação edita a reserva de outra pessoa.
10. **Ambiente** (14/12/2026): **no celular**, com até 5 ambientes, a lista vira botões grandes lado a lado, com o mesmo ícone das placas com QR (computador, palco, lâmpada ou agenda); um clique escolhe, e o que a Agenda ou o card Hoje escolheu já vem marcado. **No computador** continua a lista, com o ícone pequeno do ambiente escolhido dentro do campo, à esquerda (a lista aberta é a do navegador, só com os nomes). Com mais de 5 ambientes, a lista em todos os tamanhos.
11. **Turma e Aula lado a lado** numa tela estreita (a Aula mais larga). No computador continuam uma sob a outra, à direita dos horários.
12. **Observação recolhida** (14/12/2026) em "+ Adicionar observação": é opcional e pouco usada. Abre sozinha quando a reserva já tem observação (na edição) ou quando há erro nela.

### Página Agenda

0. **Agenda e Calendário são uma página só** (endereço `/disponibilidade/`), com o seletor **Dia · Semana · Mês** no topo:
   - **Dia** (padrão): a grade do dia, com Grade / Clássica, Modo TV e Imprimir. É nela que se reserva com um clique num horário livre.
   - **Semana** e **Mês** (o antigo Calendário, `?periodo=semana` ou `?periodo=mes`): as reservas de cada dia (todas, para a coordenação e o administrador; as próprias, para o professor) e os dias fechados com o motivo. Clicar num dia abre o **Dia** daquela data (a grade), em vez de abrir a reserva direto: ali se vê o que está livre e quem já reservou.
   - O endereço antigo `/calendario/` leva ao Mês da Agenda (os links e favoritos antigos continuam valendo).
   - Semana e Mês mostram quantas reservas há no período exibido; os totais de hoje e geral ficam no Início.
   - **Semana em mini grade** (padrão): cada dia é uma grade pequena, com os horários nas linhas (separados em Manhã, Tarde e, se ligada, Noite) e os ambientes nas colunas (abreviados: LAB, SAL, ANF; o nome inteiro aparece ao passar o mouse).
     - Cada quadradinho tem a cor do estado: livre, ocupado, **minha reserva**, **Não usou** (vermelho) e **Encerrado** (aula que terminou e foi usada), as mesmas cores da Agenda clássica.
     - A mini grade mostra a **ocupação do dia**, de todos, também para o professor: é o que se precisa ver para achar horário. Os detalhes (turma, aula, professor), ao passar o mouse, seguem a regra de sempre: a coordenação e o administrador veem todos; o professor, os dele (os dos colegas aparecem como "Reservado"; "Não usou" só aparece para quem vê os dados).
     - O quadradinho ocupado mostra a **turma** dentro dele (para quem vê os dados daquela reserva; para os outros fica só a cor).
     - No topo de cada dia, a **lotação**: horários ocupados sobre o total (ambientes × horários) e uma barrinha.
     - Clicar em qualquer lugar do dia, inclusive num quadradinho, abre o **Dia** daquela data.
     - Dias que já passaram ficam apagados.
   - **Fim de semana encolhido:** os dias da semana em que a escola não abre (⚙, padrão domingo; sábado também, se marcado) viram uma faixa estreita com "Fechado". Feriado num dia útil continua do tamanho normal, com o motivo.
   - **Lista** (troca Grade · Lista, acima da semana; a escolha fica guardada neste navegador): as reservas do dia em texto, uma por linha, com o ambiente abreviado e a cor dele (todas, para quem vê todas; as próprias, para o professor). Aparecem as 8 primeiras e "+N mais", que abre o dia.
   - No celular, a semana mostra dois dias por linha e esconde o fim de semana fechado.
0.1. **Disposição do Dia** (mesmas cores e letras de antes):
   - O topo é uma barra só: à esquerda a data (‹ data › Hoje; a caixa da data mostra a sigla do dia da semana depois de um traço, "02/12/2026 – Qua") e o ambiente; à direita Dia · Semana · Mês, Grade · Clássica e o menu **⋯**, com Modo TV e Imprimir.
   - Acima da grade, numa linha só: a **lotação do dia** (horários ocupados sobre o total, sem contar os ambientes indisponíveis) com uma barrinha, o **próximo horário livre** (que ainda não terminou) e, ao lado, os botões "Selecionar vários horários" e "Mostrar passados" (quebram para a linha de baixo se não couberem).
   - Na Grade, cada faixa de turno mostra quantos horários estão ocupados ("9/18 ocupados"). O cabeçalho das colunas mostra só o nome do ambiente.
   - A reserva ocupa duas linhas: turma e aula na primeira, professor na segunda (a observação, se houver, numa terceira). O bloco inteiro é o link para alterar; o texto "Alterar ›" saiu.
1. O cabeçalho mostra só o dia e o ambiente. As dicas ("clique em um horário livre", "reservas de outros professores aparecem como Reservado") ficam na legenda, no rodapé do quadro da grade: as cores à esquerda, as dicas à direita (no celular, uma embaixo da outra).
   - No celular, Dia · Semana · Mês fica na mesma linha do título "Agenda"; a data e o ambiente vêm embaixo, na largura toda. No Dia, o subtítulo ("Segunda-feira, 30 de novembro · todos os ambientes") não aparece no celular, porque repete a data e o ambiente escolhidos logo abaixo.
   - No celular não aparece "Selecionar vários horários" (um toque num horário livre já reserva); vários horários de uma vez continuam na janela de nova reserva.
1.1. **Agora:** a linha da aula que está acontecendo ganha o traço vermelho e o selo "agora", do início ao fim da aula, mesmo depois que ela deixa de aceitar reserva (com "bloquear ao iniciar", desde o início; sem ele, nos últimos 20 minutos). Essa linha nunca fica escondida com os horários que já passaram.
2. Na grade, o horário que passou **sem reserva** aparece como **"Ocioso"**, em cinza (antes, um traço "—"). A reserva cuja aula terminou ganha o selo **"Não usou"** (bloco em vermelho, sem apagar) ou **"Encerrado"** (cinza), como na Clássica, na Semana e no Mês (16/12/2026); sem resposta de uso, continua só apagada. Para o professor, a reserva de outra pessoa continua só "Reservado". Hoje, os horários que já passaram começam escondidos (quando são dois ou mais). O botão "Mostrar passados (N)", acima da grade, mostra e volta a ocultar. Na folha impressa aparecem sempre.
3. Horário livre cuja aula já começou aparece como "Livre · já começou", com o mesmo verde do livre e uma pulsação leve (sem animação para quem pediu menos movimento no sistema do computador ou celular).
4. No celular (tela de até 640 px): "Modo TV" e "Imprimir" saem; a troca Grade / Clássica só aparece para quem está na Clássica; o cabeçalho da tabela some quando há um ambiente só (o nome já está no seletor); a coluna de horário mostra o início em destaque e o fim embaixo; os horários livres têm pelo menos 44 px de altura.

### Ambiente bloqueado (manutenção)

1. Na tela **Dias sem aula**, o administrador pode escolher um **ambiente**: só ele fica fechado no dia (ou período), e os outros continuam abertos.
2. Ninguém reserva o ambiente bloqueado; na Agenda ele aparece como **Indisponível**, com o motivo.
3. Numa série (reserva que se repete), o dia bloqueado aparece como conflito e pode ser pulado.
4. Reservas que já existiam no ambiente nesses dias são canceladas (como no item 3 de "Dias sem aula"). O e-mail de cada professor traz, para cada reserva cancelada, os **outros ambientes livres no mesmo dia e horário**, com o link para reservar.

## 6. Turmas e segmentos

1. Cada turma pertence a um segmento e a um ano letivo. Na virada do ano, o administrador copia as turmas para o ano seguinte.
2. Turma desativada some da nova reserva, mas continua nas reservas antigas.
   Cada segmento tem o nome curto, usado nas etiquetas (EF I, EF II, EM), e o **nome por extenso**, usado nos relatórios, no PDF e na planilha (Ensino Fundamental 1, Ensino Fundamental 2, Ensino Médio). Os dois mudam em Turmas e segmentos → Segmentos.
3. Turma com reservas não pode ser excluída, só desativada. O mesmo vale para segmento com turmas.
4. Em **Usuários → Editar**, o administrador pode ligar a pessoa às **turmas** dela. As turmas aparecem separadas por segmento, com um atalho para marcar o segmento inteiro. Na nova reserva (e ao editar), ela vê só essas turmas. Sem nenhuma turma marcada, vê todas, como antes. Quando o papel marcado é **Administrador**, a seção Turmas fica escondida (o administrador sempre vê todas); trocar o papel faz a seção aparecer na hora.
   - **Em nome de um professor** (10/12/2026): quando o administrador escolhe o **Professor** na nova reserva (ou digita o Prof. na Agenda clássica), a lista de turmas passa a mostrar só as turmas desse professor, como se ele mesmo reservasse. O servidor também recusa outra turma ("A turma X não está entre as turmas de Fulano"). Professor sem turma ligada, e o próprio administrador, continuam com todas. Na alteração, a turma que a reserva já tem continua valendo enquanto a turma e o professor não mudarem. Na Agenda clássica, a turma sugerida (apagada) só vale se for desse professor.
   - **Só nome e sobrenome** (10/12/2026): na Agenda (grade, clássica, semana e mês) e no campo Professor da nova reserva, o professor aparece só com o primeiro nome e o último sobrenome ("Alcebíades Trindade"). Se dois professores ficariam com o mesmo nome curto, a lista da nova reserva e as sugestões da clássica mostram o nome inteiro dos dois. Nas outras telas (Reservas, Histórico, Relatórios, e-mails) o nome continua inteiro.
   - **Turma primeiro** (Agenda clássica, 10/12/2026): se o administrador digitar a Turma antes do Prof., a lista do Prof. sugere só os professores ligados a essa turma. Se ninguém estiver ligado a ela, sugere todos.
   O mesmo vínculo também é feito em **Turmas → Editar**, na lista **Professores da turma** (com filtro pelo nome). Mudar num lugar muda no outro.
5. Vale para professores e coordenação. O administrador vê todas as turmas, inclusive quando reserva em nome de outra pessoa.
6. O sistema também confere ao salvar: a pessoa não grava uma turma que não é dela. Na edição, a turma que a reserva já tinha continua aceita.
7. Na virada do ano, **Copiar turmas** leva junto quem está ligado a cada turma (a turma nova do mesmo nome). Se nenhuma turma ligada à pessoa estiver ativa no ano atual, ela vê todas, para não ficar sem poder reservar.

## 7. Contas e acesso

1. O cadastro pede nome, sobrenome, e-mail e senha, e só vale depois de confirmar o e-mail com um código (válido por 1 hora). O cadastro pode ser limitado a e-mails da escola ⚙.
2. Para entrar: e-mail, senha e um código enviado por e-mail. O navegador pode ser marcado como confiável por 30 dias.
3. **Bloqueio por tentativas erradas**, por 15 minutos:
   - 5 senhas erradas na mesma conta, a partir da mesma rede: bloqueia só essa conta nessa rede;
   - 15 senhas erradas na mesma conta, de qualquer rede: bloqueia essa conta;
   - 100 senhas erradas de uma mesma rede, em qualquer conta: bloqueia a rede inteira.
   Como toda a escola sai para a internet pelo mesmo endereço, os erros de uma pessoa não travam a entrada das outras. Entrar com a senha certa zera a contagem daquela conta.
4. A sessão termina ao fechar o navegador ou depois de 8 horas sem uso.
5. **Ver como:** o administrador pode ver o sistema como qualquer conta ativa que não seja de administrador (botão **Ver como** em Usuários). É só visualização: nenhum formulário é salvo, e uma faixa no topo lembra o modo. "Voltar a ser administrador" ou "Sair" encerram o modo.
6. **Backup:** o arquivo de backup traz todas as contas, por isso o administrador confirma a própria senha antes de baixar. Cada download fica no registro de segurança.
7. **"Esqueci minha senha":** no máximo 3 pedidos por e-mail e 10 por endereço de internet a cada hora. A resposta é sempre a mesma, exista ou não a conta, para ninguém descobrir quais e-mails estão cadastrados.
8. **Registro de segurança** (Configurações → Segurança, só o administrador): entradas no sistema, senhas ou códigos errados, bloqueios por tentativas, pedidos de nova senha, "Ver como", downloads de backup e trocas de papel ou de situação das contas. Cada linha diz quando, quem, o quê e de qual endereço de internet. O sistema guarda 180 dias e apaga o mais antigo na tarefa diária.
9. **Planilha (CSV):** texto que começa com `=`, `+`, `-`, `@` ou tabulação ganha um apóstrofo na frente, para o Excel mostrar como texto e não executar como fórmula.
10. **Cópia do backup por e-mail** ⚙: depois do backup diário, a tarefa diária manda o arquivo compactado para o e-mail de cada administrador ativo. Se o arquivo compactado passar de 15 MB, o e-mail sai sem anexo, avisando para baixar em Configurações → Backup. Cada envio fica no registro de segurança.
11. **Tarefa diária pelo computador da escola:** na conta gratuita do PythonAnywhere não há tarefa agendada. Um computador da escola chama, uma vez por dia, um endereço do site protegido por uma chave (`TAREFAS_CHAVE` no `.env`), e o site roda a tarefa diária (backup, cópia por e-mail, lembretes, resumo de domingo e limpeza). Roda **no máximo uma vez por dia**; se falhar, pode tentar de novo no mesmo dia. Sem a chave configurada, o endereço não existe.
12. **Sistema funcionando:** o endereço `/saude/` responde, sem login, se o site e o banco estão no ar (código 200 quando está tudo certo, 503 quando o banco não responde) e há quantas horas foi o último backup. Não mostra nenhum dado de reserva nem de conta. Serve para um serviço de monitoramento avisar quando o site cair.
13. **Senhas:** guardadas com Argon2. As senhas antigas continuam valendo e são convertidas no próximo login de cada pessoa, sem ninguém precisar trocar.
14. **Turmas no primeiro acesso:** o professor (grupo Professores, sem ser coordenação nem administrador) que ainda não tem nenhuma turma ligada à conta, ao entrar, vai para a tela **"Em quais turmas você dá aula?"** e só segue depois de marcar **pelo menos uma** turma.
   - Aparecem as turmas ativas do ano atual em diante, separadas por segmento, com "todas" em cada segmento.
   - As turmas marcadas são as mesmas de **Usuários → Editar → Turmas**: na nova reserva, a pessoa vê só essas turmas.
   - Enquanto não escolhe, só dá para sair do sistema; qualquer outra página volta para a escolha.
   - Quem já tem turmas ligadas (pelo administrador) não vê a tela. Se não houver nenhuma turma ativa cadastrada, a tela não aparece.
   - A escolha é **uma vez só**. Depois, o professor só **vê** as turmas em **Meu perfil → Minhas turmas**; para mudar, pede ao **administrador** (Usuários → Editar → Turmas).
   - No **Ver como**, a tela não aparece.

## 8. Horários sem login

1. A página **Horários dos ambientes** mostra, para qualquer pessoa, se cada horário está livre, ocupado ou fechado, de hoje até 120 dias à frente.
2. Ela **não mostra** turma, aula nem professor de nenhuma reserva.
3. Para reservar é preciso entrar; depois do login, a reserva abre no horário escolhido.
4. O administrador pode desligar a página em **Configurações** ⚙.
5. No celular, cada ambiente vira um cartão com os horários livres em botões, separados por turno. Os ocupados aparecem só como contagem e os que já passaram não aparecem. Deslizar o dedo para o lado troca o dia.
6. No celular, o topo da página traz:
   - os próximos 14 dias em que a escola abre, em botões, cada um com quantos horários livres tem (fim de semana e feriado não aparecem);
   - o filtro de turno, lembrado naquele celular;
   - o botão de compartilhar o link do dia;
   - o "próximo horário livre", com botão para reservar.
   A barra fica presa ao rolar. A página se atualiza sozinha a cada 3 minutos e ao voltar para ela. A contagem de livres por dia é guardada por 30 segundos; a reserva sempre confere o horário de novo.

### Card "Hoje" na página Início

1. Mostra os horários de hoje em **todos os ambientes, lado a lado**, começando pelo ambiente padrão das Configurações (o Laboratório de Informática). No topo, o **próximo horário livre** em qualquer ambiente, que abre a reserva com um clique.
2. Para cada turno:
   - **até 2 horários ocupados**: "Horários disponíveis hoje", com todos os livres;
   - **mais de 2 ocupados**: "Alguns horários disponíveis hoje", com até 3 livres e "e mais N";
   - **nenhum livre**: "Sem horários disponíveis no turno (Matutino/Vespertino/Noturno)";
   - **todos os horários já passaram**: "Turno encerrado por hoje".
3. Horário que já passou não conta como livre (segue a regra "bloquear ao iniciar" das Configurações). Com essa regra desligada, o horário cuja aula já começou continua livre, marcado "já começou" com o mesmo verde do livre e a pulsação leve da Agenda (16/12/2026; antes, amarelo tracejado), até faltarem 20 minutos para terminar. O turno da noite só aparece se estiver ligado.
4. Em domingo, feriado ou recesso, o card diz que a escola está fechada.
5. Quem pode reservar clica no horário livre e a nova reserva abre já preenchida.
6. O card mostra só o **turno atual** (o primeiro que ainda não acabou hoje). **Ver todos os turnos** mostra os outros, inclusive os encerrados. Quando todos já acabaram, o card diz "Os horários de hoje já acabaram".

### Página Início (endereço `/`)

0. **Aula agora (aviso):** enquanto houver aula acontecendo (do início ao fim do horário), o Início abre com um aviso no topo, acima de tudo. É só um aviso: não tem botão de uso.
   - **Coordenação e administrador** (quem cuida dos laboratórios e espaços): **todas as aulas acontecendo agora**, uma linha por ambiente, com horário, ambiente, turma, aula, professor e quanto falta para terminar.
   - **Professor:** só as próprias aulas ("Sua aula agora").
   - O aviso leva a **Ver na Agenda** (o dia de hoje). Sem aula acontecendo, o Início fica como sempre, sem o aviso.
1. É a primeira página depois de entrar: o que importa **hoje**. Ordem: a saudação, **no celular** o cartão **"Sua próxima aula"** (a próxima reserva da pessoa que ainda não começou: quando, onde, turma e aula; tocar abre a reserva), o card **Hoje**, "Confirme o uso", os números e as **próximas 5 reservas**, com o link **Ver todas as reservas**. Não há card "Como reservar": quem entra pela primeira vez vê o passeio de boas-vindas (tutorial), que explica o mesmo.
2. Os números (próximos 7 dias, este mês ou futuras, próxima aula) só aparecem quando a pessoa tem alguma reserva; sem nenhuma, seriam só zeros. Clicar num número abre a página Reservas já filtrada.
3. As próximas reservas começam no **próximo horário**: a aula que já está acontecendo não entra na lista (fica no aviso "Agora" e em "Próxima aula"; decidido em 08/12/2026). Vêm na mesma forma da página Reservas (cards ou lista), e dá para alterar, repetir ou cancelar ali mesmo. Sem nenhuma, a mensagem segue a regra da lista vazia (abaixo).
4. A busca, os filtros e as ações em lote ficam só na página Reservas.
5. **Tecnologia Educacional e administrador** (quem atende os chamados; 07/12/2026): logo depois da saudação, antes do card Hoje, um **carrossel** com dois cartões:
   - **Precisa de atenção**, só com os números de agora: **chamados em aberto** (e quantos estão sem ninguém), quantos **impedem a aula**, quantos estão **atrasados** (prazo vencido) e quantas **reservas esperam aprovação**; cada número leva ao Painel de controle (as reservas, à página Reservas para aprovação). Sem nenhum chamado em aberto nem reserva para aprovação, **o cartão não aparece** (14/12/2026; antes dizia "Tudo em dia"): o carrossel fica só com as aulas de agora e os números das reservas, e some se não houver nada. A lista dos chamados fica no Painel;
   - **Aulas acontecendo agora** (o mesmo aviso do item 0), que para a equipe sai do topo e entra no carrossel; no celular, ali, a lista das aulas aparece. Sem aula acontecendo, o carrossel tem só o "Precisa de atenção" e não mostra os controles;
   - **Reservas** (08/12/2026): os números que para os outros ficam na faixa abaixo do card Hoje (próximos 7 dias, futuras ou este mês, próxima aula), no mesmo visual do "Precisa de atenção"; aparece quando há reserva, como a faixa;
   - o carrossel desliza com o dedo; as bolinhas (sobre a borda de baixo do cartão, sem ocupar linha; com o teclado, ← e →) trocam o cartão — sem setas laterais (08/12/2026); troca sozinho a cada 8 segundos, parando enquanto o mouse, o dedo ou o foco do teclado estão nele. Para quem pede menos movimento no sistema, não troca sozinho;
   - o botão **Registrar atendimento**: no computador, no topo da página, ao lado do "Nova reserva"; no celular, logo abaixo do carrossel. O Painel fica no menu do topo e o relatório, em Relatórios (sem atalho no Início);
   - A coordenação (que só vê os chamados) e os professores não veem o carrossel nem o botão; para eles, o aviso de aula agora continua no topo. O cartão substitui o aviso que mandava a equipe ao Painel de controle.

### Página Reservas (endereço `/reservas/`)

1. Só as reservas: a busca, os filtros rápidos, "Mais filtros", a lista completa (com "Carregar mais"), a troca **Cards / Lista** e, para o administrador, as ações em lote. Tem também "+ Nova reserva" e o menu de três pontos (exportar, repetir).
   - **Sem "Meus / Todos"** (11/12/2026): o seletor saiu do Início, de Reservas, da Agenda (Semana e Mês), do Histórico e dos Relatórios. A coordenação e o administrador veem sempre as reservas de todos; o professor, as dele. O endereço com `?todos=0` ainda mostra só as próprias (é o que usa o link "Ver todas" das aulas para confirmar o uso).
2. A busca só aparece para quem já tem alguma reserva (futura ou passada) ou está buscando. Ao digitar, aparecem logo embaixo da caixa até 8 sugestões (turmas e ambientes, as que começam com o texto primeiro); setas e Enter escolhem, Esc fecha, e escolher já filtra a lista.
3. O título da lista diz de quem são: "Minhas próximas reservas" ou "Próximas reservas da escola"; com filtro, "Resultados" (inclui as que já passaram).
4. A troca **Cards / Lista** só aparece quando há reservas na lista; a escolha vale também para as próximas reservas do Início.
5. **Lista vazia:** a mensagem acompanha o que está sendo visto: com filtro, "Nada corresponde aos filtros" e o botão **Limpar filtros**; vendo as da escola (coordenação e administrador), "Nenhuma reserva futura na escola"; vendo as próprias, "Você não tem reservas futuras". Em vez de repetir o "+ Nova reserva" do topo, oferece **Ver horários livres na Agenda**.
6. "Repetir" num card abre a nova reserva na própria página em que a pessoa está.

### Card Hoje e páginas Início e Reservas no celular

1. No computador, o horário do card Hoje que é o "Próximo livre" do topo ganha um contorno, para achar de relance.
2. No celular (tela de até 640 px):
   - o card Hoje fica compacto: o nome do ambiente numa linha e os horários logo abaixo, sem caixa em volta;
   - o título mostra o turno atual ("Hoje · Matutino") e o botão "Ver todos os turnos" fica na mesma linha;
   - o "Próximo livre" sai do topo do card; o primeiro horário livre de cada ambiente ganha a palavra "próximo";
   - os horários têm pelo menos 40 px de altura, para o dedo;
   - o botão "+ Nova reserva" do topo some, porque o "+" da barra de baixo faz o mesmo;
   - a troca Cards / Lista só aparece para quem está na Lista (para poder voltar aos Cards);
   - o rodapé fica menor;
   - na página Reservas, a busca some quando a lista está vazia e não há filtro (com reservas só no passado, ela ocupava a tela à toa; as antigas ficam no Histórico).

3. Menu do topo: **Início**, **Reservas** e Agenda; para a coordenação e o administrador, também **Relatórios** (o Calendário está dentro da Agenda; o **Histórico**, dentro de Relatórios). Para o professor, Relatórios fica no menu com o nome dele, logo abaixo do nome (que leva a **Meu perfil**). Barra de baixo do celular, para todos: Início, Reservas, o "+" da nova reserva, Agenda e Relatórios; no celular não há o botão ☰.

### Página Histórico (filtro)

0. O Histórico fica **dentro de Relatórios**: a página Relatórios tem as abas **Visão geral** e **Histórico** (o endereço `/historico/` continua o mesmo). A explicação de cada aba fica no **"?"** ao lado do título (passar o mouse ou tocar), não mais numa linha abaixo das abas.
0.1. **Trocar de mês** (Visão geral, 11/12/2026): na linha dos botões Exportar, à direita, logo acima do filtro, **‹ Dezembro de 2026 ›**. Clicar no nome do mês preenche De e Até com o mês inteiro; as setas vão para o mês anterior e o seguinte. O mês de referência é o do "De" escolhido (sem ele, o mês atual), e fica destacado quando o filtro é exatamente aquele mês. Ambiente, segmento e turma escolhidos continuam valendo.
0.2. **Filtro em uma linha** (11/12/2026): De, Até, Ambiente, Segmento, Turma e os botões **lupa** (aplicar o filtro) e **✕** (limpar) ficam numa linha só em telas a partir de 1250 px (as datas, estreitas; Ambiente e Segmento, mais largos, para "Laboratório de Informática" e "Ensino Fundamental 2" caberem inteiros). Em tela mais estreita, o filtro quebra em duas linhas. As opções vazias dizem só "Todos" / "Todas" (o nome do campo já está em cima).

1. Ficam sempre à vista: a busca (turma, aula, professor ou ambiente) e os **filtros rápidos**: "Últimos 7 dias", "Este mês", "Mês passado", "Sem resposta" e "Não usei". Clicar de novo num filtro rápido ligado o desliga.
2. Os outros (De / Até, Ambiente, Turno, Segmento, Uso e, para quem vê todos, Professor) ficam recolhidos em **Mais filtros**, que mostra quantos estão ligados ("Mais filtros (2)") e abre sozinho quando algum está.
3. Acima da lista, **"Filtrando por:"** mostra cada filtro ligado ("Ambiente: Anfiteatro", "01/11 a 25/11", "Busca: robótica"...) com um × para tirar só aquele.
4. O título da lista diz quantas reservas sobraram do total ("12 de 47 reservas").
5. As datas vão até hoje (o Histórico só tem o que já aconteceu). Se "De" for depois de "Até", as duas são trocadas.
6. Tudo acompanha a busca automática: os filtros rápidos, o "Filtrando por" e a contagem mudam enquanto se digita ou escolhe.

### Prazo para reservar (pedido de reserva)

Decidido em 04/12/2026, junto com a retirada da lista de espera ("Avise-me se liberar").

1. **Manhã: o professor reserva com um horário de antecedência, dentro do turno.** Um horário da manhã pode ser reservado sozinho até **5 minutos depois de o horário anterior começar**. Exemplo, com aulas às 07:00, 07:50 e 08:40: a aula das 07:50 até as 07:05; a das 08:40 até as 07:55. A **primeira aula da manhã** (07:00, sem horário antes) pode ser reservada sozinha até as **18:00 da véspera**. O turno da noite, quando ligado, segue a mesma conta (a primeira da noite, até 5 minutos depois de começar a última da tarde).
2. **Tarde: todas as aulas até as 09:30 do mesmo dia** (o fim da 3ª aula da manhã, antes do intervalo). Exemplo: a aula das 13:00 e a das 17:30 podem ser reservadas sozinhas até as 09:30 daquele dia; de outro dia, a qualquer hora antes (decidido em 04/12/2026).
3. **Depois do prazo, a reserva vira um pedido:** ela é gravada como **aguardando aprovação** (o horário fica preso para o professor) e a equipe de **Tecnologia Educacional** recebe um e-mail (com o grupo vazio, os administradores) e o push do Painel. O professor vê a mensagem "Pedido enviado" e a etiqueta **Aguardando aprovação** na reserva.
4. **Quem aprova:** a Tecnologia Educacional ou o administrador, na página **Reservas para aprovação** (botão no **Painel de controle**, que mostra também um card com quantas esperam; o número do botão **Painel** do menu as soma aos chamados em aberto, o som do Painel toca quando chega uma e o sino de Avisos mostra quantas — tudo isso só para quem responde) ou **direto na Agenda**, na grade e na clássica: a célula do pedido tem Recusar e Aprovar, e "Mostrar na agenda" (na página) abre o dia e o ambiente com o pedido em destaque: **Aprovar** (vira uma reserva normal) ou **Recusar** (com o motivo, opcional; a reserva sai e o horário fica livre). Nos dois casos o professor recebe um e-mail, e fica no histórico (Alterações de reservas).
5. **Sem resposta até o fim da aula,** o pedido sai sozinho e o professor é avisado.
6. Vale para criar, para mudar uma reserva de dia, horário ou ambiente e para "Repetir a semana". **Coordenação e administrador não passam pelo prazo** (nem quando o administrador reserva em nome de um professor).
7. Continua valendo a regra de sempre: um horário que já começou não aceita reserva ⚙ (item 2.2). O pedido existe entre o fim do prazo e o começo da aula.
8. Pedido não aprovado não entra no "Confirme o uso".

### Observação da reserva

1. Ao reservar (e ao editar), o professor pode escrever uma **observação** de até 300 caracteres com o que vai precisar: projetor, um programa instalado, fones, notebooks carregados. Não é obrigatória.
2. Quem vê a observação: o dono da reserva, a coordenação e o administrador. Para os outros professores a reserva continua aparecendo só como "Reservado".
3. A observação aparece no cartão e na lista das páginas Início e Reservas, na Agenda, na janela da reserva, no lembrete da véspera, no arquivo de calendário e na planilha (CSV).
4. Na página Reservas, a coordenação e o administrador têm o filtro **Com observação**, para ver o que precisa ser preparado (por exemplo, "Hoje" + "Com observação").
5. "Repetir", "Repetir a semana", as séries e o "Desfazer" levam a observação junto. Mudar a observação fica em Alterações de reservas.

### Usei / Não usei

0. **Nas telas, os botões se chamam "Fazer check-in" e "Não utilizado"** (decidido em 01/12/2026). Respondida, a aula mostra "Check-in feito" ou "Não utilizado"; na Agenda clássica, o bloco vermelho diz "Não utilizado". Aqui e no código continua "Usei / Não usei" (USOU / NAO_USOU).

1. Depois que a aula começa, o dono da reserva pode marcar **Usei** ou **Não usei**. A coordenação e o administrador podem marcar por qualquer professor.
2. Na página Início aparece o card **Confirme o uso** com as aulas dos últimos 14 dias ainda sem resposta: as **3 mais recentes**, quantas são ao todo (ao lado do título e em **Ver todas (N)**) e, com mais de uma, o botão **Fazer check-in em todas** (as que já terminaram). O Histórico mostra a coluna **Uso** e o filtro "Sem resposta".
   - O título da aba **não** leva o número de pendências, e o **sininho** conta cada assunto uma vez (as aulas para confirmar são um item só: "7 aulas para confirmar o uso").
3. Dá para trocar a resposta depois. Marcar não muda nada na reserva: serve para saber o uso de verdade.
4. Em Relatórios (bloco **Aulas que aconteceram**) aparecem as reservas usadas, as não usadas e as sem resposta, e a taxa de uso (usadas ÷ respondidas), também dita em linguagem simples: "de cada 10 respondidas, 7 tiveram check-in".
5. **Obrigatório ao entrar:** quem entra no sistema e tem aulas suas **já terminadas** nos últimos 14 dias sem resposta vê o card **Confirme o uso** por cima da página, no meio da tela. O card não fecha (sem X, Esc ou clique fora) até todas serem respondidas; cada resposta some da lista na hora. Há o botão "Marcar todas como Usei". Enquanto o card está aberto, dá para ver as páginas, mas nada mais é salvo (reservar, excluir etc. esperam as respostas). A escolha das turmas do primeiro acesso (Contas e acesso, item 14) vem antes: o professor salva as turmas e o card aparece em seguida.
6. Vale uma vez por login: uma aula que termina enquanto a pessoa está no sistema não bloqueia nada (aparece no card e fica para o próximo login). O modo "Ver como" do administrador não é bloqueado.
7. Dá para desligar em **Configurações → Regras** ("Pedir a confirmação de uso ao entrar"). Enquanto a tela nunca foi salva, vale o `.env` (`CONFIRMAR_USO_NO_LOGIN`).
8. Em **Relatórios**, a coordenação e o administrador veem a tabela **Não usadas por professor**: para cada professor, as aulas que já terminaram no filtro, quantas foram usadas, não usadas e sem resposta, em ordem de mais não usadas.

### QR code na porta

1. Em **Configurações → Ambientes** (a lista dos ambientes; o botão **+ Novo ambiente**, no topo, e o **Editar** de cada linha abrem o formulário num card por cima da página), cada ambiente tem o botão **Placa com QR**: uma página para imprimir com o nome do ambiente e um QR code.
   - **Placa estilizada** (11/12/2026), no modelo das placas da escola: A4 em pé, uma por folha, sem margens. Tudo em **azul** (o azul do modelo), em todas as placas. Faixa no alto, azul lisa (sem degradê), com o rótulo "AMBIENTE" e o **nome do ambiente** em letra grande e maiúscula (ocupa o lugar da antiga pergunta e libera espaço para o QR); moldura fina azul em volta, com a **logo do FESFX embaixo**, no meio da linha, no mesmo azul; ícone do ambiente (computador para laboratório, palco para anfiteatro, lâmpada para sala; agenda para os outros) e o título "**AGENDE ONLINE**" entre dois traços (sem a capacidade); uma pílula azul-clara com um celular e "Consulte pelo **QR CODE**", com uma setinha apontando para o QR; o QR grande, em azul, com borda arredondada e cantos destacados; sem os passos numerados e sem rodapé.
   - **Placas com QR** (botão acima da tabela) imprime as placas de todos os ambientes ativos de uma vez, uma por folha.
2. Quem escaneia (endereço curto `/a/CODIGO/`) abre os **horários daquele ambiente**:
   - sem login, a página **Horários dos ambientes** (sem login), já no ambiente da porta: dá para ver o que está livre sem entrar, e "Reservar" pede o login;
   - com login, a **Agenda do dia** daquele ambiente, onde já dá para reservar;
   - se a página sem login estiver desligada em Configurações, o sistema pede para entrar e depois volta para o endereço da porta.
   - Na página sem login aberta pela porta, **Entrar** também volta para o endereço da porta (para o check abaixo).
3. **Check de uso pela porta:** quem escaneia com login e tem uma reserva **sua** naquele ambiente **acontecendo agora** (a aula já começou e ainda não acabou) vê a página **"Sua aula agora"**, com a reserva e o botão **Estou aqui (Usei)**. Um toque marca a reserva como **Usei**, o mesmo "Usei" do Início e do card "Confirme o uso".
   - O check não é feito sozinho ao abrir a página: precisa do toque (um link aberto por engano não marca nada).
   - Já marcada, a página mostra "Uso confirmado às HH:MM". Se estava "Não usei", o botão troca para Usei.
   - Faltando até **15 minutos** para a aula começar, a página mostra a reserva e avisa que o check abre quando a aula começar.
   - Fora disso (sem reserva sua ali agora), a porta continua abrindo a Agenda do ambiente.
   - Vale só para as reservas da própria pessoa; a coordenação, com a conta dela, também só faz o check das dela.
4. O endereço usa o `SITE_URL` do `.env`; sem ele, o endereço com que a página foi aberta. Imprima a placa a partir do site publicado, não do computador local.

### Ligar os computadores antes da aula

Retirado em 04/12/2026: a lista de computadores de cada ambiente, a opção em Configurações, o programa `scripts/ligar_computadores.py` e a chave `WOL_CHAVE`.

### Lembretes e calendário

1. Na véspera, cada professor recebe por e-mail as reservas do próximo dia de aula, com um arquivo de calendário (.ics) anexo. Liga e desliga em **Configurações**; depende da tarefa diária no servidor.
2. Cada reserva tem o botão **Calendário**, que baixa o arquivo para o Google Agenda, Outlook ou celular. As reservas feitas pelo administrador em nome de alguém já levam o arquivo no e-mail.
3. **Resumo da semana** ⚙: no domingo, a tarefa diária manda a cada professor as reservas dele da semana que começa (segunda a sábado), com o arquivo de calendário. Quem não tem reservas na semana não recebe nada. Quem desligou o lembrete em **Meu perfil** também não recebe o resumo.

### Repetir a semana passada

1. Nas páginas **Início** e **Reservas**, o menu de três pontos tem **Repetir a semana passada**, que mostra as reservas da própria pessoa na semana anterior (segunda a sábado), cada uma levada para o mesmo dia e horário desta semana.
2. Antes de criar, cada linha diz se pode ser repetida. Não pode quando o horário já está reservado, o dia ou o ambiente está fechado, o horário já passou, passa do limite de dias à frente, ou a turma está desativada ou é de outro ano letivo.
3. As que podem vêm marcadas; a pessoa desmarca o que não quer e confirma. Se outra pessoa reservar um horário nesse meio-tempo, só aquela reserva fica de fora, e a tela avisa.
4. A coordenação e o administrador repetem só as próprias reservas, como os professores.

### Aparência e acessibilidade

1. Em todas as páginas (depois de entrar), um **botão redondo de acessibilidade** fica fixo no **canto inferior direito**. No celular (16/12/2026), ele fica **no topo**, entre o sino e o ícone do usuário, e a Aparência abre logo abaixo: no canto, ele ficava por cima de botões e links.
2. O botão abre a **Aparência**: modo escuro, alto contraste, modo compacto e tamanho da letra. Fecha com outro clique, com Esc ou clicando fora. A escolha fica guardada neste navegador.
3. A Aparência saiu do menu do usuário e de **Meu perfil** (onde era o cartão "Leitura"): fica só no botão de acessibilidade. O botão não aparece na folha impressa.

### Ocupação (Relatórios)

1. A coordenação e o administrador veem, em **Relatórios**, a parte dos horários de aula que foi reservada em cada ambiente e turno.
2. A conta usa todas as reservas do período (o filtro De/Até; sem filtro, o mês atual). Ficam de fora os dias sem aula e os dias em que o ambiente esteve bloqueado.
3. **Gráficos** (08/12/2026): logo abaixo dos números do topo, uma seção só de gráficos das reservas do filtro: **ao longo do tempo** (por dia em períodos de até 45 dias; mais que isso, por mês, os últimos 24 meses; sem filtro, da primeira à última reserva), **uso das aulas que aconteceram** (check-in, não utilizadas, sem resposta), **por turno**, **por horário de aula** (cada barra com a cor do turno), **por ambiente**, **por segmento**, **por dia da semana** e **por turma** (as 12 com mais reservas). Cada gráfico tem **Download** (PNG com o título e o período). Para o professor, os mesmos gráficos com as reservas dele.
4. **Mapa de uso:** uma tabela com os horários nas linhas e os dias da semana nas colunas, com a parte reservada de cada um (somando os ambientes, ou só o ambiente do filtro). A cor fica mais forte quanto mais cheio. Embaixo, a lista dos horários que **não tiveram nenhuma reserva** no período.

### Resumo do mês (Relatórios)

1. A coordenação e o administrador veem, em **Relatórios → Resumo do mês** (09/12/2026), os números do mês para a direção, cada um com a diferença para o mês anterior ("8 a mais que em novembro"):
   - **Reservas:** aulas reservadas, professores que usaram, turmas atendidas;
   - **Uso das aulas:** parte das aulas respondidas que teve check-in, quantas com check-in, não utilizadas e sem resposta (só das aulas que já começaram);
   - **Chamados das salas:** quantos, resolvidos e em aberto, a parte resolvida dentro do prazo e o tempo médio para assumir e para resolver;
   - **Ocupação dos ambientes** (a mesma conta de "Ocupação") e **Destaques** em frases curtas (o ambiente mais disputado, o equipamento com mais chamados...).
2. Dá para escolher um dos últimos 12 meses; o mês em andamento conta até hoje. **Imprimir ou salvar PDF** usa a janela de impressão do navegador.

### Privacidade (LGPD)

1. A página **Privacidade e uso dos dados** (`/privacidade/`, sem login; 09/12/2026) explica quem cuida dos dados (a Fundação), o que o sistema guarda, quem vê o quê, por quanto tempo, os direitos de cada pessoa (ver, corrigir, saber e pedir a exclusão, falando com a coordenação ou a Tecnologia Educacional) e as medidas de segurança. Os números (dias do registro de segurança, cópias de backup, horas da sessão) vêm da configuração.
2. O link aparece na página de entrar, ao criar a conta, no rodapé do sistema e na página pública de horários. A página abre também para quem ainda precisa escolher as turmas ou confirmar o uso.

### Chamados das salas de aula

1. As **salas de aula** (Sala 1, Sala 2...) são um cadastro à parte, em **Configurações → Salas de aula**, só para os chamados: não aparecem nas reservas, na Agenda nem nos Relatórios. O administrador cria (uma ou várias de uma vez, um nome por linha), renomeia, desativa e reativa.
2. Cada sala tem um **QR próprio** (botão **QR da sala**). **Imprimir todas as placas** gera uma folha com o QR de todas as salas ativas. O endereço do QR (`/s/CODIGO/`) já leva a sala: quem escaneia não escolhe a sala.
3. O formulário abre **sem login** e pede:
   - **professor**: o nome, obrigatório (com login, já vem o nome da conta, e dá para mudar);
   - **equipamento** (tipo do problema): Cabo HDMI, Notebook, Projetor, Internet, Lousa Digital (os mais usados, primeiro), Amplificador de Áudio, Interface de áudio, Extensor USB, Webcam, Programas ou Outro, cada um com um ícone. Os tipos da primeira lista (Computador, Som, Ar-condicionado, Mobília) saíram do formulário; os chamados antigos continuam com o nome deles, e o filtro do Painel mostra esses tipos enquanto houver chamado com eles;
   - **o que aconteceu**: obrigatório, até 1.000 letras;
   - **"O problema impede a aula?"**: escolha obrigatória entre **"Sim, a aula parou"** e **"Não, dá para continuar"** (antes era uma caixinha fácil de esquecer; é ela que define a urgência e o prazo).
4. Se a sala já tem chamado aberto, o formulário avisa o tipo (ex.: "1 chamado aberto: Projetor/TV"), sem mostrar quem abriu nem o texto.
5. Ao enviar, a tela mostra "Chamado nº 123 aberto para a Sala 5", e a equipe de **Tecnologia Educacional** recebe um e-mail (com o grupo vazio, os administradores).
6. **Contra abuso:**
   - até **20 chamados por hora** e **60 por dia** da mesma rede (a escola toda sai pelo mesmo endereço de internet, por isso o limite é alto);
   - um campo escondido barra robôs;
   - o administrador pode excluir um chamado e bloquear a rede de onde ele veio.
   O endereço da rede é guardado embaralhado, nunca o número em si. Exclusões e bloqueios vão para o registro de segurança.
7. Sala desativada: o QR mostra "Esta sala não recebe chamados no momento". Um QR que não existe mais (por exemplo, de uma placa substituída) mostra "QR não reconhecido".
8. Renomear a sala não muda o QR: as placas coladas continuam valendo. **Gerar novo QR** faz a placa antiga parar de funcionar (para quando for preciso trocar a placa).
9. **Situações:** **Aberto** → **Em atendimento** (alguém da equipe assumiu) → **Resolvido** (com a **solução**, obrigatória) ou **Fechado sem resolver** (com o motivo, obrigatório; ex.: "repetido do nº 120"). Um chamado resolvido ou fechado pode ser reaberto. Cada mudança fica no histórico do chamado, com quem fez e quando.
10. **Tipo de incidente** (decidido em 04/12/2026): a classificação da equipe, **Usuário**, **Técnico** ou **Manutenção**, separada do equipamento (o "Tipo de problema", que continua). **Só o administrador** classifica, **depois que o chamado é aberto**: na ficha do chamado, um clique em Usuário, Técnico ou Manutenção grava (dá para trocar, em qualquer situação, também depois de resolvido). Ninguém escolhe ao abrir, e resolver não pede o tipo. A equipe de Tecnologia Educacional e a coordenação não veem o campo. A mudança vai para o histórico, e só o administrador tem o filtro "Incidente" no Painel de controle.
11. **Tipo de problema (equipamento):** o professor escolhe ao abrir; **o administrador pode trocar** na ficha do chamado (lista "Tipo" + Trocar), em qualquer situação. A troca vai para o histórico ("Tipo de problema: Projetor → Cabo HDMI."). A equipe e a coordenação só veem.
12. **"O que aconteceu" é opcional** (decidido em 04/12/2026): o professor escolhe o tipo de problema e, se quiser, conta o que aconteceu. Sem texto, o e-mail da equipe não leva esse bloco e a ficha mostra "não informado".
13. **Registrar atendimento presencial** (decidido em 04/12/2026, a partir da planilha antiga de suporte): no Painel de controle, a equipe (Tecnologia Educacional e administrador) lança um atendimento que já foi feito: quando foi (até 60 dias antes, nunca no futuro), sala, professor, equipamento, o que aconteceu (opcional) e a solução; o administrador escolhe também o tipo de incidente. O chamado nasce **resolvido**, com quem registrou como responsável, no horário informado (os prazos contam como cumpridos), sem e-mail nem push. "Registrar e lançar outro" volta para o formulário em branco.
   - Melhorias de 07/12/2026, comparando com o formulário do AppSheet que a equipe usa hoje: o segmento sai da sala e a equipe é quem está logado (não são campos).
   - **Sugestões por equipamento:** abaixo de "Problema" e de "Solução" aparecem as frases comuns do equipamento escolhido (ex.: Projetor → "Não liga", "Sem imagem"; "Liguei pelo controle"). Um toque acrescenta a frase no campo; dá para tocar em mais de uma e escrever junto. "Orientei o professor" e "Encaminhei para a manutenção" valem para todos. A lista fica em `agendamentos/sugestoes_chamados.py`.
   - **Professor com sugestões:** ao digitar, o campo sugere os professores com conta ativa e os nomes já usados em chamados do último ano, sem repetir; um nome novo continua valendo.
   - **Pelo QR da sala:** quem é da equipe e está logado vê, no formulário do QR, "Registrar atendimento nesta sala →", que abre o registrar com a sala escolhida.
   - "Registrar e lançar outro" volta com a **mesma data e hora** (para lançar vários do mesmo período).
   - **Tela mais rápida (07/12/2026):** os campos vêm na ordem do atendimento (sala e professor, quando, equipamento, problema e solução). O **equipamento** se escolhe em botões com ícone, como no formulário do QR (sem equipamento escolhido, o formulário pede "Escolha o equipamento"; as sugestões aparecem depois da escolha). Ao lado de "Quando foi", os atalhos **Agora**, **Há 15 min**, **Há 30 min** e **Há 1 h**. Ao lado do formulário (embaixo no celular), **"Você resolveu hoje"**: os chamados que a pessoa concluiu hoje (lançados ali ou vindos do QR), os 10 mais recentes, com hora, sala, equipamento e professor; com mais de 10, "Ver todos no Painel".
   - **Por turma (10/12/2026):** no lugar da sala, a equipe escolhe a **turma**; a lista mostra, em cinza ao lado de cada turma, a sala dela, e o chamado vai para essa sala. Ao lado, na mesma linha, o **Segmento** filtra as turmas ("Todos" mostra todas). A lista tem só as turmas ativas do ano letivo atual. Turma sem sala cadastrada aparece com "sem sala" e, ao ser escolhida, abre o campo **Sala** para escolher à parte. Se não houver nenhuma turma no ano, fica o campo Sala como antes. Pelo QR da sala, o registrar continua abrindo com a sala escolhida.
   - **Nome da sala por segmento (10/12/2026):** cada prédio tem a sua numeração, então o mesmo nome pode existir em segmentos diferentes ("Sala 5" do EF I e "Sala 5" do EF II); só não pode repetir dentro do mesmo segmento. Na tela de salas, nas placas e no QR aparece só o nome; nas listas, relatórios, e-mails e notificações, o nome vai com o segmento ("Sala 5 · EF I").
   - **Gráficos por segmento:** em Relatórios → Chamados das salas, cada segmento tem o seu gráfico de salas (as 10 com mais chamados em cada um), porque as salas de segmentos diferentes são de prédios diferentes.
   - **Turma no chamado (10/12/2026):** o chamado guarda a turma. No Registrar atendimento, é a turma escolhida. Pelo QR da sala, se a sala tem uma turma só (ativa, no ano letivo do chamado), é essa; com mais de uma (manhã e tarde) ou nenhuma, fica sem turma. No relatório de chamados (página, planilha e PDF) e na ficha do chamado aparece a coluna **Turma**: a gravada ou, sem ela, as turmas da sala naquele ano separadas por " / ". Os chamados antigos ficam sem turma gravada.
   - **Sala da turma:** em Turmas e segmentos, cada turma tem o campo **Sala** (opcional), uma das salas de aula ativas. Vale só para o ano letivo daquela turma; ao copiar as turmas para o ano seguinte, a sala vai junto. Várias turmas podem ficar na mesma sala (manhã e tarde).
   - No relatório de chamados, **"Problemas que mais se repetem"**: o mesmo problema no mesmo equipamento, 2 vezes ou mais (ignora maiúsculas, espaços e o ponto final), os 10 primeiros; também no PDF.
14. **Relatório por tipo de incidente** (Relatórios → Chamados das salas, só o administrador): como a aba TOTAIS da planilha antiga, o tipo de incidente (Usuário, Técnico, Manutenção e "Sem classificar") por segmento da sala e por atendente (o responsável), com os totais, no período escolhido.
10. Quem abriu com login vê os próprios chamados em **Meus chamados** (menu com o nome da pessoa) e recebe um e-mail quando o chamado é resolvido ou fechado. Sem login, o nome digitado aparece com "(sem login)", porque ninguém conferiu.
11. **Quem vê o quê:** a equipe de Tecnologia Educacional e o administrador veem e atendem todos os chamados; a coordenação vê todos, sem atender. Eles acompanham pelo **Painel de controle** (botão azul **"Painel"** no canto direito do menu, com o número de chamados em aberto): no topo, quantos estão abertos, em atendimento, impedindo a aula e resolvidos hoje; embaixo, a lista com filtros. O painel se **atualiza sozinho a cada 20 segundos**, sem recarregar a página; um chamado novo aparece destacado, com o aviso "Chegou 1 chamado novo", o número no título da aba e no botão azul. Com **Ativar som e notificação** (botão no painel; escolha guardada em cada computador), cada chamado novo toca um bipe e mostra uma notificação do computador com o número, a sala e o tipo, **em qualquer página do sistema** e mesmo com a aba em segundo plano. O navegador pede licença para notificar na primeira vez; sem ela, fica só o som, que volta no primeiro clique depois de abrir uma página. Ter várias abas abertas ou trocar de página não repete o aviso do mesmo chamado. O número do botão azul também se atualiza sozinho em todas as páginas. Sem essa opção, com a aba escondida o painel espera e atualiza ao voltar; o professor vê só os que abriu com login. Só o administrador exclui (para brincadeira ou spam): o botão abre uma janela que pede o **motivo**, obrigatório, guardado no registro de segurança junto com a exclusão.
12. Um chamado não muda nenhuma reserva nem fecha nenhum ambiente.

### Prazos dos chamados (SLA)

1. Cada chamado tem dois prazos, calculados quando ele é aberto:
   - **assumir**: alguém da equipe precisa assumir o chamado (ou colocá-lo em "Aguardando");
   - **resolver**: o chamado precisa ser resolvido.
2. Os prazos contam **só o horário escolar**: do primeiro ao último horário de aula de cada turno, nos dias em que a escola abre (sem domingos, dias fechados de Configurações e Dias sem aula da escola toda). Um chamado aberto à noite ou no feriado começa a contar no próximo turno.
3. Prazos padrão (ajustáveis em **Configurações → Regras → Prazos dos chamados**):

   | | Assumir em | Resolver |
   |---|---|---|
   | **Impede a aula** | 15 minutos de aula | até o fim do turno (aberto a menos de 30 minutos do fim, até o fim do turno seguinte) |
   | **Demais** | 2 horas de aula | até o fim do 3º dia de aula seguinte |

4. **Aguardando** (ex.: esperando peça, esperando a sala ficar livre): a equipe põe o chamado em espera com o motivo, que é obrigatório. Enquanto aguarda, o relógio **para**; ao **retomar**, os prazos andam o tempo de aula que ficou parado. Pôr em espera conta como assumir. Do "Aguardando" dá para retomar, resolver ou fechar.
5. **Reaberto**, o chamado ganha um novo prazo para resolver, contado a partir da reabertura.
6. **Atrasado**: em aberto, fora do "Aguardando", com o prazo de assumir vencido sem ninguém ter assumido, ou com o prazo de resolver vencido.
7. No **Painel de controle**:
   - cada chamado mostra o próximo prazo: "Assumir até 07:15", "Resolver até qui 03/12 17:30", em laranja quando falta menos de 30 minutos, em vermelho "Atrasado há 12 minutos", ou "Pausado";
   - o resumo do topo ganha os cards **Aguardando** e **Atrasados**;
   - em aberto, a lista vem pelo **prazo que vence primeiro** (os pausados no fim).
   - **Melhorias de 11/12/2026:**
     - **Filtro sozinho:** trocar Mostrar, Sala, Segmento, Tipo ou Incidente já filtra, sem botão (a lupa só aparece sem JavaScript). Com algum filtro diferente do padrão ("Em aberto", sem mais nada), aparece o **✕**, que volta ao padrão. O endereço guarda o filtro.
     - **Números que filtram:** clicar em Abertos, Em atendimento, Aguardando, Atrasados, Impedem a aula ou Resolvidos hoje mostra só aqueles chamados (o número clicado fica marcado; "Ver todos em aberto" volta). Número zero fica apagado; Atrasados e Impedem a aula acima de zero ficam em vermelho; Resolvidos hoje, em verde.
     - **Ordem por urgência:** em aberto, o que **impede a aula vem sempre primeiro**; depois, o prazo que vence primeiro (os atrasados ficam no alto). A linha ganha uma faixa à esquerda: vermelha (impede a aula ou atrasado) ou laranja (prazo perto). Embaixo do horário de abertura, há quanto tempo o chamado espera ("há 25 min").
     - **Assumir e Resolver na linha** (equipe de Tecnologia Educacional e administrador; a coordenação não vê os botões): Assumir grava na hora; Resolver abre um campo "O que foi feito?" na própria linha (Enter grava, Esc ou ✕ desiste). A lista não se atualiza enquanto o campo está aberto. **Ctrl+Z** desfaz a última ação feita na página: o "Assumir" devolve o chamado para a fila (sem responsável; só quem assumiu pode devolver) e o "Resolver" reabre o chamado. Os avisos e o histórico são os de sempre.
     - **Fila vazia:** "✓ Tudo em dia: nenhum chamado em aberto.", quando chegou o último chamado (com o link) e o atalho **+ Registrar atendimento**.
     - **Resolvidos hoje:** embaixo da lista em aberto, os 10 últimos resolvidos hoje por toda a equipe (hora, número, sala, equipamento e quem resolveu); com mais, "Ver todos".
     - Com os avisos ligados, o botão fica discreto ("🔔 Avisos ligados", sem cor de destaque).
8. **Aviso de atraso:** com "Ativar som e notificação" ligado, quando um chamado passa a estar atrasado chega o bipe e a notificação "Chamado atrasado", em qualquer página e uma vez por chamado.
   - A equipe de Tecnologia Educacional (ou, com o grupo vazio, os administradores) também recebe um **e-mail** quando um chamado passa do prazo (vários juntos num e-mail só), **uma vez por prazo vencido**: se o prazo mudar (pausa, reabertura) e vencer de novo, avisa de novo. A verificação roda de hora em hora (tarefa agendada) e, com alguém da equipe com o sistema aberto, a cada 2 minutos.
   - **Push (com o sistema fechado):** com as chaves no `.env`, "Ativar som e notificação" também inscreve o aparelho; chamado novo e chamado atrasado chegam como notificação do celular ou do computador mesmo com o navegador fechado. Recebem a equipe, a coordenação e o administrador que ativaram no aparelho. A notificação traz só o número, a sala e o tipo, nunca o texto do professor.
9. **Relatórios → Chamados das salas** (equipe, coordenação e administrador), no período do filtro (sem filtro, o mês atual):
   - abertos, resolvidos e fechados sem resolver;
   - quantos foram **assumidos no prazo** e **resolvidos no prazo** (em número e porcentagem; os fechados sem resolver não entram na conta de resolver);
   - o **tempo médio** para assumir e para resolver, em tempo de aula;
   - os chamados **por sala** e **por tipo**, das salas com mais chamados para as com menos.
10. **Relatório de chamados** (Relatórios → aba **Chamados**, `/relatorios/chamados/`; equipe, coordenação e administrador): filtros de período (sem filtro, o mês atual; até um ano por vez), segmento, sala e equipamento; o tipo de incidente só para o administrador.
   - Resumo: abertos, resolvidos, assumidos e resolvidos no prazo, tempos médios e quantas salas tiveram chamado.
   - Gráficos: chamados por dia (por mês quando o período passa de 45 dias), por equipamento, pelas 10 salas com mais chamados, por segmento (com a cor de cada um), por situação, por atendente e, para o administrador, por tipo de incidente (com as tabelas por segmento e por atendente).
   - A lista dos chamados (os 100 mais recentes na tela), com o tempo do aberto ao concluído.
   - **Exportar planilha** (CSV, um chamado por linha: número, abertura, sala, segmento, equipamento, se impede a aula, professor, situação, responsável, quando foi assumido e concluído, tempo, o que aconteceu e o que foi feito; o tipo de incidente só para o administrador) e **Exportar PDF** (A4 deitado: resumo, totais por equipamento e por sala, tipo de incidente para o administrador e a lista), com os mesmos filtros da página.

## 9. Registro de tudo

0. Cada reserva tem um **número interno** (o do banco de dados), mostrado como **#245**. Clicar no número mostra o resumo e todo o histórico dela. O número continua no histórico depois que a reserva é excluída, e o "Desfazer" devolve a reserva com o mesmo número. O dono vê o histórico das próprias reservas; a coordenação e o administrador, de todas, inclusive das excluídas.

1. Cada reserva criada, alterada, passada para outro professor, excluída ou restaurada fica registrada, com quem fez, quando e o que mudou.
2. O registro continua mesmo depois que a reserva é excluída e não pode ser apagado pelo sistema.
3. A coordenação e o administrador veem tudo em **Alterações de reservas**; cada reserva mostra o próprio histórico na tela de edição.

---

## Para decidir

Perguntas que o sistema ainda não responde, ou responde de um jeito que talvez não seja o desejado. Cada uma traz como está hoje, as opções e uma recomendação. Anote a decisão na tabela do fim.

Nenhuma pergunta aberta no momento (as de 9 a 14 foram decididas em 13/11/2026).

## Decisões já tomadas

1. **Coordenação reserva?** A coordenação só criava reservas se também estivesse no grupo Professores. Ela deveria poder reservar sempre?
2. **Dia sem aula com reservas:** ao marcar um feriado num dia que já tem reservas, cancelar essas reservas e avisar os professores?
3. **Séries do administrador** podem passar dos 60 dias (por exemplo, uma aula semanal o semestre inteiro)?
4. **Limite por professor:** deve existir um máximo de horários por semana para cada professor em cada ambiente?
5. **Ambientes com aprovação:** algum ambiente deve exigir aprovação da coordenação antes de a reserva valer?
6. **Cancelamento em cima da hora:** deve haver um prazo mínimo para cancelar?
7. **Desfazer:** 10 minutos para desfazer uma exclusão é suficiente?
8. **Quem vê o quê:** professores devem continuar vendo só "Reservado" nas reservas dos colegas?
9. **Coordenação na grade da Agenda:** as reservas dos outros devem ser clicáveis para a coordenação, como já são na página Reservas?
10. **Coordenação no painel de administração (`/admin/`):** ela abria o painel, mas sem permissão para nada. Fechar?
11. **"Desfazer" e a lista de espera:** se a exclusão já ofereceu o horário a alguém da fila, o "Desfazer" deve passar por cima?
12. **Reserva mudada de lugar:** o horário antigo deve ir para a lista de espera, como acontece na exclusão?
13. **Dia sem aula marcado no passado:** as aulas que já aconteceram devem ser apagadas?
14. **Turmas do ano seguinte na nova reserva:** mostrar as turmas de todos os anos ou só as do ano da data?

| Pergunta | Decisão | Quem decidiu | Data |
|---|---|---|---|
| 1 | Sim, a coordenação reserva sempre (sem precisar estar em Professores) | Coordenação | 22/10/2026 |
| 2 | Cancelar as reservas do dia e avisar cada professor por e-mail | Coordenação | 22/10/2026 |
| 3 | Sim, mas no máximo até o fim do ano letivo (31/12) | Coordenação | 22/10/2026 |
| 4 | Não: sem limite por professor | Coordenação | 22/10/2026 |
| 5 | Nenhum ambiente exige aprovação (mudou em 04/12/2026: reserva do professor depois do prazo vira pedido, veja "Prazo para reservar") | Coordenação | 22/10/2026 |
| 6 | Sem prazo mínimo para cancelar | Coordenação | 22/10/2026 |
| 7 | Sim, 10 minutos | Coordenação | 22/10/2026 |
| 8 | Continuam vendo só "Reservado" | Coordenação | 22/10/2026 |
| 9 | Liberar o clique para alterar, sem o arrastar | Administrador | 13/11/2026 |
| 10 | Fechar o painel de administração para a coordenação | Administrador | 13/11/2026 |
| 11 | Manter: a lista de espera tem prioridade sobre o "Desfazer" (não vale mais: a lista de espera saiu em 04/12/2026) | Administrador | 13/11/2026 |
| 12 | Avisar a fila também quando o horário libera por mudança (não vale mais: a lista de espera saiu em 04/12/2026) | Administrador | 13/11/2026 |
| 13 | Manter: dia sem aula no passado não apaga o que aconteceu | Administrador | 13/11/2026 |
| 14 | Mostrar só as turmas do ano da data escolhida | Administrador | 13/11/2026 |
