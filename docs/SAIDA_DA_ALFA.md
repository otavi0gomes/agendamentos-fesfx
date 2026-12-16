# Saída da fase alfa

**Rascunho para decidir com a coordenação.** O sistema está em fase **alfa** desde o começo (versões `0.X.Y-alfa`): as telas mudam quase todo dia e cada pedido vira uma versão. Este plano leva o sistema para a fase **beta**: pronto para os professores usarem de verdade, com mudanças mais raras e previsíveis.

## Por que agora

- As funções principais estão completas: reservar (inclusive vários horários e em série), alterar, cancelar com Desfazer, lista de espera, confirmação de uso (Início, card obrigatório e QR da porta), Agenda (Dia, Semana, Mês, Clássica), Histórico, Relatórios, Modo TV e acessibilidade.
- Nos últimos dias quase todas as mudanças foram de **aparência e disposição**, não de regra: sinal de que o essencial está no lugar.
- Mudanças diárias confundem quem usa: o professor aprende uma tela e, no dia seguinte, ela está diferente.

## As quatro etapas

### 1. Pôr tudo em dia (1 dia)

- [x] Publicar a versão atual no PythonAnywhere, com **backup antes**. Desde a 0.80 há a migração 0038. *(01/12/2026: 0.86.2-alfa publicada; backup em `~/backups/backup-antes-0.86.sqlite3`; migração 0038 aplicada.)*
- [x] Enviar ao GitHub as versões que ficaram só no computador. *(01/12/2026)*
- [ ] Conferir o site publicado com o roteiro rápido do administrador (`docs/PUBLICAR_PYTHONANYWHERE.md`, "Depois de publicar").
- [ ] Imprimir e colar as placas do QR nas portas dos ambientes (Configurações → Ambientes → QR da porta), a partir do site publicado.

### 2. Congelamento (2 semanas)

**De 01/12/2026 a 15/12/2026** (começou com a publicação da 0.86.2-alfa).

Nada de funções novas nem mudanças de tela. Só entram:
- **erros** (algo que não funciona como `docs/REGRAS.md` descreve);
- **textos** que confundem;
- o que impede alguém de usar o sistema (acessibilidade, celular).

**Exceção (01/12/2026, decidida pelo administrador):** os **chamados das salas de aula** (QR em cada sala, para a equipe de Tecnologia Educacional) entram durante o congelamento, na 0.87.0-alfa. São telas novas, que não mudam as de reserva. Na mesma exceção entraram o Painel de controle (0.88.0-alfa) e os prazos dos chamados (0.89.0-alfa). Também por pedido do administrador, entrou a escolha das turmas pelo professor no primeiro acesso (0.89.4-alfa). Em 07/12/2026, ainda na mesma exceção, entraram o relatório de chamados e o Início da Tecnologia Educacional e do administrador ("Precisa de atenção", 0.89.16-alfa), que só muda a tela de quem atende os chamados.

Pedidos novos vão para uma lista ("Depois da beta", no fim deste arquivo), sem implementar. Cada correção continua com teste e entrada no `CHANGELOG.md`, como sempre.

### 3. Teste com professores (na 1ª semana do congelamento)

- Rodar o roteiro `docs/TESTE_USABILIDADE.md` com **3 a 5 professores** e, se possível, uma sessão com a coordenação.
- Juntar os problemas na tabela do fim do roteiro. O que aparecer com **2 ou mais pessoas** e for "impede" ou "atrapalha" é corrigido ainda no congelamento.
- O resto vai para "Depois da beta".

### 4. Entrar na beta

Critérios para virar beta (todos precisam valer):

- [ ] Nenhum problema "impede" aberto no teste com professores.
- [ ] Todos os testes automáticos passando, inclusive os de ponta a ponta (navegador).
- [ ] Uma semana inteira de uso no site publicado sem erro 500 nos registros do PythonAnywhere.
- [ ] Backup diário funcionando (o arquivo do dia em `~/backups`) e a renovação mensal do site anotada na agenda de quem cuida dele.
- [ ] Coordenação de acordo com as regras de `docs/REGRAS.md` (nenhuma pergunta aberta em "Para decidir").

Ao entrar na beta: avisar os professores (página Novidades e um recado da coordenação), com o link do site e um resumo de 5 linhas do que dá para fazer.

## Depois da beta: como passa a funcionar

- Mudanças juntas em **uma versão por semana** (ou quando houver um erro urgente), não uma por pedido.
- Cada versão com o resumo na página **Novidades** em linguagem simples, como hoje.
- Mudança de tela grande passa antes por um teste rápido com 1 ou 2 professores.

## Para decidir

Nenhuma pergunta aberta (as três foram decididas em 01/12/2026).

## Decisões tomadas

| # | Pergunta | Decisão | Quem decidiu | Data |
|---|---|---|---|---|
| A | Como numerar as versões da beta? | A beta começa em `0.90.0-beta` (`python scripts/entregar.py 0.90.0-beta "resumo"`); as seguintes seguem `0.9X.Y-beta`, e a `1.0.0` fica para o fim da beta, sem problemas abertos | Administrador | 01/12/2026 |
| B | Quanto tempo dura o congelamento? | **2 semanas**, contadas a partir da publicação (etapa 1); o teste com professores entra na 1ª semana | Administrador | 01/12/2026 |
| C | Quem decide se um pedido entra no congelamento? | O **administrador**; quando o pedido mexe numa regra de `docs/REGRAS.md`, decide junto com a coordenação | Administrador | 01/12/2026 |

## Depois da beta (pedidos guardados)

Ideias já levantadas que esperam a beta:

- "Preparar hoje": lista do dia com as observações das reservas e um visto de "pronto".
- Relatar problema pelo QR da porta dos **ambientes** ("o projetor não liga"). Nas salas de aula, feito na 0.87.0-alfa.
- Mapa de calor da ocupação (dias e horários mais cheios).
- Tablet na porta com a aula de agora e a próxima.
- Mesmas cores de "Não usou" e "Encerrado" na Grade do Dia.
- "Já começou" do card Hoje (Início) ainda em amarelo; na Agenda virou verde com pulsação.
- Separar o CSS principal por página.
- **Sistema configurável, como o WordPress** (ideia de 16/12/2026), em partes, da mais útil para a mais trabalhosa:
  1. **Identidade da escola** (o "tema"): aba "Aparência" em Configurações para o nome do sistema e da escola, a logo, a cor principal, o remetente dos e-mails e os textos da tela de entrada e da Privacidade (hoje "Agenda FESFX" e a logo estão fixos em pelo menos 12 telas).
  2. **Módulos que se ligam e desligam** (os "plugins"): Chamados e Painel de controle, aprovação de reservas, check-in de uso, agenda pública e notificações, numa tela só; menu e Início escondem o que estiver desligado.
  3. **Ícone e cor de cada ambiente** escolhidos no cadastro (hoje o desenho é adivinhado pelo nome), usados na reserva, na Agenda e nas placas com QR.
  4. **Textos editáveis** ("Agende online" da placa, dicas da nova reserva, avisos por e-mail), com "voltar ao padrão".
  5. **Campos extras na reserva** criados pelo administrador ("Precisa de projetor?", "Quantos alunos?"), também nos relatórios.
  6. **Início montável:** escolher os cartões e a ordem, por papel.
  7. **Várias escolas no mesmo sistema:** só se for oferecer para outras escolas (reforma grande: cada tabela passa a ser de uma escola).
  - Fora de cogitação: plugins com código enviado ao servidor (risco de segurança, conflita com a política de scripts e com o PythonAnywhere); os interruptores do item 2 dão o mesmo efeito.
