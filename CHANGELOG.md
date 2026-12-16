# Histórico de versões

O projeto segue [versionamento semântico](https://semver.org/lang/pt-BR/):
`MAIOR.MENOR.CORREÇÃO`. Cada versão tem uma tag no git (`git tag` lista todas).

A comparação completa com o projeto original, incluindo as correções feitas
antes do versionamento, está em [docs/ALTERACOES.md](docs/ALTERACOES.md).

**Fase alfa.** O sistema ainda está em teste, por isso as versões começam com 0 e terminam
com `-alfa`. Até a 0.53.0-alfa os números eram outros; as tags foram refeitas com os novos,
mas as mensagens antigas dos commits ainda citam os números de antes:

| Antes | Agora |
|---|---|
| 1.0.0 | 0.0.1-alfa |
| 2.0.0 | 0.0.2-alfa |
| 2.0.1 | 0.0.3-alfa |
| 2.X.Y (ex.: 2.53.0) | 0.X.Y-alfa (ex.: 0.53.0-alfa) |

## [0.89.26-alfa] - 2026-12-16

### Alterado

- **"Já começou" no card Hoje do Início** com o mesmo verde do "Livre" e a pulsação leve da Agenda (era amarelo tracejado).
- **Grade do Dia:** aula que terminou ganha o selo **"Não usou"** (bloco em vermelho) ou **"Encerrado"** (cinza), como na Agenda clássica, na Semana e no Mês.
- **Celular: o botão de acessibilidade fica no topo**, entre o sino e o usuário (`base.js` o leva para lá; `acessibilidade-no-topo`). No canto de baixo, ele cobria "Salvar configurações", horários "Livre" da Agenda e o link do rodapé.
- **Turma na nova reserva:** a dica do campo virou "Ex.: 7" (cortava no celular com Turma e Aula lado a lado).

### Corrigido

- **"Baixar backup" (Configurações) agora leva as salas de aula, os chamados, o histórico deles e as redes bloqueadas.** Antes ficavam de fora, e restaurar pelo arquivo perderia os chamados (o backup diário do banco já tinha tudo).
- **Nova reserva aberta por link com data fora do limite** (`?novo=1&data=`): vem com a data mais próxima permitida e um aviso, em vez de abrir na data que só dava erro ao confirmar.
- `docs/AUTENTICACAO.md`: a Coordenação vê o Painel de controle (só para acompanhar).

## [0.89.25-alfa] - 2026-12-14

### Alterado

- **Nova reserva mais compacta:**
  - **Ambiente:** no celular, botões grandes com ícone (os mesmos desenhos das placas), um clique em vez da lista; no computador, a lista com o ícone pequeno do escolhido dentro do campo. Com mais de 5 ambientes, só a lista.
  - **Turma e Aula lado a lado** em tela estreita.
  - **Observação recolhida** em "+ Adicionar observação" (abre sozinha quando já tem texto).
  - Em tela estreita, a janela tem a **altura do conteúdo** e sobe de baixo, sem o espaço vazio antes do rodapé.
  - **"Confirmar reserva" com um ícone de certo** (✓) antes do texto.

- **Início da equipe sem o cartão "Tudo em dia":** o "Precisa de atenção" só entra no carrossel quando há chamado em aberto ou reserva para aprovação.

### Corrigido

- A legenda "Livre" dos horários mostra o contorno verde dos botões livres (com 1 px parecia cinza).

## [0.89.24-alfa] - 2026-12-14

### Adicionado

- **Setas ‹ › na data da nova reserva:** vão para o dia de aula anterior ou o seguinte, pulando os dias em que a escola fecha, dentro do limite de datas.
- **Hoje / Amanhã / +1 semana** subiram para a linha do rótulo "Data", à direita: a janela da nova reserva fica uma linha mais curta.
- **Horários da nova reserva numa linha por turno:** os botões dividem a largura por igual, e os 6 horários de cada turno cabem numa linha, também no celular.

### Alterado

- **Nova reserva sem o campo "Professor"** para professor e coordenação: a reserva é sempre de quem marca. Ele só aparece, para leitura, quando a coordenação edita a reserva de outra pessoa.

### Corrigido

- **Menu do usuário:** um e-mail longo (de quem não tem nome cadastrado) quebra dentro da caixa em vez de passar da borda, e não aparece mais repetido na linha de baixo.

## [0.89.23-alfa] - 2026-12-14

### Adicionado
- **Placa estilizada dos ambientes**, no modelo das placas da escola (nome do ambiente na faixa, moldura, celular escaneando e "Consulte pelo QR CODE", QR colorido). A4 em pé, uma por folha: tudo no azul do modelo (`COR_DA_PLACA`), ícone (`_icone_do_ambiente`), nome do ambiente na faixa do alto, título "AGENDE ONLINE" (sem a capacidade), QR grande com cantos coloridos, sem passos nem rodapé. Nova página **Placas com QR** (`placas_ambientes`, `configuracoes/ambientes/placas/`) com todas as ativas; o botão de cada ambiente passa a se chamar "Placa com QR". O QR continua levando à porta (`/a/CODIGO/`).
- **Painel de controle mais útil.** Filtro que se aplica sozinho (`data-filtro-painel` em `painel_controle.js`, com ✕ para limpar); indicadores que filtram (`?estado=` em `_contexto_da_lista`, `ESTADOS_DO_PAINEL`); fila vazia com "Tudo em dia", o último chamado e o atalho para registrar; lista "Resolvidos hoje" de toda a equipe; o que impede a aula primeiro (`sla.ordenar_pelo_prazo`), faixa de urgência e tempo de espera (filtro `ha_quanto`, `templatetags/tempo.py`); **Assumir** e **Resolver** na linha, pela ficha do chamado em JSON (`requisicao_ajax`), com **Ctrl+Z** (nova ação `devolver`, e `reabrir`); botão de avisos ligado discreto.
- **Relatórios: filtro em uma linha** (a partir de 1250 px: datas estreitas, Ambiente e Segmento mais largos) e opções vazias "Todos"/"Todas"; Aplicar e Limpar viram ícones (lupa e ✕, com `aria-label`).
- **Relatórios: trocar de mês.** "‹ Mês de Ano ›" na linha dos botões Exportar, à direita, acima do filtro da Visão geral (`_troca_de_mes` em `views/relatorios.py`, links com `{% querystring %}` que preenchem De e Até e mantêm os outros filtros; destaque quando o filtro é o mês inteiro).

### Removido
- **Seletor "Meus / Todos".** Saiu do Início, de Reservas, da Agenda (Semana e Mês), do Histórico e dos Relatórios (`partials/alternar_todos.html` apagado). `_escopo` passa a mostrar todas as reservas para quem pode ver todos (antes a coordenação abria em "Meus"); `?todos=0` continua mostrando só as próprias.

## [0.89.22-alfa] - 2026-12-10

### Adicionado
- **Agenda clássica: Ctrl+Z desfaz.** Pilha das ações da página (até 50): reserva criada na célula ou colada é excluída (`deletar_agendamento`, por AJAX); reserva mudada na célula volta aos dados de antes (`edicao_rapida`). Uma colagem de várias linhas é um passo só. Depois de desfazer, a grade é lida de novo sem recarregar a página. Dentro de um campo, o Ctrl+Z é o do navegador.

## [0.89.21-alfa] - 2026-12-10

### Corrigido
- **Reserva em nome de um professor respeita as turmas dele.** O administrador, ao escolher o Professor na nova reserva ou digitar o Prof. na Agenda clássica, via todas as turmas; agora a lista mostra só as ligadas a esse professor (`AgendamentoForm.turmas_dos_professores`, JSON `prof-turmas-dados` e `turmas` em `professores_classica`), e o formulário recusa turma de fora. Sem turma ligada, todas, como antes. Na Agenda clássica vale também ao contrário: com a Turma digitada primeiro, o Prof. sugere só os professores ligados a ela.

### Mudado
- **Reserva durante a aula fecha 20 minutos antes do fim** (eram 15): `MINUTOS_ANTES_DO_FIM = 20` em `dias.py`; vale só com "bloquear o horário quando a aula começa" desligado. Textos das Configurações e testes acompanham.
- **Só nome e sobrenome na Agenda e na nova reserva.** `nome_curto` e `nomes_curtos` (`usuarios.py`), filtro `{% load nomes %}{{ x|nome_curto }}`, rótulos do `ProfessorChoiceField`, sugestões da clássica, mini grade e dicas do mês. Nomes que ficariam iguais continuam inteiros nas listas.

### Adicionado
- **Agenda clássica: mudar a reserva na própria célula.** Num horário ocupado que a pessoa pode alterar, clicar em Turma ou Aula (o administrador também em Prof.) vira campo com o valor atual; Enter passa ao próximo e, na Aula, grava; sair grava se mudou; Esc desfaz. Nova rota `agendamento/<pk>/edicao-rapida/` (`edicao_rapida`), com as regras de "Alterar reserva" (a gravação da edição foi separada em `_gravar_edicao`, usada pelas duas). A reserva criada na célula já sai editável e copiável.
- **Agenda clássica: copiar e colar, como células.** Clicar num horário ocupado seleciona o bloco; **Ctrl+C** copia Prof., Turma e Aula (borda tracejada, Esc tira; o texto vai também para a área de transferência, separado por tabulação). Num horário livre, **Ctrl+V** cria a reserva com a Turma e a Aula, com as mesmas regras da digitação na célula (o Prof. copiado só vale para o administrador). Aceita linhas coladas do Excel ou do Google Planilhas ("Turma ⇥ Aula" ou "Prof. ⇥ Turma ⇥ Aula"), uma por horário livre da coluna. O professor só copia as próprias reservas.

## [0.89.20-alfa] - 2026-12-10

### Alterado
- Registrar atendimento: sai o parágrafo de explicação abaixo do título, e o botão "← Painel de controle" vira só uma seta ao lado do título.
- Registrar atendimento: os equipamentos menos usados (de "Interface de áudio" para baixo) ficam atrás de "Mostrar mais"; se um deles já estiver escolhido, aparecem todos.
- **Registrar atendimento pela turma:** no lugar da sala, a equipe escolhe a turma (campo "Turma/Sala"), numa lista com busca em que a sala de cada turma aparece em cinza; o chamado vai para a sala da turma. **Segmento** ao lado, na mesma linha (também no celular), filtra as turmas. Turma sem sala abre o campo Sala; vindo do QR da sala, a sala já vem escolhida; sem turmas no ano, fica o campo Sala como antes. O chamado guarda a turma escolhida.
- **Turmas e segmentos:** campo **Sala** em cada turma (opcional, só salas ativas), coluna Sala na lista e cópia da sala ao copiar as turmas para o ano seguinte. Migração `0050_sala_da_turma` (só acrescenta o campo).
- **Salas de aula com o mesmo nome em segmentos diferentes** (cada prédio tem a sua numeração): o nome da sala passa a ser único só dentro do segmento (migração `0051_sala_unica_por_segmento`). Na tela de salas, nas placas e no QR aparece só o nome ("Sala 5"); nas listas suspensas, nos relatórios, nos e-mails e nas notificações, o nome vai com o segmento ("Sala 5 · EF I"), para não juntar nem confundir salas diferentes. As listas de salas ficam por segmento e em ordem natural.
- **Relatórios → Chamados das salas:** no lugar do gráfico "Por sala" (as 10 salas com mais chamados, todos os segmentos juntos), um gráfico de salas para cada segmento ("Salas · EF I", "Salas · EF II"...), com as barras na cor do segmento e só o nome da sala; em cada um, as 10 com mais chamados. Sem segmento vem por último.
- **Relatórios → Chamados das salas:** botão **Download** em cada gráfico, como na seção Gráficos de Relatórios: baixa o gráfico em PNG, com o título em cima e o período do filtro embaixo (ex.: `chamados-por-sala-ef-ii.png`). O botão virou um pedaço reaproveitável (`partials/botao_download_grafico.html`).
- **Turma no chamado:** o chamado guarda a turma (migração `0052_turma_do_chamado`): a escolhida no Registrar atendimento ou, pelo QR, a única turma ativa da sala no ano (com mais de uma ou nenhuma, fica sem). Coluna **Turma** na lista do relatório de chamados, na planilha, no PDF e na ficha do chamado; sem turma gravada, aparecem as turmas da sala naquele ano ("9 / 10"). Os chamados antigos ficam sem turma gravada.
- **Nova reserva:** as sugestões da aula (Atividade, Edify Play, Avaliar) saem dos botões e vão para o próprio campo Aula: o placeholder mostra quais são ("Ex.: Atividade, Edify Play, Avaliar") e, enquanto a pessoa digita, o resto da sugestão aparece em cinza dentro do campo ("Av" → "Avaliar"); **Tab** (ou a seta para a direita no fim do texto) completa, Esc dispensa. Sem diferenciar acento e maiúscula.
- Demonstração: cria as 42 salas da escola (`SALAS_DA_ESCOLA` em `popular_demo.py`): Salas 1 a 17 do EF I, 2 a 14 do EF II e 16 a 21, 23, 24 e 28 a 31 do EM. Cada turma do ano ganha uma sala do seu segmento.

## [0.89.19-alfa] - 2026-12-09

### Adicionado
- **Nome novo: Agenda FESFX.** Em todas as telas, títulos das abas ("Início · Agenda FESFX"), e-mails, ícone do celular, placas do QR, administração e documentação (no lugar de "Sistema de Agendamentos FESFX"). O PDF de reservas passa a se chamar "Relatório de reservas".
- **Privacidade e uso dos dados (LGPD):** página `/privacidade/`, sem login, com quem cuida dos dados, o que é guardado, quem vê, por quanto tempo, os direitos e a segurança (os números vêm da configuração). Link discreto embaixo do cartão de entrar e de criar a conta, no rodapé e na página pública; a página é texto simples, sem cartões.
- **Relatórios → Resumo do mês** (coordenação e administrador): reservas, uso das aulas, chamados e ocupação do mês, com a diferença para o mês anterior, destaques em frases e "Imprimir ou salvar PDF". `services/resumo_mes.py`.
- **Site de demonstração** (`scripts/demonstracao.py`): o sistema com um banco separado (`demonstracao.sqlite3`), a faixa "DEMONSTRAÇÃO", entrada sem código e e-mails só em arquivo; `preparar` gera os dados com o novo `popular_demo --apresentacao` (cerca de 4 meses de reservas no perfil de escola de verdade, respostas de uso e chamados das salas com atendimento e prazos). O `--limpar` apaga também esses chamados e a equipe de exemplo.
- **Roteiro da apresentação** (`docs/APRESENTACAO.md`, 10 minutos, como uma história) e **resumo de uma página** (`docs/RESUMO_UMA_PAGINA.md`).

## [0.89.18-alfa] - 2026-12-09

### Adicionado
- **Depois das 18h30, a nova reserva já sugere o dia seguinte:** a janela (e o "+" do celular) vem com o próximo dia de aula a partir das 18h30; antes disso, hoje. `dias.data_sugerida_para_reservar()`; a hora fica em `HORA_SUGERIR_PROXIMO_DIA`.
- **Sugestões para a aula na nova reserva:** logo abaixo do campo "Aula", os botões **Atividade**, **Edify Play** e **Avaliar**; um toque preenche o campo (dá para trocar o texto depois). Também ao editar uma reserva. Lista em `AgendamentoForm.SUGESTOES_AULA`.
- **Relatórios com a seção "Gráficos":** logo abaixo dos números do topo, todos os gráficos juntos, cada um num bloco: reservas ao longo do tempo (por dia ou por mês), uso das aulas que aconteceram (check-in, não utilizadas, sem resposta), por turno, por horário de aula (com a cor do turno), por ambiente, por segmento, por dia da semana e por turma. Os três primeiros e o de horário são novos; os outros saíram do fim da página. Cada gráfico tem o botão **Download**, que baixa um PNG com fundo, o título do gráfico e, embaixo, o total de reservas e o período do filtro (`salvar-grafico.js`). A linha do tempo virou `services/graficos.py` (`linha_do_tempo`), usada também no relatório de chamados.

### Alterado
- **Reserva aberta por um horário mostra só o turno dele:** clicando num horário do card Hoje ou da Agenda, a janela de reserva mostra só os horários daquele turno (marcou de manhã, a tarde some), com o link "Mostrar os outros turnos". Pelo "Nova reserva" e pelo "+" do celular, todos os turnos, como antes.
- **Registrar atendimento no celular:** os atalhos de "Quando foi" (Agora, Há 15 min, Há 30 min, Há 1 h) ganharam um respiro abaixo do campo (antes encostavam nele), ficam do mesmo tamanho numa linha; Sala e Professor ficaram um pouco mais afastados.
- **"Próximas reservas" do Início começa no próximo horário:** a aula que já está acontecendo saiu da lista (continua no aviso "Agora" e em "Próxima aula"). A página Reservas não muda. Novo filtro `nao_comecaram()` nas reservas.
- **Carrossel do Início com os números das reservas:** para a Tecnologia Educacional e o administrador, "Próximos 7 dias", "Futuras" (ou "Este mês") e "Próxima aula" viraram o terceiro cartão do carrossel ("Reservas"), no visual do "Precisa de atenção", e saíram da faixa abaixo do card Hoje. Saíram as setas laterais: ficam só as bolinhas, por cima da borda de baixo do cartão (sem ocupar linha da página), e ← → no teclado.
- **Telas de acesso no mesmo layout da página de entrar:** criar conta, confirmar o e-mail, recuperar a senha, e-mail enviado, nova senha, senha alterada e o código de acesso agora têm a metade azul no computador e a faixa azul com o cartão por cima no celular, o título no cartão, a explicação logo abaixo dele, os ícones nos campos de e-mail e senha e os links de texto dentro do cartão ("Já tem conta? Entrar", "Voltar para o login"). A metade azul virou `partials/acesso_lateral.html`, usada por todas.
- **"Registre-se" mais simples:** na página de entrar, "Não tem conta? Registre-se" virou um link de texto, dentro do cartão e logo abaixo do botão Entrar (saíram a pílula com borda e a seta, que ficavam soltas embaixo do cartão).

## [0.89.17-alfa] - 2026-12-07

### Corrigido
- **Publicação que não entrava no ar:** o `scripts/atualizar_servidor.py` recarregava o site só "tocando" o arquivo WSGI e conferia apenas se `/saude/` respondia. Em 07/12/2026 o toque não recarregou: a 0.89.15 nunca entrou no ar, e a 0.89.16 só entrou com o botão Reload da aba Web. Agora o script recarrega pela API do PythonAnywhere (o token já vem no console, em `API_TOKEN`; sem ele, toca o WSGI como antes), o `/saude/` informa a versão que está rodando e o script confere se é a versão nova; se não for, recarrega de novo e, se ainda assim não mudar, para e pede o Reload da aba Web.

## [0.89.16-alfa] - 2026-12-07

### Adicionado
- **Relatório de chamados** (Relatórios → aba **Chamados**; equipe, coordenação e administrador): filtros de período, segmento, sala e equipamento (o tipo de incidente só para o administrador); resumo com prazos e tempos médios; gráficos por dia (ou por mês), por equipamento, por sala, por segmento, por situação, por atendente e por tipo de incidente (administrador); a lista dos chamados com o tempo até concluir. **Exportar planilha** (um chamado por linha) e **Exportar PDF** (resumo, totais e lista) com os mesmos filtros. A seção "Chamados das salas" da visão geral leva ao relatório completo.
- **Registrar atendimento mais rápido** (comparado ao formulário do AppSheet): sugestões de problema e de solução por equipamento (um toque acrescenta a frase); o campo Professor sugere os professores e os nomes já usados; quem é da equipe vê "Registrar atendimento nesta sala" ao ler o QR da sala, com a sala já escolhida; "Registrar e lançar outro" mantém a data e a hora. O campo "O que aconteceu" virou "Problema".
- **Problemas que mais se repetem** no relatório de chamados (página e PDF).
- **Registrar atendimento com tela nova:** campos na ordem do atendimento (sala e professor, quando, equipamento, problema e solução); o equipamento em botões com ícone, como no formulário do QR; atalhos de horário (Agora, Há 15 min, Há 30 min, Há 1 h); e, ao lado do formulário (embaixo no celular), **"Você resolveu hoje"** com os chamados concluídos pela pessoa no dia, para conferir o que já entrou.
- **Início da Tecnologia Educacional e do administrador:** um **carrossel** com o cartão **Precisa de atenção**, só com os números (chamados em aberto e quantos sem ninguém, os que impedem a aula, os atrasados e as reservas para aprovação, cada um levando ao Painel; sem nada pendente, "Tudo em dia"), e as **aulas acontecendo agora**. Desliza com o dedo, tem setas e bolinhas e troca sozinho a cada 8 segundos (para com o mouse, o dedo ou o foco em cima; sem troca sozinha para quem pede menos movimento). O botão **Registrar atendimento** fica ao lado do "Nova reserva" (no celular, abaixo do carrossel). Substitui o aviso que mandava a equipe ao Painel. A ordenação dos chamados pelo prazo passou para `services/sla.py` (`ordenar_pelo_prazo`).

### Alterado
- **Página de entrar nova.** No computador, a tela se divide: a metade azul com o logo em branco, "Sistema de Agendamentos", "Reserve espaços da Fundação Educacional São Francisco Xavier" e **quantos horários ainda estão livres hoje** (leva à página pública de horários); o formulário fica à direita. No celular, o formulário e, logo abaixo, **"Livre hoje"** com os três próximos horários livres (ambiente e hora). Os números só aparecem com a página pública de horários ligada (é a mesma informação dela) e ficam guardados 30 segundos.
- **Página de entrar com acabamento:** o título do formulário virou "Fazer logon" (em azul no computador); ícones de e-mail e cadeado dentro dos campos; cartão mais arejado e "Entrar" com sombra. No computador, a metade azul (lisa) ganhou três frases do que dá para fazer (reservar, ver o que está livre e chamar a Tecnologia Educacional pelo QR).
- **Página de entrar no celular com cara de aplicativo:** faixa azul no topo (logo branco, "Sistema de Agendamentos" e a frase da Fundação) com o cartão subindo por cima; "Fazer logon" dentro do cartão; campos com letra de 16px (o iPhone não dá zoom ao tocar) e "Entrar" mais alto. O "Livre hoje" ganhou "Ver todos →", e saíram o "ou", o botão "Ver horários" e a frase de ajuda, que repetiam a mesma coisa.
- **"Esqueci minha senha"** fica logo abaixo do campo senha, à direita (saiu de baixo do cartão).
- **Menu do topo só com o logo:** saiu o nome "Agendamentos" ao lado do logo da FESFX (o logo continua levando ao Início); o mesmo na página pública de horários.
- **Django 6.0.9 → 6.0.11** (correções da mesma série). Ao publicar, o `pip install -r requirements.txt` instala a versão nova.
- **"Registre-se"** virou um botão leve em pílula, ao lado de "Não tem conta?", com uma setinha.

### Corrigido
- **Painel de controle no celular:** a página ficava mais larga que a tela (os botões "Ativar som e notificação" e "Salas de aula e QR" e a barra de baixo saíam cortados); agora os botões quebram o texto. Os 6 números ficam em 3 colunas compactas, e cada chamado vira um cartão de 4 linhas (sala e nº; o problema; professor e quando, com a data curta; situação e prazo), que abre o chamado com um toque. No tablet (até 900px) também em cartões; no computador, a tabela de sempre. Na tela do chamado, a lista "Tipo de problema" também alargava a página no celular.
- **Migração 0042 no MySQL:** o endereço de notificação push (único) tinha até 1000 caracteres, mais do que cabe no índice do MySQL com utf8mb4 (768), e a migração parava com "Specified key was too long". O limite agora é 700 (os endereços reais têm de 200 a 300). No SQLite nada muda. Um teste confere que nenhum campo único de texto passa de 768.

## [0.89.15-alfa] - 2026-12-07

Rodada na produção simulada: atualização da 0.89.12 para a 0.89.14 pelo `scripts/atualizar_servidor.py` (backup, migrações 0047 a 0049, `/saude/`) e varredura das páginas como administrador, Tecnologia Educacional e professor, no computador e no celular. Nenhum erro 500 nem de JavaScript.

### Corrigido
- **Professor preso no primeiro acesso:** quem ainda não tinha escolhido as turmas **e** tinha aulas para confirmar o uso não conseguia salvar as turmas ("Antes de continuar, faça o check-in…"), e o card "Confirme o uso" não aparece na tela das turmas; só restava sair. Agora as turmas são salvas primeiro e o card aparece logo depois.

## [0.89.14-alfa] - 2026-12-04

### Adicionado
- **Registrar atendimento** (Painel de controle, botão "+ Registrar atendimento"; equipe e administrador): o atendimento presencial já feito entra no sistema resolvido, com quando foi, sala, professor, equipamento, o que aconteceu (opcional) e a solução (o administrador já escolhe o tipo de incidente). Sem avisos; "Registrar e lançar outro" para lançar vários seguidos. Substitui a planilha diária de suporte presencial.
- **Relatórios → Chamados: tipo de incidente por segmento e por atendente** (só o administrador), com "Sem classificar" e os totais, como a aba TOTAIS da planilha antiga.
- **O administrador troca o tipo de problema (equipamento) do chamado** na ficha: a lista "Tipo" com o botão **Trocar**, em qualquer situação; a troca vai para o histórico ("Tipo de problema: Projetor → Cabo HDMI."). A equipe e a coordenação continuam só vendo.
### Removido
- **Ligar os computadores antes da aula (Wake-on-LAN)**: a lista de computadores de cada ambiente, a opção e os minutos em Configurações → Regras, o comando `ligar_computadores`, o programa `scripts/ligar_computadores.py`, o endereço `/api/computadores-para-ligar/`, a chave `WOL_CHAVE` e o guia `docs/LIGAR_COMPUTADORES.md`.
- **Domínios aceitos no cadastro** (Configurações → Regras e `CADASTRO_DOMINIOS` no `.env`): o cadastro aceita qualquer e-mail; a conta nova continua esperando o administrador liberar. **Migração 0049** (`sem_ligar_computadores_e_dominio`): apaga esses campos; o backup antes da atualização os guarda.

### Alterado
- **Botão de som e notificação do Painel mais claro:** "🔔 Ativar som e notificação", "🔔 Avisos ligados" ou, com as notificações bloqueadas pelo navegador, "🔔 Som ligado"; o detalhe (e como liberar a notificação no cadeado ao lado do endereço) fica na dica. Ligado, o botão fica verde-claro, sem competir com o "+ Registrar atendimento".
- **Painel: "Registrar atendimento" em destaque** (o mesmo desenho do "Nova reserva": + num círculo, letra firme e sombra), primeiro da fila; **"Salas de aula e QR"** ganhou o ícone de QR code.
- **Painel de controle com submenu: Chamados · Reservas para aprovação** (abas no topo das duas páginas, com quantos esperam em cada uma). Os botões "Ativar som e notificação", "Salas de aula e QR" e "+ Registrar atendimento" ficam ao lado das abas; saíram o botão "Reservas para aprovação" e o "← Painel de controle" da página das reservas.
- **Chamado: "O que aconteceu" ficou opcional.** O formulário pelo QR mostra "O que aconteceu (opcional)"; sem texto, o e-mail da equipe não leva o bloco e a ficha diz "não informado". **Migração 0048** (`descricao_do_chamado_opcional`): só a regra do campo, sem mexer nos dados.

## [0.89.13-alfa] - 2026-12-04

### Adicionado
- **Tipo de incidente no chamado: Usuário, Técnico ou Manutenção** (`Chamado.incidente`; regra em `docs/REGRAS.md`, Chamados, item 10). **Só o administrador** classifica, depois que o chamado é aberto: na ficha do chamado, um clique em Usuário, Técnico ou Manutenção grava (em qualquer situação, também depois de resolvido). O formulário de abrir e o "Resolvido" não mudam, e a lista de equipamentos continua. A mudança vai para o histórico, e o administrador tem o filtro **Incidente** no Painel de controle. **Migração 0047** (`tipo_de_incidente_do_chamado`): acrescenta o campo, vazio nos chamados que já existem.

### Alterado
- **Adesivo:** o título da faixa azul fica "Tecnologia Educacional" (só as iniciais maiúsculas, um pouco maior), e o nome da sala, no rodapé, no mesmo azul da faixa; na tela, na impressão e no PDF.

## [0.89.12-alfa] - 2026-12-04

### Alterado
- **Adesivo da Tecnologia Educacional:** os títulos em **Poppins** (a fonte do sistema) também no PDF, e os equipamentos viram **ícones 2D** (Projetor, Internet, Notebook, Som e Lousa: traço azul num círculo azul-claro, com o nome embaixo), na tela, na impressão e no PDF. A Poppins do PDF fica em `fontes/ttf/` (convertida do `.woff2`, licença OFL).

## [0.89.11-alfa] - 2026-12-04

### Alterado
- **QR da sala:** saiu o botão "Gerar novo QR" (trocava o QR e a placa colada parava de funcionar).
- **Adesivo da Tecnologia Educacional maior: 2 por folha A4 em retrato** (19 x 13 cm cada, um embaixo do outro), com o QR de 6,6 cm e as letras no dobro do tamanho, para ler de longe. O logo da FESFX fica em branco, sem fundo, direto na faixa azul (`images/logo-fsfx-branco.png`, feito a partir do logo com o fundo transparente). A tela diz quantas folhas vão sair; no celular, a prévia encolhe para caber (a impressão sai no tamanho real).
- **"Ver em PDF" nos adesivos:** abre numa aba nova o PDF pronto (gerado no servidor com o reportlab, QR em vetor), no leitor de PDF do navegador, para conferir as folhas e imprimir de lá. O "Imprimir" da própria página continua.

## [0.89.10-alfa] - 2026-12-04

### Adicionado
- **Adesivo para chamar a Tecnologia Educacional** (Configurações → Salas de aula → placas, e o QR de cada sala): além da placa A4, o formato **Adesivo**, com 8 por folha A4 (9,5 x 6,5 cm), linha tracejada de corte, faixa azul com o logo, o QR da sala, a chamada "Precisa da Tecnologia Educacional?", o passo a passo curto, os equipamentos mais comuns e o nome da sala. Dá para escolher 1, 2, 4 ou 8 cópias de cada sala; a tela diz quantos adesivos e folhas vão sair. Cores fixas, iguais no tema escuro.

## [0.89.9-alfa] - 2026-12-04

### Adicionado
- **Prazo para o professor reservar e pedido de reserva** (`prazo_reserva.py`, `services/pedidos.py`; regra em `docs/REGRAS.md`, "Prazo para reservar"): de manhã, o professor reserva com um horário de antecedência, até 5 minutos depois de a aula anterior começar (a das 07:50, até as 07:05), e a primeira da manhã até as 18:00 da véspera; à tarde, qualquer aula até as 09:30 do mesmo dia. Depois disso a reserva vira **pedido** ("Aguardando aprovação"): a Tecnologia Educacional recebe e-mail e push, e ela ou o administrador **aprova ou recusa** na página **Reservas para aprovação** (`/painel-de-controle/reservas-para-aprovacao/`), aberta pelo botão do Painel de controle. No Painel, um card acima dos chamados mostra quantas esperam e as três primeiras (atualiza sozinho); o número do botão **Painel** do menu soma os chamados em aberto e as reservas para aprovação, e o "Ativar som e notificação" toca e avisa também quando chega uma (para quem responde: Tecnologia Educacional e administrador). O **sino de Avisos** mostra "N reservas para aprovação" e "N chamados em aberto" para a equipe do Painel, e se atualiza quando chega um. O e-mail e o push levam direto à página. Cada pedido tem **"Mostrar na agenda"** (abre o dia e o ambiente com o pedido em destaque), e na **Agenda, em grade e clássica**, a célula do pedido tem **Recusar** e **Aprovar** para quem responde, voltando para a mesma Agenda. O professor recebe a resposta por e-mail; sem resposta até o fim da aula, o pedido sai. Vale para criar, para mudar a reserva de lugar e para "Repetir a semana"; coordenação e administrador não passam pelo prazo.

### Removido
- **Lista de espera** ("Avise-me se liberar", o horário guardado para a fila, "Não preciso", a legenda "Reservado para a fila de espera" e o prazo da lista de espera em Configurações → Regras, com `PRAZO_LISTA_ESPERA` no `.env`). **Migração 0045** (`pedido_de_reserva_e_sem_lista_de_espera`): apaga as tabelas da lista de espera e acrescenta o campo do pedido.

### Alterado
- **Agenda: pedido de reserva mais claro.** Na clássica, a barra de status do pedido diz **"Ocupado · aguardando aprovação"** (em laranja), sem etiqueta solta embaixo; na grade e na clássica, **✕ Recusar** (vermelho) e **✓ Aprovar** (verde) ficam lado a lado, do mesmo tamanho, na largura da célula.
- **Botão "Nova reserva"** (Início e Reservas): o + desenhado num círculo claro, letra mais firme, sombra leve e um pequeno levantar ao passar o mouse; saiu o espaço duplo entre "Nova" e "reserva".
- **"Administrador" virou "Tecnologia Educacional" em todas as telas**: o papel no menu do nome e em Usuários e grupos (papel e filtro), as mensagens (pedidos de reserva, turmas, ações em lote, "Ver como", páginas sem permissão), as ajudas de Configurações e o texto das Novidades. "Voltar a ser administrador" (modo "Ver como") virou **"Voltar à minha conta"**. O código, os comentários e os documentos técnicos continuam com "administrador". **Migração 0046** (`textos_tecnologia_educacional`): só o texto de ajuda de dois campos de Configurações, sem mexer nos dados.
- **Chamado pelo QR: a sala dentro do cartão.** "Sala 1" fica no topo do cartão, ao lado de "Relate o problema"; em cima, só o logo, menor e com menos espaço. No celular, o formulário inteiro (com o "Enviar chamado") cabe numa tela, sem rolar.
- **Salas de aula ligadas a um segmento** (EF I, EF II, EM...), opcional: escolhido em "+ Novas salas" (vale para a lista toda) e ao editar a sala (tocar no nome). A lista de salas mostra a etiqueta e agrupa pelo segmento; no Painel, cada chamado mostra o segmento da sala e há o filtro **Segmento** (só aparece quando alguma sala tem segmento). **Migração 0044** (`segmento_da_sala`): só um campo novo, vazio nas salas que já existem.
- **Tela do chamado:** o segmento da sala aparece ao lado dela (etiqueta); os prazos para assumir e para resolver mostram só a etiqueta colorida ("Até 08:08" em amarelo quando faltam 30 minutos, "Atrasado há 1 hora", "Assumido no prazo", "Resolvido fora do prazo"...), no lugar da data por extenso (que fica na dica).
- **Chamado → Atender, mais organizado:** "Assumir o chamado" ao lado do título; a **Solução** (antes "O que foi feito") num bloco em destaque, com "Resolvido" e "Fechar sem resolver" (para fechar, o motivo vai no mesmo campo); "Aguardando" (Pausar), "Reabrir" e "Recado no histórico" em linhas curtas, campo e botão juntos; "Excluir" no fim, separado. Nos dados do chamado e no e-mail ao professor, "Solução".
- **Excluir chamado pede o motivo:** o botão abre uma janela com o campo **Motivo** (obrigatório) e, se houver, a opção de bloquear a rede. O motivo vai para o registro de segurança.
- **Chamado: a lista de equipamentos da equipe.** O "Tipo de problema" agora é: Cabo HDMI, Notebook, Projetor, Internet e Lousa Digital (os mais usados, primeiro), Amplificador de Áudio, Interface de áudio, Extensor USB, Webcam, Programas e Outro, cada um com um ícone. Computador, Som, Ar-condicionado e Mobília saíram do formulário; os chamados já abertos com eles continuam com o nome certo (e aparecem no filtro do Painel enquanto existirem). **Migração 0043** (`tipos_de_equipamento`): só a lista de opções do campo; nenhum dado muda.

## [0.89.8-alfa] - 2026-12-03

### Alterado
- **Painel de controle:** o rodapé mostra só "Atualizado às HH:MM:SS" (saiu "atualiza sozinho a cada 20 segundos"). O painel continua se atualizando sozinho.
- **Turmas e segmentos: botões mais bem encaixados.** As abas (Turmas · Segmentos) ficam à esquerda e os botões ("Copiar para 2027", "Cadastrar várias", "+ Nova turma"; "+ Novo segmento") à direita, na mesma linha. Os filtros cabem numa linha, com o "Filtrar" ao lado. Em cada turma, "Editar" vem antes de "Desativar" e os botões ficam colados à direita. No celular: "+ Nova turma" na linha inteira e os outros dois lado a lado; busca na linha inteira, "Mostrar" ao lado do "Filtrar"; cada turma num cartão curto (nome, segmento e situação numa linha; "Futuras: 1 · No total: 9" na outra).
- **Configurações:** as 7 abas cabem inteiras no computador ("Alterações" e "Backup", com o nome completo na dica); em Regras, o "Salvar configurações" fica preso embaixo da tela.
- **Usuários e grupos:** as abas e o botão ("+ Novo usuário", "+ Novo grupo") na mesma linha; o nome ganha espaço e não quebra; o último acesso fica curto ("02/12 08:19", a data completa na dica; a ordenação continua certa). No celular, cada pessoa num cartão curto.
- **Salas de aula:** o nome da sala abre "Renomear"; ficam só "QR da sala" e "Desativar" em cada linha.

## [0.89.7-alfa] - 2026-12-03

Revisão de UX (análise das telas do professor e da coordenação, no computador e no celular).

### Alterado
- **Início no celular: "Sua próxima aula"** no topo (quando, onde, turma e aula; tocar abre a reserva), a primeira pergunta de quem abre o app. A que já está acontecendo continua no aviso "Agora".
- **Pendências sem repetição:** o título da aba não leva mais o número; o sininho conta cada assunto uma vez ("7 aulas para confirmar o uso"); o card **Confirme o uso** mostra as 3 mais recentes, quantas são ao todo (no título e em **Ver todas (N)**) e o botão **Fazer check-in em todas** (as que já terminaram).
- **Relatórios no topo para a coordenação e o administrador** (usam todo dia); para o professor, continua abaixo do nome, no menu do usuário.
- **Turmas em ordem natural** (1º A, 2º A, ..., 10, 11, e não 10, 11, 1º A, 20) na nova reserva, no filtro de Relatórios, no primeiro acesso e em Usuários (`ordem_turmas.py`, com a mesma regra das salas).
- **"Próximo livre"** não aponta mais um horário que já começou: é o primeiro que ainda não começou; sem nenhum, aparece "Livre agora até 14:40" (Início e Agenda).
- **Nova reserva:** os horários de hoje que já passaram não aparecem (ocupavam duas linhas riscadas no celular); "já passou" tem um estilo só.
- **Cartões de reserva:** o número interno (#514) só aparece para a coordenação; o botão do calendário ganhou o texto "Calendário"; a lixeira foi para o fim da linha. No computador, o dia fica à esquerda e os cartões à direita.
- **Textos:** "Uso de verdade" virou **"Aulas que aconteceram"**, a taxa de uso diz "de cada 10 respondidas, 7 tiveram check-in", e "Guardado para a fila" virou **"Reservado para a fila de espera"**. "Ocioso" continua (pedido anterior).
- **Agenda → Semana no celular:** os dias que já passaram viram uma linha só, e hoje aparece perto do topo.
- **Botão de acessibilidade** sai da frente enquanto se rola para baixo no celular (cobria botões) e volta ao rolar para cima.
- **Topo da Agenda mais enxuto:** "Grade / Clássica" saiu; a visão clássica fica no menu ⋯, com **"← Voltar à grade"** à vista quando aberta.
- **Chamado pelo QR:** ícone em cada tipo de problema; **"O problema impede a aula?"** virou escolha obrigatória entre "Sim, a aula parou" (em vermelho) e "Não, dá para continuar"; sem a bolinha do rádio, o cartão marcado mostra a escolha.
- Relatórios: "Exportar PDF" e "Exportar planilha" com o mesmo peso.


### Alterado (desempenho)
- **Fonte Poppins no próprio sistema** (`static/agendamentos/fontes/`, pesos 400, 500 e 600, só as letras latinas, cerca de 8 KB cada; licença SIL OFL 1.1 em `fontes/OFL.txt`). Antes vinha do Google Fonts: duas conexões a mais na primeira visita e o endereço de cada pessoa enviado ao Google. A fonte normal começa a baixar junto com os estilos (`preload`). A política de segurança (CSP) passou a aceitar estilos e fontes só do próprio sistema.
- **Arquivos guardados no navegador por um ano:** no PythonAnywhere, a linha de **Static files** da aba Web sai, e o WhiteNoise passa a entregar estilos, scripts, fontes e imagens com `Cache-Control: max-age=315360000, public, immutable` (o nome de cada arquivo muda a cada versão, então nunca fica cópia velha). Antes, o navegador perguntava por cada arquivo de novo a cada página. Guia: `docs/PUBLICAR_PYTHONANYWHERE.md`, passo 6.


### Alterado
- **Menu do usuário: o nome leva ao perfil.** O item "Meu perfil" saiu da lista; o cabeçalho com a inicial, o nome e o papel virou o link para **Meu perfil**. Ao passar o mouse (ou com o foco do teclado), ganha fundo e o nome fica azul e sublinhado; em Meu perfil, fica marcado em azul (`aria-current="page"`). Para leitor de tela, o link se chama "Meu perfil: <nome>".
- **Relatórios no menu do usuário:** saiu do menu principal do topo e virou o primeiro item abaixo do nome, com ícone de gráfico, marcado em Relatórios e no Histórico. No celular, continua também na barra de baixo.
- **Agenda no celular: "Mostrar passados" só com o ícone do relógio**, no canto de cima do cartão, ao lado de "7/12 ocupados" (não ocupa mais uma linha). Ligado, o botão fica azul. O texto continua para o leitor de tela e na dica do botão. No computador, nada muda.
- **Início e Reservas no celular: sem o menu de três pontos** ("Mais ações": exportar PDF e planilha, repetir a última reserva ou a semana, calendário .ics). No computador, continua no mesmo lugar.
- **Celular sem o botão ☰ no topo:** a barra de baixo já leva a Início, Reservas, Agenda e Relatórios, e o atalho "Painel" fica no topo. No tablet (641 a 1100 px), onde não há barra de baixo, o ☰ continua.


### Adicionado
- **Turmas no primeiro acesso** (`turmas_obrigatorias.py`; regra em `docs/REGRAS.md`, "Contas e acesso", item 14): o professor (grupo Professores, sem ser coordenação nem administrador) que ainda não tem nenhuma turma ligada à conta vai, ao entrar, para a tela **"Em quais turmas você dá aula?"** (`/primeiro-acesso/turmas/`) e só segue depois de marcar pelo menos uma. As turmas aparecem por segmento, com "todas". A marca fica na sessão no login (como o "Confirme o uso"); enquanto não escolhe, só dá para sair, as outras páginas voltam para a escolha e os envios por script recebem 409. Não aparece no "Ver como", para quem já tem turmas, nem se não houver turma ativa. Liga e desliga com `TURMAS_NO_PRIMEIRO_ACESSO` no `.env` (ligado por padrão; desligado nos testes).
- **A escolha é uma vez só**: depois do primeiro acesso, o professor só **vê** as turmas em **Meu perfil → Minhas turmas** ("Para mudar, peça ao administrador"); a tela do primeiro acesso recusa quem já tem turmas, e quem muda é o administrador, em Usuários → Editar → Turmas.
- **Visual de celular na escolha das turmas**: cada turma é um botão grande de tocar (44 px), marcado em azul, vários por linha; a barra de baixo fica presa na tela, com quantas turmas estão marcadas ("Nenhuma turma marcada" em vermelho) e o botão de salvar (`turmas_professor.js`). No celular, a página ocupa a tela toda.
- Testes: `test_turmas_primeiro_acesso.py` (16). Depois de salvar, a tela não volta para a página de entrar.

### Alterado (celular)
- **Atalho "Painel" no topo** para a equipe, a coordenação e o administrador quando o menu vira ☰ (antes o botão ficava escondido no menu), com o mesmo número de chamados em aberto, atualizado sozinho (`chamados_alerta.js` atualiza todos os `[data-contador-chamados]`).
- **Relatórios e Painel de controle: filtros recolhidos** no celular ("Filtrar período, ambiente e turma", "Filtrar por situação, sala e tipo"), a não ser que algum filtro esteja ligado; os números aparecem logo. No computador continuam abertos. Em Relatórios, "Exportar planilha" e "Exportar PDF" viram "Planilha" e "PDF" no celular.
- **Reservas e Histórico**: busca com o botão na mesma linha e filtros rápidos numa linha só, que desliza para o lado.
- **Histórico em cartão compacto**: número, data e turno; horário; ambiente e turma; aula; professor; botões de uso na largura toda (antes, nove linhas "rótulo: valor" e o "Não utilizado" cortado).
- **Painel de controle**: a lista atualizada a cada 20 s continua em cartões no celular (`window.empilharTabelas`).
- **Início (coordenação e administrador)**: no celular, o aviso vira uma linha só: o selo "Agora", o título curto ("2 aulas agora") e o botão "Agenda" com o ícone de calendário (antes "Ver na Agenda", também no computador), sem a lista das aulas. O "Sua aula agora" do professor continua com a aula.
- Títulos de cartão com explicação: a explicação vai para a linha de baixo.
- **Início no celular sem os cartões "Próximos 7 dias", "Futuras" e "Próxima aula"** (classe `so-computador`). Para a coordenação e o administrador a faixa do resumo some inteira; o professor fica só com o "Este mês".

### Corrigido
- A dica do "?" de Relatórios, mesmo fechada, empurrava a página 4 px para o lado no celular. Fechada, agora não ocupa espaço; aberta, cabe na tela.
- Testes de ponta a ponta no celular: Histórico em cartão sem rolagem lateral, filtros recolhidos e atalho do Painel.

### Adicionado (operação)
- **Aviso de chamado atrasado por e-mail** para a equipe (ou os administradores), um e-mail com a lista, **uma vez por prazo vencido** (campo `atraso_avisado_para`; vencendo de novo depois de pausa ou reabertura, avisa de novo). Roda pelo comando `verificar_chamados` (tarefa **de hora em hora** no PythonAnywhere) e, com alguém da equipe com o sistema aberto, a cada 2 minutos pela consulta dos chamados.
- **Notificação push** (`pywebpush`; chega com o sistema fechado): o botão "Ativar som e notificação" também inscreve o aparelho (`InscricaoPush`, service worker em `/sw.js`, `api/push/inscrever/` e `cancelar/`). Chamado novo e chamado atrasado viram notificação do celular ou do computador para a equipe, a coordenação e o administrador inscritos; só número, sala e tipo, nunca o texto do professor. Aparelho que sumiu (404/410) é apagado. Ligado com `WEBPUSH_CHAVE_PUBLICA` e `WEBPUSH_CHAVE_PRIVADA` no `.env` (`python manage.py gerar_chaves_push`); sem elas, nada muda. Com o push ativo, a notificação dentro da página não aparece (para não chegar em dobro); o bipe continua.
- **Aviso de erro por e-mail sem configurar nada** (`avisos_de_erro.py`): sem `ADMINS` no `.env`, vai para os administradores do sistema; o mesmo erro (tipo e lugar no código) no máximo a cada 30 minutos; também as falhas fora das páginas (logger `agendamentos`: envio de avisos, tarefa diária, chamados).
- **Teste do backup** (`python manage.py testar_backup [arquivo] [--email]`): abre uma cópia, roda a verificação de integridade do SQLite, confere tabelas e migrações e compara os registros das tabelas principais com o banco em uso (MySQL: confere se o .sql está completo). A tarefa diária roda aos domingos e avisa os administradores se houver problema.
- **Atualizar o servidor em um comando** (`scripts/atualizar_servidor.py`, no console do PythonAnywhere): backup e teste do backup, código novo (.zip ou `--git TAG`), dependências (sem o mysqlclient), `migrate`, `createcachetable`, `collectstatic`, recarrega o site (toca o WSGI) e confere `/saude/`; para no primeiro erro e mostra como voltar. `--simular` só mostra os passos.
- **Cópia de teste (homologação)**: com `AMBIENTE_AVISO=HOMOLOGAÇÃO` no `.env`, faixa listrada no topo de todas as páginas e o título da aba começa com [HOMOLOGAÇÃO]. Passo a passo em `docs/PUBLICAR_PYTHONANYWHERE.md`.
- **Migração 0042** (`push_e_aviso_de_atraso`): tabela `InscricaoPush` e o campo `Chamado.atraso_avisado_para`. Só acrescenta.

### Alterado (código)
- **`app.css` separado em 8 arquivos** (`css/01-base.css` a `08-celular-ajustes.css`), cortados nos títulos de seção e carregados na mesma ordem (`partials/estilos.html`): juntando os arquivos volta exatamente o original. Conferido com o estilo calculado de cada elemento em 22 telas, no computador e no celular (14.706 medições): só mudaram larguras ligadas ao relógio do topo, que muda com a hora. Os testes leem os estilos por `css_completo()`; `EstilosTest` confere que a página carrega todos os arquivos, na ordem.
- **Testes de navegador sem falhas aleatórias**: o banco dos testes fica num arquivo temporário (`TEST.NAME`), não só na memória; o servidor dos testes atende pedidos ao mesmo tempo, cada um com a sua conexão. Mesmo tempo de execução.
- Testes: `test_operacao.py` (aviso de erro, teste do backup, atraso por e-mail, push, homologação e o script de atualização).

## [0.89.3-alfa] - 2026-12-02

### Alterado
- **Botão "Painel"**: o botão azul do Painel de controle foi para o canto direito do menu do topo e ficou só "Painel" (a dica ao passar o mouse diz "Painel de controle: chamados das salas"). No celular continua dentro do menu ☰.
- **Relatórios: a descrição virou um "?" ao lado do título.** A linha abaixo das abas ("Uso dos ambientes por todos os professores", "Histórico: reservas que já aconteceram...") saiu; o texto aparece ao passar o mouse ou tocar no "?" (`partials/titulo_relatorios.html`, mesma dica do formulário de reserva, abrindo para baixo).

## [0.89.2-alfa] - 2026-12-02

### Removido
- **Meu perfil: saiu o cartão "Leitura"** (alto contraste, tamanho da letra e modo escuro). Repetia o botão de acessibilidade, que aparece em todas as páginas, e o texto ainda mandava procurar "no menu com o seu nome", de onde as opções já tinham saído. As regras de CSS só dele (`.acessibilidade-perfil`) saíram junto.

## [0.89.1-alfa] - 2026-12-01

### Alterado
- **Histórico dentro de Relatórios**: saiu do menu do topo; Relatórios ganhou as abas **Visão geral** e **Histórico** (`partials/abas_relatorios.html`, mantendo o "Meus | Todos"). O endereço `/historico/` continua. Na barra de baixo do celular, "Histórico" virou "Relatórios" (ativo nas duas abas).
- Teste de ponta a ponta da busca automática (Reservas) espera o sininho carregar antes de digitar: falhava às vezes na bateria completa, com os dois pedidos ao mesmo tempo no servidor de teste.
- **Agenda em grade: "Ocioso" no horário que passou sem reserva. Antes, a célula mostrava só um traço "—" (com "Encerrado" para o leitor de tela); agora mostra "Ocioso", em cinza, com a dica "O horário passou sem reserva". O "Encerrado" da Semana e da Agenda clássica (aula que terminou e foi usada) continua igual.

## [0.89.0-alfa] - 2026-12-01

### Adicionado
- **Prazos dos chamados (SLA)**, contados só no horário escolar (`services/sla.py`; regras em `docs/REGRAS.md`, "Prazos dos chamados"; exceção ao congelamento, como os chamados):
  - Horário escolar: de cada turno, do primeiro ao último horário de aula ativo, nos dias de aula (sem dias fechados nem Dias sem aula da escola toda).
  - Prazos calculados ao abrir (`Chamado.save()`): impede a aula, assumir em 15 min de aula e resolver até o fim do turno (a menos de 30 min do fim, o turno seguinte); demais, assumir em 2 h de aula e resolver até o fim do 3º dia de aula seguinte. Ajustáveis em **Configurações → Regras → Prazos dos chamados**.
  - Situação **Aguardando** (com motivo): o relógio para; ao retomar, resolver ou fechar, os prazos andam o tempo de aula parado. Conta como assumir. Reabrir dá novo prazo para resolver.
  - **Painel de controle**: coluna **Prazo** ("Assumir até 07:15", laranja a menos de 30 min, vermelho "atrasado há…", "Pausado"), cards **Aguardando** e **Atrasados**, e a lista em aberto ordenada pelo prazo que vence primeiro (pausados no fim). O detalhe mostra os prazos e se foram cumpridos.
  - **Aviso de atraso**: com som e notificação ligados, chamado que passa a estar atrasado toca o bipe e notifica "Chamado atrasado", em qualquer página, uma vez por chamado (`api/chamados-novos/` traz `atrasados`; lista guardada em `chamados-atrasos-avisados`).
  - **Relatórios → Chamados das salas** (equipe, coordenação e administrador), no período do filtro: abertos, resolvidos, fechados, % assumidos e resolvidos no prazo, tempo médio para assumir e resolver (em tempo de aula) e tabelas por sala e por tipo.
  - O e-mail de chamado novo traz o "Assumir até".
- **Migração 0041** (`prazos_dos_chamados`): campos novos em `Chamado` (`prazo_assumir`, `prazo_resolver`, `assumido_em`, `pausado_em`) e em `Configuracao` (3 prazos), situação "Aguardando"; preenche `assumido_em` dos chamados existentes pelo histórico (os prazos deles ficam vazios). Caminho de volta sem perda.
- Testes: `test_sla.py` (20) e o aviso de atraso no teste de ponta a ponta.

### Corrigido
- **Contador vermelho do sininho piscava a cada troca de página**: começava escondido e só aparecia quando a busca dos avisos respondia (400 ms depois). Agora o último número fica guardado na aba (por conta) e aparece na hora; a busca corrige se mudou. Teste de ponta a ponta novo.

## [0.88.0-alfa] - 2026-12-01

### Adicionado
- **Painel de controle** (`/painel-de-controle/`): os chamados das salas passam a ficar dentro dele.
  - **Botão azul no menu** ("Painel de controle", com o número de chamados em aberto), no lugar do link "Chamados". Aparece para a equipe de Tecnologia Educacional, a coordenação e o administrador.
  - **Resumo no topo**: abertos, em atendimento, impedindo a aula e resolvidos hoje.
  - **Atualização em tempo real** (`painel_controle.js`): a cada 20 segundos busca o resumo e a lista (cabeçalho `X-Painel-Parcial`, mantendo os filtros) e troca na página sem recarregar. Chamado novo fica destacado, com o aviso "Chegou 1 chamado novo" e o número no título da aba. O número do botão azul também muda sem recarregar. Aba escondida não busca; ao voltar, atualiza na hora. Sem conexão ou com a sessão vencida, avisa no rodapé do painel em vez de trocar o conteúdo.

  - **Som e notificação em todas as páginas** (`chamados_alerta.js`, carregado só para quem vê os chamados): a cada 20 segundos consulta `api/chamados-novos/?desde=N` (só números: em aberto, maior nº e até 5 novos em aberto) e atualiza o número do botão azul. Com "Ativar som e notificação" ligado (botão no painel, guardado em `alertas-chamados`), toca dois bipes do Web Audio (sem arquivo) e mostra uma notificação do computador ("Chamado novo", com nº, sala e tipo; clicar abre o painel), também com a aba em segundo plano. O maior nº avisado fica em `chamados-maior-visto`: várias abas e troca de página não repetem o aviso. Sem a licença de notificar, fica só o som, que volta no primeiro clique da página (regra dos navegadores).
  - No painel, a lista se atualiza logo depois de cada consulta do aviso global (evento `chamados:verificados`), um pedido de cada vez.

### Alterado
- Formulário do QR: saiu o texto de ajuda "Nome informado no formulário" embaixo do campo Professor (era para a equipe).
- `/chamados/` virou **Meus chamados**, só do professor; quem vê todos é levado ao Painel de controle (com os mesmos filtros). O detalhe do chamado volta para o painel.
- Testes: 7 novos em `test_chamados.py` e um de ponta a ponta (chamado novo aparece no painel sem recarregar).

## [0.87.0-alfa] - 2026-12-01

### Adicionado
- **Chamados das salas de aula** (exceção ao congelamento, decidida pelo administrador; regras em `docs/REGRAS.md`, "Chamados das salas de aula"):
  - **Configurações → Salas de aula** (aba nova): cadastro das salas, separado dos ambientes (não aparecem nas reservas). Cria várias de uma vez, um nome por linha; renomear não muda o QR; desativar e reativar.
  - **QR por sala** (`/s/CODIGO/`, código de 8 letras): placa de cada sala, **Imprimir todas as placas** (uma por página, só as ativas) e **Gerar novo QR** (a placa antiga para de funcionar).
  - **Formulário sem login**: professor (com login, já preenchido), tipo, o que aconteceu e se impede a aula; avisa o tipo dos chamados já abertos na sala, sem mostrar quem abriu.
  - **Contra abuso**: 20 por hora e 60 por dia da mesma rede (`CHAMADOS_MAX_POR_HORA` / `CHAMADOS_MAX_POR_DIA`), campo isca contra robôs, rede guardada embaralhada (HMAC com a `SECRET_KEY`), exclusão e bloqueio da rede pelo administrador (no registro de segurança, tipo novo "Chamado excluído ou rede bloqueada").
  - **Chamados** (menu principal da equipe, do administrador e da coordenação): filtros por situação, sala e tipo; em aberto, o que impede a aula vem primeiro. Detalhe com assumir, resolvido (com o que foi feito), fechar sem resolver (com motivo), reabrir, recado e o histórico.
  - **Grupo "Tecnologia Educacional"** (criado pela migração): atende os chamados. A coordenação só vê; o professor vê os que abriu com login ("Meus chamados" no menu do usuário) e recebe e-mail quando o chamado é concluído. A equipe recebe um e-mail por chamado novo (com o grupo vazio, os administradores).
- **Migração 0040** (`chamados_salas`): tabelas novas `SalaDeAula`, `Chamado`, `HistoricoChamado` e `RedeBloqueada`, o grupo e o novo tipo do registro de segurança. Não muda nenhuma tabela existente; o caminho de volta apaga as tabelas e o grupo.
- Testes: `test_chamados.py` (31) e um de ponta a ponta no celular (abrir um chamado pelo QR sem login).

## [0.86.4-alfa] - 2026-12-01

### Alterado
- **Configurações → Ambientes:** o formulário fixo no topo saiu. O botão **+ Novo ambiente** (no cabeçalho da lista) e o **Editar** de cada linha abrem o formulário num card por cima da página. O card também abre por `?novo=1` e quando o envio volta com erro. Na edição, fechar ou cancelar volta para a lista.

## [0.86.3-alfa] - 2026-12-01

### Alterado
- **"Fazer check-in" e "Não utilizado"** no lugar de "Usei" e "Não usei", em todas as telas: botões de uso, card "Confirme o uso" ("Fazer check-in em todas"), QR da porta ("Fazer check-in", "Check-in feito às…"), mensagens, Agenda clássica e legenda da Semana ("Não utilizado"), Histórico (filtros e atalho) e Relatórios ("Com check-in", "Não utilizadas por professor"). Os valores no banco não mudam (`USOU` / `NAO_USOU`).
- **Migração 0039** (`rotulos_check_in`): só os rótulos do campo `uso` e o texto de ajuda da configuração; nenhum dado muda.

## [0.86.2-alfa] - 2026-12-01

### Alterado
- **Configurações → Regras:** saiu o parágrafo "Regras de reserva que valem para todos…" abaixo das abas; fica só a linha "Última alteração".

## [0.86.1-alfa] - 2026-12-01

### Corrigido
- **Arrastar na Agenda em grade não movia a reserva.** O arraste funcionava, mas a confirmação usava a caixa do navegador (`window.confirm`). Quando o navegador a bloqueia (como no painel do app, ou depois de "impedir esta página de abrir caixas"), ela responde "não" sozinha, sem aparecer. Agora a confirmação é a janela "Mover a reserva?" do sistema, também usada no "Mover mesmo assim" (turma ou professor já em outro lugar).
- Teste novo: nenhum template tem comentário `{# #}` em várias linhas (que aparecia como texto na página), e nenhum script usa `window.confirm`.

## [0.86.0-alfa] - 2026-12-01

### Alterado
- **Aparência num botão de acessibilidade**, fixo no canto inferior direito; no celular, acima da barra de baixo. Ele abre o painel com modo escuro, alto contraste, modo compacto e tamanho da letra, que fecha com Esc, outro clique ou clicando fora. A Aparência saiu do menu do usuário e continua em Meu perfil. Os interruptores mudaram de sufixo: `-menu` virou `-flutuante`.

## [0.85.2-alfa] - 2026-12-01

### Corrigido
- **Reservas: as sugestões da busca abriam fora da caixa.** A lista do navegador (datalist) abria deslocada. Agora a lista é do próprio sistema (`reservas.js`):
  - fica logo embaixo da caixa, com a mesma largura;
  - mostra até 8 turmas e ambientes, os que começam com o texto primeiro, e o segmento (ou "Ambiente") à direita;
  - setas e Enter escolhem, Esc fecha, e o clique também escolhe;
  - escolher já filtra a lista.

## [0.85.1-alfa] - 2026-12-01

### Alterado
- **Aviso "Aula agora" do Início** é só aviso: saiu o botão "Estou aqui (Usei)".
  - A coordenação e o administrador (quem cuida dos laboratórios e espaços) veem todas as aulas acontecendo agora, uma linha por ambiente, com horário, turma, aula, professor e quanto falta para terminar.
  - O professor continua vendo só as próprias ("Sua aula agora").
  - Um único "Ver na Agenda" fica no topo do aviso.

## [0.85.0-alfa] - 2026-12-01

### Adicionado
- **Início: "Sua aula agora".** Durante uma aula da própria pessoa (do início ao fim do horário), um destaque abre o topo do Início. Ele mostra o selo "Agora" pulsando (sem animação para quem pede menos movimento), o horário, o ambiente, a turma e a aula, e quanto falta para terminar. Traz também o botão "Estou aqui (Usei)" (ou "Uso confirmado") e "Ver na Agenda". Com duas aulas ao mesmo tempo, aparecem as duas. Fora do horário de aula, o Início fica igual. Só as reservas da própria pessoa (`_aulas_agora` em `views/reservas.py`).

## [0.84.1-alfa] - 2026-12-01

### Alterado
- **Card "Confirme o uso"** (obrigatório ao entrar) aparece no meio da tela, na vertical, em vez de colado no topo. As outras janelas continuam no topo, porque podem ser altas.

## [0.84.0-alfa] - 2026-11-30

### Corrigido
- **Linha "agora" da Agenda sumia.** Ela só aparecia enquanto a aula ainda aceitava reserva. Com "bloquear ao iniciar" ligado não aparecia nunca, e sem ele sumia nos últimos 15 minutos (a linha ia para os passados recolhidos). Agora a grade tem o campo `agora` (aula acontecendo), separado de `em_andamento` (já começou e ainda aceita reserva). A linha "agora" vale do início ao fim da aula, no Dia e na página sem login, e nunca fica recolhida nem conta como passada.

### Alterado
- **"Livre · já começou"** deixou de ser amarelo: usa o verde do livre com uma pulsação leve (sem animação para quem pede menos movimento no sistema).

## [0.83.6-alfa] - 2026-11-30

### Alterado
- **Agenda do dia:** a sigla do dia da semana na caixa da data ("– Seg") ficou mais suave: peso normal em vez de negrito, ainda na cor suave.

## [0.83.5-alfa] - 2026-11-30

### Alterado
- **Agenda do dia:** "Selecionar vários horários" e "Mostrar passados" ficam na mesma linha da lotação do dia, ao lado do próximo livre (`.topo-grade`). No computador, a lotação não quebra linha; numa tela estreita, os botões passam para a linha de baixo.

## [0.83.4-alfa] - 2026-11-30

### Alterado
- **Sigla do dia da semana dentro da caixa da data** da Agenda do dia, depois de um traço ("02/12/2026 – Qua"), no computador e no celular; o nome inteiro aparece ao passar o mouse. O ícone do calendário fica no fim da caixa, e clicar em qualquer parte dela abre o calendário (`showPicker`).

## [0.83.3-alfa] - 2026-11-30

### Alterado
- **Agenda no celular:** Dia · Semana · Mês fica na mesma linha do título "Agenda" (no Dia, na Semana, no Mês e na Clássica); o subtítulo, a data e o ambiente vêm embaixo, na largura toda. No Dia, o subtítulo (dia · ambiente) some no celular, porque repete a data e o ambiente escolhidos logo abaixo. No computador nada muda.
- **Sigla do dia da semana** (Seg, Ter...) à direita do campo de data da Agenda do dia, no computador e no celular; o nome inteiro aparece ao passar o mouse.

## [0.83.2-alfa] - 2026-11-30

### Alterado
- **Legenda da Agenda no rodapé do quadro da grade**, separada por uma linha: as cores à esquerda e as dicas à direita (no celular, uma embaixo da outra). Antes ficava solta embaixo do quadro, com as dicas ocupando linhas inteiras.
- **Celular:** "Selecionar vários horários" não aparece; um toque num horário livre já reserva. A barra acima da grade some quando fica vazia.

## [0.83.1-alfa] - 2026-11-30

### Alterado
- **Agenda do dia:** saiu o "N livres" do cabeçalho de cada ambiente, que volta a mostrar só o nome. A lotação do dia e a ocupação por turno continuam.

## [0.83.0-alfa] - 2026-11-30

### Alterado
- **Agenda do dia: nova disposição** (mesmas cores e tipografia).
  - O topo virou uma barra só: data (‹ data › Hoje) e ambiente à esquerda; Dia · Semana · Mês, Grade · Clássica e o menu ⋯ (Modo TV e Imprimir) à direita. O seletor de período foi para `partials/seletor_periodo.html`, também usado na Semana e no Mês.
  - Acima da grade aparecem a lotação do dia (ocupados/total, sem contar os ambientes indisponíveis, com uma barrinha) e o próximo horário livre (`resumo_do_dia` em `views/agenda.py`).
  - Na Grade, cada coluna mostra quantos horários livres o ambiente ainda tem, e cada faixa de turno mostra quantos estão ocupados.
  - A reserva ocupa duas linhas: turma · aula na primeira, professor na segunda. O "Alterar ›" saiu, e o bloco inteiro continua sendo o link.

## [0.82.1-alfa] - 2026-11-30

### Alterado
- **Semana da Agenda: mini grade maior.** Os quadradinhos ficaram mais altos (1,6rem) e as letras maiores (horários, siglas, turnos, lotação e o dia). Cada horário ocupado mostra a turma dentro dele, só para quem vê os dados daquela reserva; para os outros fica só a cor. Nomes compridos terminam em "…" e aparecem inteiros ao passar o mouse. A API manda a turma como 5º campo de cada item de `ocupacao`, vazio quando a pessoa não vê os dados.

## [0.82.0-alfa] - 2026-11-30

### Alterado
- **Semana da Agenda em mini grade.** Cada dia é uma grade pequena: horários nas linhas (Manhã, Tarde e, se ligada, Noite) e ambientes nas colunas (LAB, SAL, ANF; o nome inteiro aparece no título).
  - Cada quadradinho tem a cor do estado: livre, ocupado, minha reserva, Não usou e Encerrado.
  - A ocupação é de todos, mesmo em "Meus". Os detalhes ao passar o mouse seguem a permissão: para o professor, a reserva do colega aparece como "Reservado", e o "Não usou" dela não é mostrado.
  - No topo de cada dia, a lotação (ocupados/total) e uma barrinha, que fica laranja a partir de 80%.
  - Os dias que já passaram ficam apagados.
- **Fim de semana fechado** (os dias da semana fechados nas Configurações) vira uma faixa estreita.
- **Lista enxuta** como alternativa (troca Grade · Lista, guardada no navegador): uma reserva por linha, com o ambiente abreviado, uma bolinha da cor do ambiente e a cor do estado; mostra 8 reservas e "+N mais".
- No celular, a semana mostra dois dias por linha e esconde o fim de semana fechado.
- A API do calendário (`api/calendario/`) passa a devolver `ocupacao`, e a página passa a trazer `grade` (horários e ambientes); os itens ganham `ambiente_id` e `estado`.

## [0.81.0-alfa] - 2026-11-30

### Adicionado
- **Agenda clássica: "Encerrado" nas aulas usadas.** Depois que a aula termina, uma reserva marcada como "Usei" aparece com o título "Encerrado" e o bloco apagado, como os horários que já passaram, mas com Prof., Turma e Aula à vista. Para o professor, a reserva usada de um colega também vira "Encerrado". Uma aula que terminou sem resposta continua "Ocupado". Passar o mouse no título mostra quando o uso foi marcado.

## [0.80.0-alfa] - 2026-11-30

### Corrigido
- **Nome do professor nas reservas acompanha o nome da conta.** Cada reserva guarda o nome do dono (campo `professor`); trocar o nome em Usuários e grupos ou em Meu perfil não mudava as reservas já feitas, e a Agenda mostrava o nome antigo. Agora:
  - um sinal (`sinais.atualizar_nome_nas_reservas`) atualiza todas as reservas da pessoa quando o nome, o e-mail ou o login mudam, inclusive as que já aconteceram;
  - um save que não mexe no nome, como o último acesso no login, não faz nada;
  - o histórico de alterações continua como estava.
- **Migração 0038** (`nome_do_professor_nas_reservas`): acerta o nome nas reservas que já existem. Só faz updates e roda em SQLite e MySQL. O caminho de volta não faz nada, porque não há como voltar aos nomes antigos. **Faça backup antes de migrar.**

## [0.79.0-alfa] - 2026-11-30

### Adicionado
- **Agenda clássica: "Não usou" em vermelho.** Uma reserva marcada como "Não usei" aparece com o bloco em vermelho e o título "Não usou" no lugar de "Ocupado"; passar o mouse mostra quando foi marcada. A coordenação e o administrador veem em todas as reservas; o professor, só nas próprias. A reserva de um colega continua só "Ocupado".

## [0.78.0-alfa] - 2026-11-30

### Alterado
- **Cancelar uma aula que já terminou registra "Não usei"** em vez de apagar a reserva. Vale para "Cancelar horário" (coordenação e administrador) e para o cancelamento em lote.
  - A reserva continua no histórico com `uso = NAO_USOU`, a data e quem marcou.
  - Alterações de reservas mostra a linha como "Alterada", com "Cancelada depois da aula: registrada como Não usei".
  - Não há "Desfazer" (para mudar, use Usei / Não usei).
  - Num lote ou numa série com reservas que ainda não terminaram, essas continuam sendo excluídas, como antes.
- Reservas (lista e cards): as aulas que já terminaram mostram a etiqueta "Usei" ou "Não usei". Uma aula já marcada como "Não usei" não mostra mais o botão de cancelar.

## [0.77.2-alfa] - 2026-11-30

### Corrigido
- **Agenda clássica: as sugestões de Prof. e Turma abrem logo abaixo da célula.** A lista do navegador (datalist) abria deslocada, fora da célula. Agora a lista é do próprio sistema:
  - fica presa embaixo da célula que está sendo digitada, com a mesma largura;
  - mostra primeiro os nomes que começam com o texto digitado, depois os que o contêm;
  - setas para cima e para baixo marcam uma sugestão, e Enter ou Tab escolhem (Enter já passa para o próximo campo);
  - o clique também escolhe;
  - Esc fecha a lista, e um segundo Esc desiste da célula;
  - funciona com leitor de tela (combobox).

## [0.77.1-alfa] - 2026-11-30

### Corrigido
- **Agenda clássica: a célula não cresce ao clicar.** O campo ocupa só o espaço do texto, sem borda, fundo, altura ou seta próprios, e o contorno azul fica na própria célula. O bloco mantém a mesma altura antes e depois do clique.

## [0.77.0-alfa] - 2026-11-30

### Adicionado
- **Agenda clássica: o administrador digita o professor** na célula Prof., com a lista de sugestões dos professores ativos. A reserva fica no nome dele, que recebe o aviso por e-mail, e o histórico registra "Em nome de". Em branco, fica no nome do próprio administrador. Para os outros papéis, Prof. continua sendo a própria pessoa (o campo "para" é ignorado).
- **Sugestões no hover**: passar o mouse (ou o foco) num horário livre mostra, apagados, o seu nome em Prof. e a turma da sua última reserva em Turma (se for do ano da data). Com a Turma em branco, vale a sugestão. As sugestões também aparecem como texto de exemplo dentro dos campos.
- Prof. e Turma aceitam o começo do nome, se só um combinar.

## [0.76.0-alfa] - 2026-11-30

### Adicionado
- **Agenda clássica como numa planilha.** Num horário Livre, clicar em Turma ou Aula transforma a célula em campos. Também dá para chegar pelo teclado e apertar Enter (ou F2), ou simplesmente começar a digitar. Como funciona:
  - Turma com a lista das turmas do ano da data (só as ligadas à conta, para quem tem);
  - Enter na Turma passa para a Aula, Enter na Aula grava e desce para o próximo horário livre da coluna, Esc desiste;
  - as setas para cima e para baixo andam entre as células;
  - sair da célula com as duas preenchidas também grava.
- Gravada, a célula vira "Ocupado · você", sem recarregar a página. Erros (turma não encontrada, horário ocupado nesse meio-tempo, horário que já começou, turma em outro ambiente no mesmo horário) aparecem na própria célula.
- Endereço novo `agenda/reserva-rapida/` (POST, JSON). Ele usa o mesmo `AgendamentoForm` da janela de nova reserva, sempre em nome de quem digita, e registra o histórico e o aviso por e-mail como a janela.

## [0.75.0-alfa] - 2026-11-30

### Adicionado
- **Check de uso pelo QR da porta**. Quem escaneia o QR (`/a/CODIGO/`) com login e tem uma reserva sua naquele ambiente acontecendo agora vê a página "Sua aula agora", com o botão **Estou aqui (Usei)**. É o mesmo "Usei" de sempre. Detalhes:
  - abrir a página não marca nada: é preciso o toque;
  - já marcada, a página mostra "Uso confirmado às HH:MM";
  - até 15 minutos antes, a página mostra a aula e avisa que o check abre quando ela começar;
  - fora disso, a porta continua abrindo a Agenda do ambiente.
- Sem login, "Entrar" da página pública aberta pela porta (e o login pedido quando ela está desligada) volta para a porta, e não mais direto para a Agenda.
- Placa do QR: o texto convida o professor a escanear na hora da aula.

### Alterado
- **Agenda: nomes dos ambientes presos ao rolar** (computador e tablet). O cabeçalho da grade fica logo abaixo do topo. O `base.js` mede a altura do topo (`--altura-topo`). No celular, a grade continua rolando para o lado como antes.

## [0.74.4-alfa] - 2026-11-27

### Alterado
- **Rodapé da janela "Editar reserva" numa linha só**: o resumo em etiquetas, "Cancelar horário", "Cancelar" e "Salvar alterações" ficam lado a lado (antes "Salvar alterações" caía sozinho numa segunda linha). As etiquetas do resumo quebram dentro do espaço que sobra. Em telas estreitas (até 760px), continua como antes.

## [0.74.3-alfa] - 2026-11-27

### Alterado
- **Rodapé do Modo TV mais curto**: só "Atualizado às HH:MM" (saíram "atualiza sozinho a cada minuto" e o nome do sistema). O painel continua se atualizando a cada minuto.

## [0.74.2-alfa] - 2026-11-27

### Alterado
- **Modo TV: nomes dos ambientes fixos na rolagem**. O cabeçalho da grade fica preso logo abaixo do topo (o painel.js mede a altura do topo). No celular, o topo do painel (alto ali) rola junto e só os nomes ficam presos, no alto da tela.

## [0.74.1-alfa] - 2026-11-27

### Alterado
- **Modo escuro do Modo TV é opcional**: o painel segue o tema do sistema (claro por padrão, ou o que a pessoa escolheu) e ganhou o botão da lua/sol no topo, ao lado de "Tela cheia", que troca ali mesmo. É a mesma escolha do resto do sistema (fica guardada no navegador). O tema claro tem as mesmas cores de destaque, em fundo claro.

## [0.74.0-alfa] - 2026-11-27

Sem migração.

### Alterado
- **Modo TV redesenhado**: tema escuro próprio (o mesmo para todos, independente do tema de quem abre), letras maiores para ler de longe, cabeçalho de cada ambiente em cartão, "Livre" discreto com um ponto verde e o ocupado em cartão com a turma em destaque e o professor (a coordenação; para os outros, só "Ocupado").
- **O momento no topo**: o horário de agora com uma barra de quanto da aula já passou, quantos ambientes estão livres agora e quantas reservas há hoje.
- A linha de agora ganha o selo "AGORA" e um brilho; as que já passaram ficam apagadas e mais baixas. Em tela cheia, os botões Voltar e Tela cheia somem com o mouse parado (e o cursor também).
- O rodapé diz a hora da última atualização.

### Corrigido
- **"Agora" no Modo TV** apontava para o próximo horário quando a aula já tinha começado (com "bloquear o horário quando a aula começa", a aula em andamento conta como encerrada para reservar). Agora o destaque é a aula que está acontecendo.

## [0.73.1-alfa] - 2026-11-27

### Alterado
- **Saiu o card "Como reservar"** do Início (aparecia para quem nunca reservou): o passeio de boas-vindas (tutorial) já explica o mesmo. O Início começa direto pelo card Hoje. Saíram também o código de "dica que aparece uma vez" e o estilo do card, que só ele usava.

## [0.73.0-alfa] - 2026-11-26

Sem migração.

### Alterado
- **Filtro do Histórico**: à vista ficam a busca e os filtros rápidos (Últimos 7 dias, Este mês, Mês passado e os novos **Sem resposta** e **Não usei**); De / Até, Ambiente, Turno, Segmento, Uso e Professor ficam em **Mais filtros (N)**, que abre sozinho quando algum está ligado. No celular, a lista já aparece na primeira tela.
- **"Filtrando por"**: cada filtro ligado aparece com um × para tirar só ele.
- O título da lista mostra quantas sobraram do total ("5 de 47 reservas").
- As datas vão até hoje; "De" depois de "Até" é trocado em vez de dar lista vazia.

### Corrigido
- Os filtros rápidos do Histórico não acompanhavam a busca automática: depois de digitar, clicar num período perdia o texto digitado. Agora são trocados junto com a lista.

## [0.72.0-alfa] - 2026-11-26

Sem migração.

### Alterado
- **Agenda e Calendário numa página só** (`/disponibilidade/`), com o seletor **Dia · Semana · Mês** no topo. Dia é a grade de sempre (Grade / Clássica, Modo TV, Imprimir, reservar com um clique); Semana e Mês (`?periodo=semana` / `?periodo=mes`) são o antigo Calendário, com Meus / Todos para a coordenação.
- Na Semana e no Mês, clicar num dia abre a **grade daquele dia** (antes abria a janela de reserva direto, sem mostrar o que estava livre). O painel de detalhes do dia saiu: a grade mostra tudo.
- O endereço antigo `/calendario/` leva ao Mês da Agenda (mantém `mes` e `todos`; `?visao=semana` vai para a Semana).
- Menu do topo sem "Calendário"; na barra do celular, o lugar dele volta a ser do **Histórico**.
- Semana e Mês mostram o total de reservas do período no cabeçalho; os totais de hoje e geral ficam no Início.

## [0.71.1-alfa] - 2026-11-26

Rodada de QA na produção simulada: varredura de todas as páginas em cada papel (professor, coordenação, administrador, sem grupo e visitante), no computador e no celular, e 55 verificações de fluxos (reservar, alterar, cancelar e desfazer, busca, lote, série em nome de outro, exportações, dias sem aula, usuários, "Ver como", login, senha, cadastro, QR). Nenhum erro 500 nem de JavaScript; nenhuma página mais larga que o celular; nenhuma ação que muda dados aceita GET.

### Corrigido
- **"Limpar" na busca automática** (Reservas, Histórico, Alterações de reservas, Segurança, Turmas e Usuários): ao digitar, a lista mudava mas o botão "Limpar" não aparecia; ao apagar a busca, ele continuava na tela. Agora é trocado junto com a lista.
- **Legenda dos horários no modo escuro**: o quadradinho de "Ocupado" quase não aparecia.
- **Logo do topo** sem nome para o leitor de tela (a imagem tinha texto alternativo vazio e o texto "Agendamentos" fica escondido no computador). Agora é "FESFX", com a dica "Ir para o Início"; o texto alternativo do painel da TV dizia "FSFX".

## [0.71.0-alfa] - 2026-11-26

Sem migração.

### Alterado
- **A página `/` virou "Início"**: saudação, horários guardados da lista de espera, "Como reservar", card Hoje, "Confirme o uso", os números e as **próximas 5 reservas**, com **Ver todas as reservas**. Os números abrem a página Reservas já filtrada.
- **Nova página "Reservas" (`/reservas/`)**: só as reservas, com a busca, os filtros rápidos, "Mais filtros", a lista completa ("Carregar mais", Cards / Lista) e as ações em lote do administrador. Também tem "+ Nova reserva", "Meus / Todos" e o menu de três pontos.
- A nova reserva funciona nas duas páginas e volta para a mesma página depois de criar (com a reserva nova em destaque); "Repetir" abre na própria página.
- Menu do topo: **Início** e **Reservas**. Barra do celular: Início, Reservas, "+", Agenda e Calendário (o Histórico fica no menu ☰).
- O passeio de boas-vindas aponta a página Reservas no lugar da busca; os links de Ambientes ("reservas futuras"), Histórico e Repetir a semana levam à página Reservas.
- Código: a janela de nova reserva ficou em `_formulario_nova` (views/reservas.py), o topo em `partials/acoes_reservas.html` e a lista vazia em `partials/lista_vazia.html`. "Limpar filtros" também tira o "Com observação".

## [0.70.0-alfa] - 2026-11-26

### Alterado
- **"Excluir" a reserva virou "Cancelar horário"** em tudo o que a pessoa vê: o ícone da lixeira (cards e lista), o botão da janela de alterar, a janela e a página de confirmação, o "Solte para cancelar" do deslizar no celular, as ações em lote ("Cancelar horários"), as mensagens ("Horário cancelado.") e o e-mail ao dono ("Horário cancelado"). Na confirmação, o botão de fechar passou de "Cancelar" para "Voltar", para não confundir com "Cancelar horário".
- Continua igual: o código, os endereços, o histórico de Alterações de reservas ("Excluída") e a exclusão de turmas, segmentos e dias sem aula.

## [0.69.3-alfa] - 2026-11-25

### Corrigido
- **Abas de Configurações em tela estreita**: ao abrir "Backup e administração", a aba "Segurança" ficava fora da tela, sem sinal de que existia (a barra rola de lado e não mostra barra de rolagem). Agora a aba atual fica no meio, com as vizinhas à vista, e a borda do lado que ainda tem abas esmaece.

## [0.69.2-alfa] - 2026-11-25

### Alterado
- **Reservas no celular:** a busca e os filtros rápidos somem quando a lista está vazia e não há filtro ativo. Com reservas só no passado, ela aparecia e ocupava a tela à toa (as antigas ficam no Histórico). No computador nada muda.

## [0.69.1-alfa] - 2026-11-25

### Corrigido
- **Lista vazia em Reservas** dizia "Você não tem reservas futuras" também para quem via as reservas da escola ("Todos"). Agora: "Nenhuma reserva futura na escola" ou "Você não tem reservas futuras", conforme o que se vê; com filtro, continua "Nada corresponde aos filtros" e "Limpar filtros".

### Alterado
- A lista vazia não repete o "+ Nova reserva" do topo: oferece **Ver horários livres na Agenda**.
- No computador, o horário do card Hoje que é o "Próximo livre" ganha um contorno.

## [0.69.0-alfa] - 2026-11-25

Sem migração.

### Alterado
- **Horários** na nova reserva: livre com borda sólida verde, escolhido azul, ocupado cinza riscado e com listras, já passou cinza; legenda curta ao lado de "Horário".
- **Motivo do horário indisponível**: tocar (ou passar o mouse) mostra por quê, embaixo dos horários: "já passou", "sua reserva", "reservado", "guardado para a lista de espera" ou o bloqueio do ambiente. A coordenação e o administrador veem quem reservou; o professor continua vendo só "reservado" nas reservas dos colegas. A API `api/horarios-ocupados` passa a mandar `motivos`.
- **Turma** num campo de busca único (combobox): abre a lista ao tocar, filtra ao digitar, setas e Enter escolhem, Esc fecha. O `<select>` continua no formulário (escondido) e é o que vai no envio; sem JavaScript, aparece como antes.
- **Disposição em duas colunas**: Data e Ambiente em cima; Horários à esquerda e Turma e Aula à direita.
- **Aula** com exemplo no campo ("Ex.: Matemática, Reunião pedagógica").
- **Resumo do rodapé** em etiquetas e com o que falta ("Falta: turma e aula"). O botão de confirmar continua ligado: o servidor mostra o erro em cada campo.
- Dia da semana ao lado da data com mais contraste.

## [0.68.1-alfa] - 2026-11-25

### Alterado
- **Ajuda do horário** na nova reserva: em vez da linha de texto, um ícone "?" ao lado de "Horário" abre a dica ao passar o mouse ou ao tocar (o leitor de tela lê junto com o botão).

## [0.68.0-alfa] - 2026-11-25

Sem migração.

### Alterado
- **Janela de nova reserva** (e a de alterar): topo e rodapé presos, só o meio rola, então o botão "Confirmar reserva" fica sempre à vista. Acima dele, um **resumo** que acompanha o preenchimento ("Quarta, 25/11 · 08:40 e 09:50 · Anfiteatro · Turma 64").
- **Data**: dia da semana escrito ao lado do rótulo e atalhos "Hoje", "Amanhã" e "+1 semana". "Amanhã" pula os dias em que a escola fecha (e mostra o nome do dia), e os atalhos respeitam o limite de dias à frente.
- **Turma**: as cinco que a pessoa mais usou aparecem primeiro ("Suas mais usadas"), e um campo filtra a lista pelo que for digitado, sem acento nem maiúscula; com filtro, a primeira que sobra já fica marcada.
- **Horário**: a ajuda diz que dá para escolher vários; saiu o selo do turno, que repetia o título do grupo.
- **Administrador**: "Professor" é o primeiro campo, e a repetição fica recolhida em "Repetir esta reserva" (aberta quando já há repetição ou erro nela).
- **Celular**: a janela ocupa a tela inteira e os botões de horário têm 44 px de altura.

## [0.67.0-alfa] - 2026-11-24

**Exige `python manage.py migrate`** (migração 0037, que só acrescenta uma coluna). Faça o backup do banco antes, como sempre.

### Adicionado
- **Observação da reserva**: ao reservar ou editar, o professor pode escrever o que vai precisar (projetor, programa instalado, fones...), até 300 caracteres. Aparece no cartão e na lista de Reservas, na Agenda (Grade e Clássica), na janela da reserva, no lembrete da véspera, no arquivo de calendário e na planilha. Só o dono, a coordenação e o administrador veem; para os outros professores continua "Reservado".
- **Filtro "Com observação"** em Reservas, para a coordenação e o administrador (junto com "Hoje", mostra o que preparar no dia). A busca também procura na observação.
- Repetir, Repetir a semana, séries, Desfazer e arrastar na Agenda levam a observação junto; mudar a observação fica em Alterações de reservas.

### Corrigido
- **"Desfazer" às vezes dizia que o prazo tinha acabado** segundos depois de excluir. O que podia ser desfeito ficava na sessão, que é regravada inteira a cada pedido; um pedido ao mesmo tempo (o sininho, por exemplo) apagava o "Desfazer". Agora fica no cache do servidor, por pessoa.

### Qualidade do código
- `views/reservas.py` (727 linhas) dividido em `reservas.py`, `card_hoje.py`, `alterar.py` e `pendencias.py`, sem mudar nenhuma função.
- **ruff** (`ruff.toml`) procura imports e nomes sem uso; roda no GitHub junto com os testes. 9 imports sem uso removidos.
- 6 testes de ponta a ponta novos (agora 15): Calendário, "Avise-me se liberar", turma nova, bloqueio de ambiente e observação com arrastar na Agenda.
- Os testes limpam o cache antes de cada um (um teste dependia do cache deixado por outro); o de consultas da página pública mede como em produção, com o cache vazio e cheio.

## [0.66.0-alfa] - 2026-11-24

Sem migrações. As placas já impressas continuam valendo: o endereço do QR (`/a/CODIGO/`) é o mesmo, só muda para onde ele leva.

### Alterado
- **QR da porta abre os horários sem login**: quem escaneia sem estar logado vai para a página Horários dos ambientes, já no ambiente da porta, e vê o que está livre sem entrar ("Reservar" pede o login). Quem está logado continua indo para a Agenda do dia. Com a página sem login desligada em Configurações, o QR pede o login e leva para a Agenda, como antes.
- Texto da placa: "Aponte a câmera do celular para ver os horários livres deste ambiente. Para reservar, entre com sua conta."

### Corrigido
- Teste de ponta a ponta "excluir e desfazer" às vezes falhava ao conferir a tela antes de a página recarregar.

## [0.65.0-alfa] - 2026-11-19

Sem migrações.

### Alterado
- **Editar usuário**: a seção Turmas fica escondida quando o papel marcado é Administrador (ele sempre vê todas as turmas, e a lista tinha mais de cem caixas que não faziam efeito). Trocar o papel para Professor ou Coordenação mostra a seção na hora.
- Programa da tarefa diária remota: "já rodou hoje" aparece no registro como "Nada a fazer", não como falha.

## [0.64.0-alfa] - 2026-11-19

O PythonAnywhere passou a liberar tarefas agendadas só na conta paga, e a tarefa diária (backup, cópia por e-mail, lembretes, resumo de domingo e limpeza) parou de ter onde rodar. Sem migrações.

### Adicionado
- **Tarefa diária pelo computador da escola**: o programa `scripts/tarefa_diaria_remota.py`, agendado no Windows, chama uma vez por dia o endereço `/api/tarefas-diarias/` do site, que roda a tarefa. O endereço só responde com a chave `TAREFAS_CHAVE` do `.env` (sem ela, não existe), roda no máximo uma vez por dia e libera nova tentativa se der erro. Chave errada fica no registro de segurança. Passo a passo em `docs/TAREFA_DIARIA_REMOTA.md`.

## [0.63.0-alfa] - 2026-11-13

As seis perguntas que estavam em "Para decidir" no `docs/REGRAS.md` (9 a 14) foram decididas; quatro mudam o sistema. Sem migrações.

### Alterado
- **Coordenação na Agenda**: as reservas dos outros professores são clicáveis para a coordenação (Grade e Clássica), como já eram na página Reservas. Arrastar uma reserva alheia continua só com o administrador.
- **Painel de administração (`/admin/`) só para o administrador**: a coordenação abria o painel e via "Você não tem permissão para ver ou editar nada"; agora é levada ao login do sistema.
- **Lista de espera também quando a reserva muda de lugar**: ao trocar o dia, o horário ou o ambiente de uma reserva, o horário antigo é oferecido ao primeiro da fila, como já acontecia na exclusão. O dono da reserva não recebe a oferta do próprio horário.
- **Turmas do ano da data**: na nova reserva e na edição, a lista de turmas mostra só as do ano letivo da data escolhida. Ao trocar a data para outro ano, a lista troca junto e a turma escolhida é desmarcada. Sem turmas cadastradas nesse ano, aparecem todas.

### Decidido sem mudança
- O "Desfazer" não passa por cima de um horário já oferecido à lista de espera (pergunta 11).
- Marcar um dia sem aula no passado não apaga as aulas que aconteceram (pergunta 13).

## [0.62.0-alfa] - 2026-11-11

Revisão geral: simulação da coordenação e do visitante, leitura do código contra o `docs/REGRAS.md`, auditoria de acessibilidade, limpeza do CSS e os primeiros testes de ponta a ponta. Sem migrações.

### Corrigido
- **"Desfazer" e a lista de espera**: desfazer uma exclusão não passa mais por cima de um horário que a própria exclusão ofereceu a alguém da fila (antes a reserva voltava e o horário ficava prometido a duas pessoas). A mensagem explica o motivo.
- **Desativar conta liberando as reservas futuras**: cada reserva liberada fica em Alterações de reservas ("Conta desativada"); a pessoa sai das listas de espera e um horário guardado para ela passa para o próximo da fila.
- **Dia sem aula num dia que já passou**: só as reservas que ainda não terminaram são canceladas. Antes, as aulas que já tinham acontecido eram apagadas e os professores recebiam e-mail de cancelamento.
- **Leitor de tela lê a ajuda dos campos**: o texto de ajuda de cada campo ganhou o `id` que o campo já apontava (`aria-describedby`), em todos os formulários.
- **Contraste no tema escuro**: texto escuro sobre as cores de destaque na página atual da paginação, no filtro ativo, no horário selecionado, no botão de perigo, no "agora" da Agenda e no "+" da barra de baixo (o branco dava contraste 2,7; o mínimo é 4,5).
- **Alvos de toque no celular**: número da reserva, "Mais filtros", "ver datas" e os interruptores da Aparência com área de toque maior.
- Horário encerrado na Agenda e nos horários sem login diz "Encerrado" ao leitor de tela (antes só um traço).
- "Recuperar senha": o campo se chama "E-mail", como no resto do sistema.

### Adicionado
- **Testes de ponta a ponta** (`agendamentos/tests/test_e2e.py`): um navegador de verdade reserva pela Agenda, altera, exclui e desfaz, troca para o modo escuro, abre os turnos do card Hoje, usa o "+" no celular e entra como visitante. Usam o Playwright com o Edge ou o Chrome já instalados (`pip install -r requirements-dev.txt`); sem ele, são pulados. O GitHub Actions roda junto com os outros.
- `docs/REGRAS.md`: seis perguntas novas em "Para decidir" (9 a 14), cada uma com as opções e uma recomendação. As oito antigas, já decididas, foram para "Decisões já tomadas".

### Alterado
- `app.css`: índice com as seções no topo; saíram as regras de 6 classes que nenhuma tela usa e uma largura definida duas vezes. A aparência não mudou (estilos calculados comparados antes e depois).

## [0.61.0-alfa] - 2026-11-11

Páginas Reservas e Agenda mais limpas, principalmente no celular, e os ajustes de duas simulações de uso (professora e administrador) com as configurações de produção. Sem migrações.

### Alterado
- **Página Reservas mais enxuta**: a ajuda "Como reservar" vem antes do card Hoje; os números e a busca só aparecem para quem tem reservas; o título da lista diz de quem são ("Minhas próximas reservas" ou "Próximas reservas da escola"); o cabeçalho ficou numa linha.
- **Card Hoje** mostra só o turno atual, com o botão "Ver todos os turnos". Saiu o "Agenda completa" (cada ambiente tem o seu link).
- **Aula que já começou** aparece como "já começou", com borda tracejada amarela, no card Hoje e na Agenda (antes "em andamento").
- **Reservas no celular**: card Hoje compacto, horários com 40 px de altura, "próximo" no primeiro horário livre de cada ambiente, sem o botão "+ Nova reserva" repetido (fica o "+" da barra de baixo) e rodapé menor. A troca Cards / Lista só aparece quando há reservas.
- **Página Agenda**: cabeçalho só com o dia e o ambiente (as dicas foram para a legenda); hoje, os horários que já passaram começam escondidos, com o botão "Mostrar passados (N)"; na impressão aparecem todos.
- **Agenda no celular**: sem "Modo TV" e "Imprimir", Grade / Clássica só para quem está na Clássica, hora de início em destaque e horários livres com 44 px de altura.
- **Menu do usuário**: inicial do nome, papel, ícones e o grupo "Administração". O modo escuro saiu do topo e virou interruptor nesse menu; Configurações também fica nele.
- **Tabelas do administrador** (Usuários, Histórico, Alterações, Segurança) sem barra de rolagem própria: só a página rola. Alterações e Registro de segurança ficaram mais largas.
- **Turma salva** volta para a lista do segmento dela, na página em que está, com a linha destacada.
- Meu perfil: "Grupos" virou "Grupo".

### Corrigido
- Clicar no nome "Modo escuro", "Alto contraste" ou "Modo compacto" agora aciona o interruptor (antes só a chavinha funcionava).
- "Sáb" com acento em Reservas e no "Confirme o uso".
- Calendário: botões Mês / Semana sem o fundo e a borda padrão do navegador (ficavam cinza no modo escuro).
- Passeio de boas-vindas em tela média aponta o menu ☰ em vez de pular o passo da Agenda.
- Relatórios: filtros com largura mínima, sem cortar "Todos os ambientes".
- Plurais de verdade no lugar de "reserva(s)", "turma(s)" e parecidos, nas mensagens, no PDF e nos textos para leitor de tela.
- Bloquear um ambiente: a mensagem não erra mais o gênero ("Bloqueio salvo: Sala Invertida em 24/12/2026.").
- Configurações: o endereço dos horários sem login só vira link quando a opção está ligada (antes levava a uma página não encontrada).
- Legenda da Agenda no celular: só a dica de arrastar some (antes sumiam todas).

## [0.60.0-alfa] - 2026-11-04

Revisão de segurança com a lista de requisitos para Django e MySQL. A maior parte já estava atendida; o que faltava:

### Alterado
- **Senhas com Argon2**, o hash mais resistente a quem tentar adivinhar senhas a partir de uma cópia do banco. As senhas antigas continuam valendo e são convertidas no próximo login de cada pessoa. Nova biblioteca: `argon2-cffi` (o `pip install -r requirements.txt` da atualização já instala).
- **MySQL em modo estrito** também pela configuração do sistema: texto grande demais ou data inválida dão erro, em vez de serem cortados sem aviso.

### Adicionado
- **Endereço do admin configurável** (`ADMIN_URL` no `.env`; padrão `admin`), para os robôs que procuram `/admin/` não acharem.
- **Dependabot**: toda segunda-feira o GitHub confere se há versão nova das bibliotecas e abre um pull request com a atualização.
- **Análise do código (bandit)** a cada envio ao GitHub, junto com os testes: falha se aparecer padrão perigoso de gravidade média ou alta.
- Guia de publicação: "Mais segurança" (Force HTTPS e endereço do admin).

### Corrigido
- O programa de ligar os computadores só aceita endereço `http://` ou `https://` para o site.

## [0.59.0-alfa] - 2026-10-30

### Adicionado
- **Repetir a semana** (página Reservas, menu ⋯): mostra as suas reservas da semana passada no mesmo dia e horário desta semana (ou desta para a próxima). Cada linha diz se pode ser repetida e por quê não (já reservado, dia fechado, já passou, limite de dias, turma desativada). Você desmarca o que não quer e confirma.
- **Resumo da semana**: no domingo, cada professor recebe por e-mail as reservas da semana que começa, com o arquivo de calendário. Liga e desliga em Configurações; quem desligou o lembrete em Meu perfil não recebe.
- **Ambiente bloqueado sugere outro**: quando o administrador bloqueia um ambiente e reservas são canceladas, o e-mail de cada professor traz os outros ambientes livres no mesmo dia e horário, com o link para reservar.
- **Mapa de uso** em Relatórios (coordenação e administrador): horários × dias da semana, com a parte reservada de cada um e a cor mais forte quanto mais cheio, e a lista dos horários sem nenhuma reserva no período.
- **Backup por e-mail**: depois do backup diário, cada administrador recebe a cópia compactada (.zip), guardada fora do servidor. Acima de 15 MB vai só o aviso. Liga e desliga em Configurações; cada envio fica no registro de segurança.
- **/saude/**: endereço sem login que diz se o site e o banco estão no ar e há quantas horas foi o último backup (código 503 quando o banco cai), para um monitor como o UptimeRobot avisar.
- Guia de publicação: "Restaurar um backup" e "Saber se o site caiu".

### Alterado
- **Bloqueio de login por conta**: 5 senhas erradas bloqueiam só aquela conta naquela rede; 15 bloqueiam a conta de qualquer rede; a rede inteira só é bloqueada com 100 erros (antes, 20 erros de qualquer pessoa da escola travavam todo mundo). A senha certa zera a contagem da conta. Novos ajustes no `.env`: `LOGIN_MAX_POR_CONTA` e `LOGIN_MAX_POR_REDE`.
- "Ambiente bloqueado" em REGRAS.md agora diz o que o sistema já fazia: as reservas do ambiente nos dias bloqueados são canceladas, com e-mail.

### Verificado
- Índices do banco: com 25 mil reservas, todas as telas abrem em até 0,13 s; as consultas que percorrem a tabela inteira são as somas da escola toda e levam até 13 ms. Nenhum índice novo foi preciso.

## [0.58.0-alfa] - 2026-10-30

### Adicionado
Horários sem login no celular:
- **Dias em botões** no lugar do campo de data. São os próximos 14 dias em que a escola abre, cada um com quantos horários livres tem ("Ter 03/11 · 36 livres"). Fins de semana e feriados não aparecem, a não ser que seja o dia escolhido. O dia escolhido fica centralizado.
- **Próximo horário livre** no topo, com botão "Reservar". Em outro dia que não hoje, aparece "Primeiro horário livre".
- **Filtro de turno** (Todos · Matutino · Vespertino · Noturno). O sistema lembra a escolha naquele celular, e a contagem de cada cartão acompanha o filtro.
- **Barra presa no topo** ao rolar, com os dias, o turno e o botão de compartilhar.
- **Atualiza sozinha** a cada 3 minutos e ao voltar para a aba depois de 1 minuto fora. Só os dados são trocados: a página não pisca e não perde a rolagem. Embaixo aparece "Atualizado às HH:MM".
- **Compartilhar** (ícone): abre o menu de compartilhar do celular. No computador, copia o link.
- **Contagem guardada por 30 segundos** para todos os visitantes (menos consultas no servidor). A contagem é feita com poucas consultas, sem montar a grade de cada dia.

### Alterado
- No celular, o campo de data, as setas e o "Hoje" saem de vista, porque a faixa de dias faz o mesmo papel. As setas continuam funcionando para o deslizar do dedo. O seletor de ambiente ocupa a largura toda.

## [0.57.0-alfa] - 2026-10-30

### Alterado
- **Horários sem login no celular** (`/agenda-publica/`): em telas de até 640 px, a tabela dá lugar a um cartão por ambiente, no estilo do card "Hoje", com os horários livres em botões por turno ("09:50 agora", "10:40"...). Os ocupados aparecem como contagem ("· 2 ocupados") e os que já passaram somem. Com "Todos os ambientes", nada fica escondido à direita: antes a tabela passava da largura da tela e o terceiro ambiente só aparecia rolando para o lado.
  - Botões com 44 px de altura, bons para o dedo.
  - Deslizar o dedo para o lado troca o dia, como na Agenda.
  - O texto diz "escolha um horário livre", no lugar de "clique".
  - No computador, a tabela continua igual.

## [0.56.0-alfa] - 2026-10-29

Melhorias de segurança.

### Adicionado
- **Registro de segurança** (Configurações → **Segurança**, só o administrador): entradas no sistema, senhas e códigos errados, bloqueios por tentativas (uma linha por bloqueio), pedidos de nova senha, "Ver como", downloads de backup e mudanças de conta (criada, papel trocado, liberada, desativada, reativada). Cada linha tem quando, quem, a conta ou o e-mail, o detalhe e o endereço de internet. Busca, filtro por tipo e um aviso com as senhas e códigos errados das últimas 24 horas. Guarda 180 dias; a tarefa diária apaga o mais antigo. Se a gravação falhar, a tela continua funcionando.
- **Cabeçalho `Permissions-Policy`**: o navegador recusa câmera, microfone, localização, pagamentos, USB, Bluetooth e sensores, que o sistema não usa.
- **Bibliotecas com falhas conhecidas:** a cada envio, o GitHub roda o `pip-audit` no `requirements.txt` e marca ❌ se alguma biblioteca tiver falha de segurança publicada.

### Alterado
- **Backup pede a senha:** em Configurações → Backup e administração, o administrador digita a própria senha para baixar. O link direto não baixa mais. São no máximo 5 senhas erradas a cada 15 minutos, e cada download fica no registro.
- **"Esqueci minha senha" com limite:** são no máximo 3 pedidos por e-mail e 10 por endereço de internet a cada hora. Depois disso a tela responde igual, mas não envia e-mail, para ninguém usar a página para encher a caixa de alguém.

### Corrigido
- **Planilha (CSV) sem fórmulas:** um texto que começa com `=`, `+`, `-`, `@` ou tabulação (por exemplo, uma aula digitada como `=HIPERLINK(...)`) ganha um apóstrofo e o Excel mostra como texto, sem executar. Vale para a planilha dos Relatórios e para a exportação da administração.

### Para publicar
- Migração **0035**: só cria a tabela do registro de segurança.

## [0.55.0-alfa] - 2026-10-29

Correções de um teste de QA na simulação de produção (5 papéis, cerca de 3.500 páginas abertas, fluxos no navegador, celular e contraste).

### Corrigido
- **Reservas caía (erro 500)** quando o link de nova reserva trazia ambiente ou horário que não é número (`?novo=1&ambiente=abc`). Agora a janela abre sem esse campo preenchido.
- **Agenda caía (erro 500)** com data no limite do calendário (ano 1 ou 9999). Datas fora de 1900 a 2999 passam a valer como inválidas e a página abre no dia de hoje.
- **Horário escolhido ilegível com o mouse em cima** (letra branca sobre verde-claro) na nova reserva.
- **"Modo TV" e "Imprimir"** da Agenda ficam juntos e na mesma altura dos botões ao lado.
- **Contraste no tema escuro:** horário escolhido, número do sininho e o link "Pular para o conteúdo" passam a ter letra escura (contraste de 2,7 para 6,7).
- **Contraste de "Matutino" e "Vespertino"** no card Hoje, no tema claro.
- **Mensagens falam "reserva":** "Reserva criada", "2 reservas criadas", "Reserva atualizada", "Reserva excluída" e o total do PDF, no lugar de "agendamento".
- O aviso "Este campo é obrigatório" (e a borda vermelha) some assim que a pessoa corrige o campo.
- O link "Novidades · versão..." do rodapé não quebra mais no meio, no celular.

## [0.54.0-alfa] - 2026-10-29

### Alterado
- **Numeração da fase alfa:** todas as versões foram renumeradas (tabela acima) no CHANGELOG, na página Novidades, no rodapé, nos documentos e nas tags do GitHub. O script de entrega aceita o formato `0.X.Y-alfa`.

## [0.53.0-alfa] - 2026-10-29

### Alterado
- **Novidades no rodapé:** o link saiu do menu com o nome da pessoa e foi para o rodapé de todas as páginas, com o número da versão ("Novidades · versão 0.53.0-alfa") e o ponto vermelho quando há novidade não vista.
- **FESFX no lugar de CSFX** em todos os textos: título das abas, rodapés, e-mails, convite de calendário, Modo TV, placa do QR code, administração e documentação. Os endereços de e-mail (`@csfx.com.br`) e o nome do repositório não mudaram.

### Adicionado
- **Todas as versões** no fim da página Novidades: uma linha simples para cada versão, da 0.0.1-alfa até a atual (lista `VERSOES` em `agendamentos/novidades.py`; um teste avisa quando falta a versão nova).

## [0.52.0-alfa] - 2026-10-29

### Adicionado
- **Página Novidades** (menu com o nome da pessoa): o que mudou no sistema, em linguagem simples, da mais nova para a mais antiga. Cada pessoa vê só o que vale para o seu papel. Um ponto no menu avisa quando há novidade ainda não vista.

### Removido
- **Equipamentos com unidades:** saíram o campo "Unidades" do ambiente e da reserva, a célula de equipamento da Agenda e o "· N un." dos cards. Cada ambiente volta a ter uma reserva por dia e horário.

### Corrigido
- A página de erro 500 bloqueava o próprio script do tema (faltava o nonce da política de segurança).

### Para publicar
- Migração **0034**. Antes de mexer no banco, ela confere se há horário com mais de uma reserva; se houver, para sem apagar nada e lista quais são.

## [0.51.0-alfa] - 2026-10-28

### Alterado
- **Segmento por extenso nos relatórios:** no gráfico "Por segmento", no filtro dos Relatórios, na coluna do PDF e na planilha (CSV), aparecem **Ensino Fundamental 1**, **Ensino Fundamental 2** e **Ensino Médio** em vez de EF I, EF II e EM. As etiquetas curtas continuam nas outras telas. O cabeçalho do PDF também mostra o segmento e a turma filtrados.

### Adicionado
- **Nome por extenso do segmento** em Turmas e segmentos → Segmentos → Editar. Sem ele, os relatórios usam o nome curto.

### Para publicar
- Migração **0033**: o campo novo, já preenchido para EF I, EF II e EM.

## [0.50.1-alfa] - 2026-10-28

### Corrigido
- **Nome do ambiente nas mensagens:** com nomes femininos, os textos ficavam errados ("Guardamos um horário para você no Sala Invertida", "do Sala Invertida"). Agora as frases servem para qualquer nome: "Guardamos um horário para você: Sala Invertida". Vale nos e-mails da lista de espera, no card do horário guardado, no aviso do "Avise-me", no card Hoje, no resumo do mês, na placa do QR da porta e no aviso de turma em dois lugares.

### Conferido
- **Teste completo da lista de espera** na simulação de produção, com o turno da tarde lotado e três professores na fila:
  - o horário cancelado fica guardado para a primeira da fila, e os outros veem "Guardado para a fila" e não conseguem reservar;
  - "Não preciso" e o prazo vencido passam o horário para o próximo; quando ele reserva, o horário é dele;
  - sem fila, o horário cancelado fica livre para todos;
  - quem cancela a própria reserva não recebe o horário de volta;
  - faltando menos de 15 minutos para a aula, todos da fila são avisados de uma vez.

## [0.50.0-alfa] - 2026-10-28

### Removido
- **Troca de horário entre professores:** saíram o link "Propor troca" da Agenda (grade e clássica), a página do pedido, o card "Trocas de horário" da página Reservas, os e-mails de pedido, aceite e recusa, e o item do sininho. As trocas que já aconteceram continuam no histórico de cada reserva ("Trocada com outro professor").

### Para publicar
- Migração **0032**: apaga a tabela de pedidos de troca. Faça o backup antes.

## [0.49.0-alfa] - 2026-10-28

### Alterado
- **Reserva durante a aula fecha faltando 15 minutos para terminar:** com "bloquear o horário quando a aula começa" desmarcado em Configurações, o horário de hoje aceitava reserva até o fim da aula. Agora aceita só até **15 minutos antes do fim**. Vale na grade da Agenda, nos horários da nova reserva e na conferência do servidor, que explica o motivo se alguém tentar. Com a opção marcada, continua fechando quando a aula começa.

### Adicionado
- **Excluir no card de edição:** a janela "Editar reserva" (página Reservas) e a página de edição ganharam o botão **Excluir reserva**, que funciona como a exclusão da lista: exclui na hora com **Desfazer** e, numa série, pergunta se as seguintes vão junto. Pela página de edição, depois de excluir, volta para a tela de onde a pessoa veio. No celular, o botão fica numa linha própria no rodapé da janela.

## [0.48.2-alfa] - 2026-10-28

### Corrigido
- **Sininho e título da aba com o mesmo número:** com 1 horário guardado e 3 aulas para confirmar, o título dizia "(4)" e o sininho "2", porque o sininho contava as linhas da lista. Agora os dois contam cada aula para confirmar.

### Conferido
- Simulação de todas as notificações em produção: saíram 26 e-mails, de todos os tipos, e os avisos do site (sininho, aviso no rodapé, contagem regressiva).
  - **Acesso e conta:** código de acesso, cadastro, troca de e-mail, conta nova e nova senha.
  - **Lembrete da véspera.**
  - **Lista de espera:** horário guardado e horário liberado num equipamento, para toda a fila.
  - **Troca de horário:** pedido, aceita e recusada.
  - **Ações da coordenação:** reserva feita para a pessoa, alterada, passada para outro professor, excluída e restaurada.
  - **Dia sem aula.**
  - O sistema não avisa quando o dia está fechado e segura as ações de quem tem uso para confirmar, como esperado.

## [0.48.1-alfa] - 2026-10-28

### Corrigido
- Agenda: o botão **Imprimir** tinha borda e fundo de botão comum; agora tem o mesmo visual do link "Modo TV" ao lado.

### Conferido
- Simulação com as configurações de produção (`DEBUG` desligado, SQLite, WhiteNoise, cookies seguros e cache no banco), com dados de demonstração. O roteiro passou por 60 ações de professor e de administrador, todas funcionando, entre elas: reservar com vários horários, editar, arrastar, excluir e desfazer, "Usei", lista de espera, troca de horário, exportações, Configurações, computadores, contas, série semanal, ação em lote, dia sem aula, "Ver como", backup, copiar turmas e a tarefa diária.

## [0.48.0-alfa] - 2026-10-27

### Adicionado
- **Nova reserva com horários em botões:** os horários do dia aparecem como botões por turno (livres em verde, ocupados riscados, encerrados apagados). O primeiro toque escolhe; os seguintes acrescentam ou tiram horários.
- **A reserva recém-criada aparece em destaque** na página Reservas: a página rola até ela e o card fica verde por um instante.
- **Sugestões ao digitar na busca** da página Reservas: turmas e ambientes.
- **Sininho de avisos no topo:** pedidos de troca, horários guardados da lista de espera e aulas para confirmar o uso, com a contagem. Cada item leva direto ao card. A lista é buscada depois que a página abre e se atualiza a cada 5 minutos.
- **Contagem regressiva da próxima aula de hoje** ("em 25 min", "Agora").
- **Aviso de sem internet:** uma faixa no topo enquanto o aparelho estiver sem conexão.
- **Celular**
  - deslizar o card da reserva para a esquerda exclui (com Desfazer); para a direita, edita;
  - no aplicativo instalado, puxar a página Reservas ou a Agenda para baixo atualiza (no navegador, ele mesmo já faz isso).
- **Imprimir a Agenda do dia:** botão "Imprimir" na Agenda, com uma folha A4 deitada só com a grade e o título com a data.
- **Modo compacto** (menu do usuário → Acessibilidade): listas, cards e tabelas mais juntos. Fica guardado no navegador.
- **Ajuda "?" junto dos campos difíceis** da reserva: Recorrência, Unidades e "Reservar mesmo assim".
- **Tour de boas-vindas** no primeiro acesso de quem reserva: 4 balões (Agenda, nova reserva, busca, avisos). Dá para pular e rever pela janela de atalhos ("?").
- **Páginas de erro:** atalhos para Agenda, Calendário, Histórico e Meu perfil para quem está logado; o botão principal agora diz "Ir para Reservas".

## [0.47.1-alfa] - 2026-10-27

### Alterado
- **Busca e filtros sem recarregar a página:** ao digitar na busca (ou trocar uma opção), só a lista de resultados é atualizada. Antes, a página inteira recarregava a cada pausa na digitação. Vale para Reservas, Histórico, Usuários, Turmas e Alterações de reservas. O campo continua com o foco, o endereço acompanha a busca, sem filtros vazios, e os botões "Buscar"/"Filtrar" e o Enter também atualizam no lugar.
- "Carregar mais" e a seleção em lote da página Reservas continuam funcionando depois de uma busca.

## [0.47.0-alfa] - 2026-10-27

### Adicionado
- **Celular**
  - **Barra de navegação embaixo da tela:** Reservas, Agenda, Calendário e Histórico, com o botão **+** de nova reserva no meio (abre a janela na própria página, quando ela existe).
  - **Deslizar o dedo** para o lado troca o dia na Agenda e o mês ou a semana no Calendário.
- **Agenda**
  - Ao abrir hoje, a grade **rola até o horário em andamento**, marcado com uma linha vermelha e "agora".
  - **Arrastar uma reserva** (com o mouse) para um horário livre do mesmo dia a muda de lugar, depois de confirmar. Valem as mesmas regras de alterar uma reserva.
  - **Legenda das cores.**
- **Calendário:** **visão de semana** além da de mês, com todas as reservas de cada dia (no celular, um dia embaixo do outro). A escolha fica guardada; o Calendário também ganhou legenda.
- **Filtros que respondem sozinhos** em Reservas, Histórico, Usuários, Turmas e Alterações: a busca filtra enquanto se digita e as listas filtram ao trocar a opção, sem apertar "Filtrar".
- **Atalhos de teclado:** "?" mostra a lista; ← e → trocam o dia na Agenda e o mês ou a semana no Calendário. O rodapé tem o link "Atalhos de teclado".
- **Contador no título da aba:** "(2) Reservas" quando há pedido de troca, horário guardado ou uso para confirmar.
- **Tabelas grandes** (Usuários, Histórico, Alterações, "Não usadas por professor"): o cabeçalho fica parado ao rolar, e clicar no título da coluna ordena as linhas da página.

### Alterado
- **Excluir uma reserva é na hora**, sem a janela de confirmação. O aviso no rodapé traz **Desfazer**. Numa série, a janela continua, para perguntar se as seguintes vão junto.
- **Botões mostram "Aguarde…"** e ficam travados enquanto a página carrega, o que evita reserva ou exclusão em dobro com clique duplo.
- **Página Reservas:** o card "Hoje" e "Confirme o uso" vêm antes dos números.
- **Telas vazias** com o próximo passo: "Limpar filtros", "+ Novo usuário", "+ Nova turma", "Ver o mês atual" etc.

## [0.46.1-alfa] - 2026-10-27

### Corrigido
Revisão da interface. Foram abertas mais de 600 páginas com os quatro papéis, conferidos erros de JavaScript e páginas mais largas que a tela, no computador e no celular.
- **Menu do usuário:**
  - o interruptor de alto contraste passava da borda do menu e aparecia sem o trilho, porque o estilo dos itens do menu valia também para ele;
  - os rótulos "Alto contraste" e "Tamanho da letra" quebravam em duas linhas.
- **Meu perfil no celular:** um e-mail comprido deixava a página mais larga que a tela. Agora ele quebra, inclusive no cabeçalho do menu.
- **Letra grande ou maior no celular:**
  - em Reservas, "Meus/Todos + Nova reserva + ⋮" passava da tela; agora o botão vira "+ Nova" e a linha quebra se precisar;
  - em Relatórios, os filtros passavam da tela; agora ficam um embaixo do outro.
- **Calendário:** o mês nos detalhes do dia saía com maiúscula ("27 de Outubro"); agora sai "27 de outubro".
- Atalhos de teclado da página Reservas: protegidos contra um erro quando a tecla não vem de um elemento da página.

## [0.46.0-alfa] - 2026-10-27

### Adicionado
- **Alto contraste e letra maior:** no menu com o nome da pessoa (topo) e em Meu perfil → Leitura.
  - **Alto contraste:** texto preto no branco (ou branco no preto, no tema escuro), bordas e botões mais fortes, links sublinhados e foco bem visível.
  - **Tamanho da letra:** normal, grande (+12,5%) ou maior (+25%); botões e espaços crescem junto.
  - A escolha fica guardada no navegador e vale em todas as páginas, inclusive login, página pública e Modo TV. Quem já pediu mais contraste no sistema do computador ou celular já abre com o alto contraste.

## [0.45.3-alfa] - 2026-10-27

### Corrigido
- **Abas de Configurações** (Regras, Ambientes, Dias sem aula, Alterações de reservas, Backup e administração): não quebram mais em duas linhas. Viraram uma barra de abas numa linha só, com a aba atual sublinhada. No celular, a barra rola de lado e já abre mostrando a aba atual.

## [0.45.2-alfa] - 2026-10-27

### Alterado
- **Transição suave entre páginas:** ao trocar de tela, a página antiga esmaece e a nova entra subindo um pouco, enquanto o menu do topo fica parado. Usa a transição do próprio navegador (Chrome e Edge 126+, Safari 18.2+); nos outros, a página só troca, como antes. Com "reduzir movimento" ligado no sistema, não há transição.

## [0.45.1-alfa] - 2026-10-27

### Alterado
- **Aparência das mensagens do rodapé:** cartão na cor da página (claro ou escuro) com sombra, faixa lateral e ícone na cor do tipo (✓ sucesso, ✕ erro, ! atenção, i aviso), um título curto ("Pronto", "Não deu certo", "Atenção", "Aviso") e entrada deslizando de baixo. As que somem sozinhas mostram uma barra fina com o tempo restante, que para enquanto o mouse está em cima. No celular ocupam a largura da tela.

## [0.45.0-alfa] - 2026-10-27

### Alterado
- **A página não volta mais para o topo depois de uma ação** (salvar, excluir, marcar uso, aceitar troca etc.): quando a ação volta para a mesma página, ela abre no mesmo ponto em que a pessoa estava.
- **Mensagens no rodapé da tela:** o aviso da ação ("Reserva excluída", "Configurações salvas"...) aparece fixo no rodapé, por cima da página, em vez de no topo. Os de sucesso e informação somem sozinhos em 6 segundos (param enquanto o mouse está em cima); os de erro e atenção, e os que têm botão (como "Desfazer"), ficam até a pessoa fechar. Os avisos fixos de cada página (ex.: dia fechado na Agenda) continuam no lugar.

## [0.44.0-alfa] - 2026-10-27

### Alterado
- **Professor ligado a turmas, não mais a segmentos:** o professor (ou a coordenação) vê na nova reserva só as turmas ligadas a ele. Sem nenhuma, continua vendo todas. O vínculo é feito em dois lugares, e mudar num muda no outro:
  - **Usuários → Editar:** as turmas aparecem separadas por segmento, com "todas" para marcar o segmento inteiro;
  - **Turmas → Editar:** a lista **Professores da turma**, com filtro pelo nome.
- Na lista de Usuários aparece quantas turmas cada pessoa tem (passe o mouse para ver quais).
- **Copiar turmas** (virada do ano) leva junto os professores de cada turma. Se nenhuma turma ligada à pessoa estiver ativa no ano atual, ela vê todas, para não ficar sem poder reservar.

### Para publicar
- Migração **0031**: troca o vínculo por segmento (da 0.43.0-alfa) pelo vínculo por turma. Quem estava ligado a um segmento passa a estar ligado às turmas ativas dele. Faça o backup antes.

## [0.43.0-alfa] - 2026-10-27

### Adicionado
- **Professor ligado a segmentos:** em Usuários → Editar, o administrador marca um ou mais segmentos da pessoa (EF I, EF II, EM...). Na nova reserva ela vê só as turmas desses segmentos, e o sistema recusa ao salvar uma turma de outro segmento. Sem nenhum segmento marcado, continua vendo todas. Na edição, a turma que a reserva já tinha continua aceita. Vale para professores e coordenação; o administrador vê todas, inclusive quando reserva em nome de outra pessoa.
- **Usuários:** os segmentos de cada pessoa aparecem como etiquetas na lista.

### Para publicar
- Migração **0030**: a ligação entre a conta e os segmentos. Faça o backup antes.

## [0.42.0-alfa] - 2026-10-27

### Adicionado
- **Comando `importar_professores`:** cadastra os professores a partir de um arquivo de texto, um por linha (só o nome ou "nome; e-mail"). Arruma o nome (Ana Maria de Souza), coloca no grupo Professores e não duplica: rodar de novo atualiza, e com o e-mail certo troca o provisório. Quem vem sem e-mail ganha um provisório (`...@email-pendente.invalid`, que não recebe nada) e só entra depois que o administrador colocar o e-mail em Usuários. Nenhum e-mail é enviado. `--mostrar` só mostra o que faria.
- **Usuários:** as contas sem e-mail aparecem com a etiqueta **Falta o e-mail**, e o filtro "Falta o e-mail (N)" lista só elas.

### Para publicar
- Sem migração. Para cadastrar os professores no site: envie o arquivo com os nomes ao PythonAnywhere e rode `python manage.py importar_professores professores.txt` (backup antes). O arquivo tem dados pessoais: não coloque no git.

## [0.41.0-alfa] - 2026-10-27

### Adicionado
- **Troca de horário entre professores:** na Agenda, o horário reservado por outro professor tem o link **Propor troca**. O professor escolhe uma reserva sua para oferecer (as do mesmo dia primeiro) e pode deixar um recado; o outro recebe um e-mail e vê o pedido na página Reservas, com **Aceitar** e **Recusar**. Aceita, as duas reservas trocam de dia, horário e ambiente na hora; cada uma continua com a turma e a aula dela, e a troca entra no histórico das duas. Quem propõe não vê o nome do outro antes (o professor continua vendo só "Reservado"). Só ambientes comuns, aulas que ainda não começaram e uma reserva em um pedido aberto por vez. O pedido deixa de valer se uma das reservas mudar, for excluída ou trocada em outro pedido. Se a turma ou o professor já estiver em outro ambiente no horário novo, o sistema pede "Propor mesmo assim".
- **Ligar os computadores antes da aula (Wake-on-LAN):** em Configurações → Ambientes, cada ambiente ganha a lista dos computadores (endereço MAC, um por linha). Em Configurações → Regras, a opção nova manda o sinal de ligar alguns minutos antes de cada aula reservada (padrão 10). Com o site fora da escola, o programa `scripts/ligar_computadores.py` roda num computador da escola e pergunta ao site o que ligar (endereço `/api/computadores-para-ligar/`, protegido pela chave `WOL_CHAVE`). Com o servidor na escola, basta o comando `python manage.py ligar_computadores`. Passo a passo em `docs/LIGAR_COMPUTADORES.md`.

### Para publicar
- Migração **0029**: pedidos de troca, a lista de computadores dos ambientes e os dois campos novos das Configurações. Faça o backup antes.
- Para ligar os computadores, crie a `WOL_CHAVE` no `.env` (opcional; sem ela, o endereço da API não existe).

## [0.40.0-alfa] - 2026-10-27

### Adicionado
- **Configurações → Regras → Uso e lista de espera:** liga ou desliga a confirmação de uso obrigatória ao entrar e muda o **prazo da lista de espera** (de 15 a 240 minutos; padrão 1 hora). Enquanto a tela nunca foi salva, valem `CONFIRMAR_USO_NO_LOGIN` e `PRAZO_LISTA_ESPERA` do `.env`.
- **Relatórios → Não usadas por professor** (coordenação e administrador): para cada professor, as aulas que já terminaram, usadas, não usadas, sem resposta e a % de não usadas, em ordem de mais não usadas.
- **QR da porta:** em Configurações → Ambientes, o botão **QR da porta** abre uma placa para imprimir com o nome do ambiente e um QR code. Quem escaneia abre a Agenda do dia daquele ambiente (endereço curto `/a/CODIGO/`; sem login, entra e volta para lá). Usa o `SITE_URL` do `.env`.

### Corrigido
- **Equipamentos com unidades:** duas pessoas reservando o mesmo equipamento no mesmo instante não passam mais do total. A gravação trava o equipamento e confere de novo o que sobrou (na criação, na edição e no "Desfazer").

### Para publicar
- Dependência nova: **segno** (gera o QR code; só Python, sem outras dependências). O `pip install -r requirements.txt` do guia já instala.
- Migração **0028**: os dois campos novos das Configurações. Faça o backup antes.

## [0.39.1-alfa] - 2026-10-27

### Alterado
- A confirmação de uso obrigatória virou um **card** por cima da página, em vez de uma página separada. O card não fecha até todas as aulas serem respondidas; cada resposta some da lista sem recarregar, e ele desaparece quando termina. Enquanto está aberto, nada mais é salvo (reservar, excluir etc. esperam as respostas).

## [0.39.0-alfa] - 2026-10-27

### Adicionado
- **Confirmação de uso obrigatória ao entrar.** Quem entra no sistema com aulas suas já terminadas nos últimos 14 dias, sem "Usei" ou "Não usei", vai direto para a tela **Confirme o uso** e só segue depois de responder todas (há o botão "Marcar todas como Usei"). Depois de responder, volta para a página que ia abrir.
- Vale uma vez por login: uma aula que termina com a pessoa já dentro do sistema não bloqueia nada. O modo "Ver como" não é cobrado. Para desligar, use `CONFIRMAR_USO_NO_LOGIN=False` no `.env`.

## [0.38.0-alfa] - 2026-10-23

### Adicionado
- **Usei / Não usei.** Depois que a aula começa, o professor marca se usou o ambiente. A página Reservas mostra o card **Confirme o uso** com as aulas dos últimos 14 dias sem resposta. O Histórico ganhou a coluna e o filtro **Uso**, e os Relatórios mostram usadas, não usadas, sem resposta e a **taxa de uso**. A coordenação e o administrador podem marcar por qualquer professor.
- **Lista de espera de verdade.** O "Avise-me se liberar" virou uma fila. Quando um horário libera, ele fica **guardado por 1 hora** (ou até a aula começar) para o primeiro da fila, que recebe um e-mail e vê na página Reservas os botões **Reservar** e **Não preciso**. Para os outros, a Agenda mostra "Guardado para a fila até 14:30". Se a pessoa não quiser ou o prazo acabar, passa para o próximo. Perto da aula (menos de 15 minutos), avisa todos de uma vez, como antes.
- **Equipamentos com unidades.** Em Configurações → Ambientes, preencha "Unidades" (ex.: carrinho com 30 notebooks). Na reserva aparece o campo **Unidades** com quantas sobram no horário, e várias turmas dividem o equipamento enquanto couber. A Agenda, a visão clássica, o Painel e a página sem login mostram "Livre: 18 de 30" e quem já reservou.

### Corrigido
- Agenda: ao clicar num horário livre de um ambiente, a janela de reserva às vezes trocava para outro horário (quando o mesmo horário estava ocupado no ambiente que estava escolhido antes).

### Para publicar
- Migração **0027**: campos novos e a tabela da lista de espera. A regra do banco "uma reserva por horário" passa a valer por vaga; nos ambientes comuns a vaga é sempre 1, então continua igual. Faça o backup antes.

## [0.37.0-alfa] - 2026-10-22

### Adicionado
- **Saudação na tela inicial:** o título de Reservas agora diz "Olá, Ana! Bom dia." (Bom dia das 5h às 11h59, Boa tarde das 12h às 17h59 e Boa noite no resto), com o primeiro nome da pessoa. Sem nome cadastrado, usa a parte do e-mail antes do @.
- "Minhas reservas" ou "Reservas da escola" passou para a linha de baixo, em negrito.

## [0.36.1-alfa] - 2026-10-22

### Melhorado
- **Reservas:** "Meus/Todos", "+ Nova reserva" e o menu de ações ficam sempre na mesma linha, também no celular. O botão "⋯ Mais" virou só o ícone de três pontos (com a dica "Mais ações"), no fim da linha. Em telas muito estreitas o botão aparece como "+ Nova".

## [0.36.0-alfa] - 2026-10-22

### Melhorado (celular)
- **Tabelas viram cartões** no celular (Usuários, Grupos, Turmas, Segmentos, Ambientes, Dias sem aula, Histórico, Alterações e a visão Lista de Reservas): cada linha vira um bloco com o nome da coluna à esquerda, sem rolar para o lado.
- **Números do topo** (Reservas, Calendário, Relatórios) dois por linha e mais baixos, em vez de um embaixo do outro ocupando a tela.
- **Card da reserva:** o horário não é mais cortado; o número e o turno descem quando não cabem.
- **Filtros** em duas colunas (De e Até lado a lado); o campo que sobra sozinho e os botões ocupam a linha toda.
- **Agenda:** ‹ data › e Hoje na mesma linha, com a lista de ambientes embaixo.
- **Calendário:** só as setas ‹ › no celular, para o nome do mês caber.
- **Topo** cabe numa linha mesmo em telas de 320 px; margens da página um pouco menores.
- **Modo TV no celular:** topo em duas linhas e grade com letras menores, sem rolar para o lado.

## [0.35.2-alfa] - 2026-10-22

### Corrigido
- **Barra de reservas marcadas** (Reservas, administrador): o botão "Passar" caía para a linha de baixo. Agora "Passar para", a lista de professores e o botão ficam juntos, numa linha só.

## [0.35.1-alfa] - 2026-10-22

### Adicionado
- **Modo TV (Painel): botão "← Voltar"** ao lado de "Tela cheia", que leva de volta à Agenda normal e sai da tela cheia.
- O topo do painel (data, hora e botões) fica fixo, então os botões continuam à vista depois que a tela rola até o horário de agora.

## [0.35.0-alfa] - 2026-10-22

### Adicionado
- **Número de cada reserva** (#245), o mesmo número interno do banco de dados. Aparece nos cards e na lista de Reservas, no Histórico, nas Alterações de reservas e na edição.
- **Clicar no número** abre uma janela com o resumo da reserva (quando, ambiente, turma, aula, professor e quando foi criada) e todo o histórico dela. Com Ctrl+clique, abre a página "Reserva #245".
- O histórico guarda o número da reserva e **continua ligado a ela depois de excluída**. O "Desfazer" devolve a reserva com o mesmo número.
- Quem vê: o dono, o histórico das próprias reservas; a coordenação e o administrador, de todas, inclusive das excluídas.

### Para publicar
- Migração **0026**: acrescenta o número ao histórico e preenche as linhas que já existem (as de reservas excluídas antes desta versão ficam sem número). Faça o backup antes.

## [0.34.0-alfa] - 2026-10-22

### Adicionado
- **Filtros no Histórico**:
  - busca por turma, aula, professor ou ambiente;
  - período De/Até, com atalhos de um clique ("Últimos 7 dias", "Este mês" e "Mês passado");
  - ambiente, turno e segmento;
  - professor (só para a coordenação e o administrador).
- A página mostra quantas reservas foram encontradas e tem o botão "Limpar".

## [0.33.2-alfa] - 2026-10-22

### Corrigido
- Agenda: o horário livre com a aula já começada voltou a mostrar "em andamento" embaixo de "Livre", pequeno e em cinza. Desde a 0.32.3-alfa aparecia colado ("Livreem andamento"), porque o estilo tinha saído junto com a limpeza do card Hoje.

## [0.33.1-alfa] - 2026-10-22

### Alterado
- Agenda (Grade): a célula de cada reserva mostra a **aula** numa terceira linha, menor e em cinza, abaixo da turma e do professor. Vale para quem já vê os detalhes (coordenação, administrador e o próprio professor); para o professor, as reservas dos colegas continuam como "Reservado".

## [0.33.0-alfa] - 2026-10-22

### Regras decididas com a coordenação (docs/REGRAS.md)
- A **coordenação reserva** sempre, mesmo sem estar no grupo Professores.
- Marcar um **dia sem aula** (ou bloquear um ambiente) num dia com reservas **cancela** essas reservas, com histórico, e avisa cada professor por e-mail.
- As **séries** do administrador vão no máximo até o fim do ano letivo (31/12).
- Ficam como estão: sem limite por professor, sem aprovação de ambiente, sem prazo para cancelar, "Desfazer" por 10 minutos e professores vendo só "Reservado".

### Adicionado
- **Configurações → Ambientes**: criar um ambiente novo, renomear, desativar e reativar, sem a administração avançada.
- **Aviso de turma ou professor em dois lugares**: se a turma (ou o professor) já estiver em outro ambiente no mesmo horário, a reserva pede "Reservar mesmo assim".
- **Meu perfil → Avisos por e-mail**: ligar ou desligar o lembrete da véspera e os e-mails quando outra pessoa mexe nas suas reservas.
- **Meu perfil → Calendário**: link de assinatura para o Google Agenda ou o Outlook, que se atualiza sozinho. Dá para gerar um novo (o antigo para de funcionar) ou desligar.
- **Painel para a TV** (`/painel/`, link "Modo TV" na Agenda): o dia em todos os ambientes, letras grandes, relógio, horário atual em destaque, atualiza a cada minuto e tem tela cheia.
- **Exportar planilha (CSV)** em Relatórios e no "Mais" da página Reservas, com os mesmos filtros do PDF.

### Alterado
- A lista de reservas carrega por completo só as reservas da página, e não mais todas, o que fica rápido mesmo com anos de uso.
- A lógica do "Carregar mais", das ações em lote, dos atalhos e da janela de edição foi para `reservas_logica.js`, com testes (`tests_js/reservas.test.js`).

### Para publicar
- Migração **0025** (só campos novos, sem mexer nos dados).

## [0.32.5-alfa] - 2026-10-22

### Alterado
- Página Reservas: mais espaço entre os dias ("Amanhã · sexta-feira…" não cola mais na lista de cima) e nas linhas da visão em lista.
- Visão em lista: as colunas têm largura fixa, então ficam alinhadas de um dia para o outro.

## [0.32.4-alfa] - 2026-10-22

### Alterado
- Card Hoje: os links viraram rótulos arredondados. "Agenda ›" em cada ambiente e "Agenda completa ›" no topo têm uma setinha e fundo azul claro ao passar o mouse; "Avise-me" tem contorno azul e sininho, e fica verde quando o aviso está ligado.

## [0.32.3-alfa] - 2026-10-22

### Alterado
- **Card Hoje mais enxuto**:
  - uma linha por turno, com o nome do turno à esquerda (em texto colorido) e só os horários à direita;
  - turno cheio diz "Sem horários disponíveis", com um link **Avise-me** (sininho) na mesma linha, no lugar dos botões grandes;
  - "Agenda →" no topo de cada ambiente e "ver a agenda completa" ao lado do total, no lugar dos botões do rodapé;
  - ambientes sem borda, sobre um fundo suave.
- Para leitores de tela, as frases completas continuam ("Sem horários disponíveis no turno (Matutino)", "Horários disponíveis hoje").

## [0.32.2-alfa] - 2026-10-21

### Alterado
- Agenda: a reserva da própria pessoa diz **"Você"** no lugar de "Sua reserva" (Grade) e **"Ocupado · você"** no lugar de "Ocupado · sua" (Clássica).

## [0.32.1-alfa] - 2026-10-21

### Alterado
- Agenda: as reservas da própria pessoa ficam em **negrito**, para achar rápido. Na Grade, a célula "Sua reserva"; na Clássica, o bloco "Ocupado · sua", com Prof., Turma e Aula em negrito e borda azul.

## [0.32.0-alfa] - 2026-10-21

### Adicionado
- **Agenda clássica**: na Agenda, o botão **Grade | Clássica** mostra o dia como a planilha antiga do Google Sheets. É um ambiente por vez (começa no Laboratório), com os turnos em colunas (Matutino, Vespertino e, se ligado, Noturno). Cada horário traz **Ocupado/Livre** e **Prof.**, **Turma** e **Aula**.
  - Clicar em "Livre" abre a nova reserva já preenchida, e "Selecionar vários horários" também funciona.
  - Clicar em "Ocupado" de uma reserva sua (ou qualquer uma, para o administrador) abre a edição.
  - Para o professor, as reservas dos colegas continuam aparecendo só como "Reservado".
  - A escolha entre Grade e Clássica fica guardada.

## [0.31.8-alfa] - 2026-10-21

### Alterado
- Agenda (e a página sem login): a lista "Todos os ambientes" fica na mesma linha da data, à direita de "Hoje". No celular, desce para a linha de baixo quando não cabe.

## [0.31.7-alfa] - 2026-10-21

### Alterado
- **Alterações de reservas** virou uma aba de **Configurações** para o administrador (Regras · Dias sem aula · Alterações de reservas · Backup e administração) e saiu do menu dele. A coordenação, que não tem Configurações, continua com o item no menu.

## [0.31.6-alfa] - 2026-10-21

### Alterado
- Card Hoje: o link "Ver na agenda" de cada ambiente virou o botão **Ver agenda**, do mesmo tamanho do "Avise-me se liberar", e os dois cabem numa linha.

## [0.31.5-alfa] - 2026-10-21

### Alterado
- Configurações ganhou a aba **Backup e administração** (ao lado de Regras e Dias sem aula), com "Baixar backup" e "Abrir administração". O cartão saiu do fim da aba Regras.

## [0.31.4-alfa] - 2026-10-21

### Alterado
- **Dias sem aula** agora fica dentro de **Configurações**, numa aba ao lado de "Regras" (como Usuários e Grupos). O item saiu do menu do usuário; o endereço continua o mesmo. O formulário de marcar dias foi reorganizado em duas colunas.

## [0.31.3-alfa] - 2026-10-21

### Alterado
- "Baixar backup" e "Administração (avançado)" saíram do menu do usuário (e o backup, da tela Usuários) e foram para **Configurações**, num cartão "Backup e administração" com uma explicação de cada um.

## [0.31.2-alfa] - 2026-10-21

### Alterado
- Meu perfil: os campos de senha saíram da página. Agora há um cartão "Senha" com o botão **Alterar senha**, que abre uma janela com os campos. Se a senha atual estiver errada ou as novas não baterem, a janela volta aberta com o erro.

## [0.31.1-alfa] - 2026-10-21

### Alterado
- Card Hoje: o "Avise-me se liberar" foi para o rodapé de cada ambiente, no canto direito, ao lado de "Ver na agenda". Com mais de um turno cheio, cada botão diz o turno.

## [0.31.0-alfa] - 2026-10-21

### Alterado (página Reservas)
- **Lista separada por dia**: "Hoje · quarta-feira, 21/10 · 6 reservas", "Amanhã" e assim por diante; o card não repete mais a data.
- **Séries agrupadas**: uma reserva semanal ou diária aparece uma vez só, na próxima data, com "Toda segunda-feira · 6 vezes" e "ver datas".
- **Cards ou Lista**: botão para alternar para uma lista compacta, uma linha por reserva. A escolha fica guardada.
- **Carregar mais** no fim da lista, com "Mostrando 12 de 113", no lugar da troca de página.
- **Busca sempre à vista** ("atalho: /") e **filtros rápidos** de um clique: Hoje, Esta semana e um por ambiente; o resto em "Mais filtros".
- **Números do topo clicáveis**: "Próximos 7 dias" filtra a semana, "Futuras" volta para a lista toda, "Próxima aula" abre a reserva. O professor vê **"Este mês"**, com quantas vezes usou o ambiente mais reservado.
- **Card Hoje com os três ambientes lado a lado** e o **próximo horário livre** em qualquer ambiente, que abre a reserva.
- **Topo mais limpo**: "Exportar PDF", "Repetir a última reserva" e "Minhas reservas no calendário" ficam no botão **⋯ Mais**.
- **Ações em lote** (administrador): marcar várias reservas e excluir (com Desfazer) ou passar para outro professor de uma vez.
- **Atalhos de teclado**: **N** abre a nova reserva e **/** vai para a busca.

## [0.30.0-alfa] - 2026-10-21

### Alterado
- **Animações** curtas e discretas:
  - as janelas (nova reserva, editar, confirmar exclusão) esmaecem o fundo e sobem um pouco ao abrir, e fazem o contrário ao fechar;
  - as mensagens deslizam ao aparecer e somem suavemente no ×;
  - os cards de reserva entram em sequência;
  - os botões mudam de cor suavemente e "afundam" ao clicar;
  - o menu do usuário, o menu do celular, os filtros e os detalhes do dia surgem ao abrir;
  - na troca de tema claro/escuro, as cores mudam aos poucos.
- Quem ativou "reduzir movimento" no computador ou no celular não vê nenhuma animação.

## [0.29.1-alfa] - 2026-10-21

### Alterado
- Cards de Próximas reservas: o "Excluir" virou um **ícone de lixeira** em vermelho, à esquerda (com a dica e o nome "Excluir reserva" para leitores de tela). A confirmação antes de excluir continua igual.

## [0.29.0-alfa] - 2026-10-21

### Alterado
- **Editar na própria página**: em Reservas, o "Editar" de cada card abre a reserva numa janela ali mesmo, em vez de ir para outra página. Salvou, a lista se atualiza com a mensagem "Agendamento atualizado"; se faltar algo, o erro aparece na janela, junto do campo. O histórico da reserva fica num item recolhido no fim da janela.
  - Ctrl+clique (ou se o JavaScript falhar) ainda abre a página de edição, que continua existindo para a Agenda e os links antigos.

## [0.28.0-alfa] - 2026-10-21

### Alterado
- **Cards de Próximas reservas** com novo visual:
  - data em bloco (dia e mês), com "Hoje", "Amanhã" ou o dia da semana e o horário em destaque ao lado;
  - borda na cor do turno (manhã amarela, tarde verde, noite roxa);
  - ícones para ambiente, turma e professor, no lugar dos rótulos;
  - turma na cor do segmento;
  - botões num rodapé de uma linha só: "Excluir" em texto vermelho à esquerda, "Calendário" virou um ícone, e Editar e Repetir ficam à direita.

## [0.27.4-alfa] - 2026-10-21

### Corrigido
- Card "Hoje": trocar o ambiente na lista reabria a janela de nova reserva quando a página tinha sido aberta por um horário do card (o endereço guardava `novo=1`). Agora a troca mantém só os filtros e a página da lista, e o "Avise-me se liberar" também volta sem reabrir a janela.

## [0.27.3-alfa] - 2026-10-21

### Adicionado
- Dados de exemplo: `python manage.py popular_demo --realista` enche o mês atual como numa escola de verdade. O laboratório é o mais disputado (cerca de 80% de chance por horário), depois a sala invertida (45%) e o anfiteatro (25%). A manhã tem mais procura que a tarde, a sexta um pouco menos e o sábado quase nada, e os dias mais distantes têm menos reservas. Cada ambiente recebe aulas típicas dele, e alguns professores reservam bem mais que outros.

## [0.27.2-alfa] - 2026-10-21

### Adicionado
- Dados de exemplo: `python manage.py popular_demo --ocupacao 70` completa o mês atual até 70% (ou a porcentagem pedida) dos horários de aula em cada ambiente e turno, pela mesma conta da Ocupação em Relatórios. Rodar de novo não passa do alvo, e `--limpar` apaga tudo.

## [0.27.1-alfa] - 2026-10-21

### Alterado
- Dados de exemplo (`python manage.py popular_demo`): agora são 12 professores e 80 reservas por padrão, com o total exato pedido em `--quantidade`. Usam só as turmas oficiais do ano (antes inventavam turmas como "3º A"), os horários em uso e os dias de aula, sem feriados, recessos e ambientes bloqueados. O laboratório, a manhã e a tarde são os mais procurados, como na escola.

## [0.27.0-alfa] - 2026-10-21

### Adicionado
- **Ver como**: o administrador vê o sistema como outra pessoa, para conferir o que cada papel enxerga. O botão fica na lista de **Usuários** e na tela de edição de cada um.
  - Uma faixa no topo avisa o modo, com **Voltar a ser administrador**.
  - É só visualização: reservar, editar, excluir ou salvar qualquer coisa é recusado com um aviso.
  - Não vale para outras contas de administrador nem para contas desativadas.

## [0.26.2-alfa] - 2026-10-21

### Alterado
- Agenda e página sem login: o "em andamento" saiu da coluna do horário e virou um texto pequeno, em cinza, embaixo de "Livre". No card Hoje, o "em andamento" também ficou em cinza.

## [0.26.1-alfa] - 2026-10-21

### Alterado
- Com "bloquear o horário quando a aula começa" desligado em Configurações, o horário de hoje cuja aula já começou continua aceitando reserva até terminar, mas agora aparece **"em andamento"** (em laranja) no card Hoje, na Agenda e na página sem login.

## [0.26.0-alfa] - 2026-10-21

### Adicionado
- **Bloquear um ambiente só** (ex.: laboratório em manutenção): a tela **Dias sem aula** ganhou o campo **Ambiente**. Vazio, fecha a escola toda, como antes. Com um ambiente, só ele fica **Indisponível** na Agenda, na página sem login, na nova reserva e no card Hoje; nas séries, o dia bloqueado vira conflito que dá para pular.
- **Avise-me se liberar**: no card Hoje, quando um turno está cheio, o professor pede o aviso e recebe um e-mail se alguém excluir uma reserva daquele turno.
- **Convite de calendário (.ics)**: botão **Calendário** em cada reserva (Google Agenda, Outlook, celular) e endereço `/minhas-reservas.ics` com todas as próximas. As reservas feitas pelo administrador em nome de alguém levam o arquivo no e-mail.
- **Lembrete na véspera**: cada professor recebe por e-mail as reservas do próximo dia de aula, com o convite anexo. Liga e desliga em **Configurações**.
- **Tarefa diária** (`python manage.py tarefas_diarias`): backup do banco, lembretes e limpeza dos avisos antigos. Também `python manage.py backup_banco` para um backup na hora (SQLite ou MySQL), mantendo as 7 cópias mais recentes.
- **Aviso de erro por e-mail**: com `ADMINS` no `.env`, cada erro do site chega por e-mail para o administrador.
- **Ocupação dos ambientes** em Relatórios (coordenação e administrador): porcentagem dos horários reservados por ambiente e turno no período.
- **Instalar no celular**: o site pode ser adicionado à tela inicial e abre em tela cheia, com ícone próprio.
- **Primeiro acesso**: quem ainda não fez nenhuma reserva vê "Como reservar" em 3 passos, até clicar em "Entendi".
- **Testes automáticos no GitHub** (GitHub Actions) a cada envio.
- **Script de entrega** (`python scripts/entregar.py X.Y.Z "resumo"`): troca a versão, roda os testes, faz o commit, a tag e o pacote, e envia para o GitHub.

### Alterado
- Página Reservas: o número "Hoje" saiu dos indicadores e foi para o card Hoje; os filtros começam recolhidos também no computador (abrem sozinhos quando há filtro ativo).
- O código das telas saiu de um arquivo só (`views/agenda.py`, 690 linhas) para um arquivo por tela: `reservas.py`, `agenda.py`, `calendario.py`, `historico.py` e `comum.py`.
- Os testes rodam com o relógio fixo numa quarta-feira às 06:30, para não falharem por cair num domingo ou depois das aulas (`TESTES_RELOGIO_REAL=1` usa o relógio de verdade).

### Para publicar
- Migração **0024** (sem mexer nos dados que já existem). Depois de publicar, crie a **tarefa diária** na aba Tasks e acrescente `SITE_URL`, `ADMINS` e `BACKUP_PASTA` ao `.env` (veja o guia de publicação).

## [0.25.4-alfa] - 2026-10-21

### Alterado
- Card "Hoje" da página Reservas: "Ver a agenda completa" virou um **botão**, em vez de link em texto.

## [0.25.3-alfa] - 2026-10-21

### Alterado
- Cards da lista de reservas: a data mostra só **dia e mês** ("Qua, 21/10 · 10:40 às 11:30"). A data completa, com o ano, aparece ao passar o mouse.

## [0.25.2-alfa] - 2026-10-21

### Alterado
- Cards da lista de reservas: o **horário aparece junto da data** no topo ("Qua, 21/10/2026 · 10:40 às 11:30"), e a linha "Horário" de baixo saiu. No celular, o horário passa inteiro para a linha de baixo, sem quebrar no meio.

## [0.25.1-alfa] - 2026-10-21

### Corrigido
- Card "Hoje" da página Reservas: o nome do turno (Matutino, Vespertino, Noturno) fica centralizado na etiqueta.

## [0.25.0-alfa] - 2026-10-21

### Adicionado
- Página **Reservas**: card **"Hoje · Laboratório de Informática"** com os horários de hoje, turno por turno. Começa no ambiente padrão das Configurações e tem uma lista para trocar de ambiente (os filtros da página continuam valendo).
  - Até 2 horários ocupados no turno: "Horários disponíveis hoje", com todos os livres.
  - Mais de 2 ocupados: "Alguns horários disponíveis hoje", com até 3 livres e "e mais N".
  - Nenhum livre: "Sem horários disponíveis no turno (Matutino)" (ou Vespertino/Noturno).
  - Turno que já acabou: "Turno encerrado por hoje". Em domingo ou feriado: "Fechado hoje".
  - Clicar num horário livre abre a nova reserva já com a data, o ambiente e o horário. Tem também o link "Ver a agenda completa".

### Alterado
- Listas que atualizam a página ao trocar de opção agora funcionam em qualquer tela (o código saiu da Agenda e foi para o arquivo comum).

## [0.24.3-alfa] - 2026-10-21

### Alterado
- Calendário: nos dias em que dá para reservar, **o quadro inteiro do dia abre a nova reserva**. O "+" ficou **sem fundo** (só o sinal em azul, no canto) e serve só de indicação; o dia ganha um fundo azul suave ao passar o mouse.
- As reservas listadas num dia (e o "+N mais") abrem os detalhes do dia. Em dias passados ou fechados, o quadro continua abrindo os detalhes.

## [0.24.2-alfa] - 2026-10-21

### Alterado
- No Calendário, o botão de reservar do dia virou um **"+" redondo**, sem texto. A dica ao passar o mouse diz "Reservar neste dia", e leitores de tela continuam ouvindo "Reservar em 23 de Outubro".

## [0.24.1-alfa] - 2026-10-21

### Adicionado
- **Reservar pelo Calendário**: ao passar o mouse sobre um dia (ou chegar nele pelo teclado), aparece o botão **"+ Reservar"**, que abre a janela de nova reserva ali mesmo, já com a data do dia e no primeiro horário livre. Depois de salvar, volta para o mesmo mês.
  - Aparece só nos dias em que a pessoa pode reservar: de hoje até o limite de antecedência, com a escola aberta (sem domingos, feriados e recessos).
  - No celular, onde não existe "passar o mouse", o botão fica sempre visível; o painel de detalhes do dia também tem "+ Reservar neste dia".

## [0.24.0-alfa] - 2026-10-21

**Exige `python manage.py migrate`** (migração 0023, só um campo novo nas configurações).

### Adicionado
- **Turno da noite liga e desliga** em **Configurações** ("Turno da noite disponível") ou com `NOTURNO_ATIVO` no `.env`. Desligado, os horários da noite somem da nova reserva, da Agenda e da página pública de horários, e o sistema recusa reservas nesses horários mesmo por endereço montado à mão.
  - As reservas da noite que já existem continuam valendo, aparecem em Reservas e podem ser editadas.
  - Ao desligar, o sistema avisa quantas reservas futuras da noite existem.

## [0.23.4-alfa] - 2026-10-21

### Alterado
- No tema escuro, o **logo FESFX fica branco e sem a caixa branca** que aparecia atrás dele (topo das telas, login, cadastro, páginas de erro e horários públicos). No tema claro continua azul, sobre fundo transparente.

## [0.23.3-alfa] - 2026-10-21

### Alterado
- O botão do tema claro/escuro usa **ícones desenhados na cor azul do sistema** (lua no tema claro, sol no escuro) em vez de emojis amarelos, que também mudavam de desenho de um computador para outro.

## [0.23.2-alfa] - 2026-10-21

### Alterado
- **Criar conta** pede **Nome** e **Sobrenome** em campos separados, lado a lado (no celular, um embaixo do outro), em vez de um único "Nome". Os dois são obrigatórios e o navegador já sugere o preenchimento.

## [0.23.1-alfa] - 2026-10-21

### Alterado
- Na tela de login, o acesso aos horários sem login virou um **botão "Ver horários" com ícone de relógio**, de largura inteira, logo abaixo do "Entrar" (antes era um link pequeno no rodapé).

## [0.23.0-alfa] - 2026-10-21

**Exige `python manage.py migrate`** (migração 0022, só um campo novo nas configurações).

### Adicionado
- **Horários dos ambientes sem login** (`/agenda-publica/`): qualquer pessoa vê, dia a dia e por ambiente, o que está **Livre**, **Ocupado** ou **Fechado**. Não aparece turma, aula nem professor (a página nem carrega esses dados). Mostra de hoje até 120 dias à frente.
  - Clicar em "Livre" leva ao login; depois de entrar (com o código por e-mail), a pessoa cai na Agenda no mesmo dia e ambiente, com a janela de reserva já aberta no horário clicado.
  - Botão "Ver horários" na tela de login.
  - Liga e desliga em **Configurações** ("Mostrar os horários sem login") ou com `AGENDA_PUBLICA` no `.env`. A página não aparece em buscadores (`noindex`).

### Corrigido
- Teste do "Repetir" que falhava quando a reserva de exemplo caía num domingo.

## [0.22.1-alfa] - 2026-10-20

### Alterado
- **Excluir volta a pedir confirmação**: toda exclusão abre a janela "Tem certeza que deseja excluir esta reserva?" com os dados da reserva (na série, com a opção de levar as seguintes). Depois de confirmar, a mensagem continua trazendo **Desfazer** por 10 minutos.

### Corrigido
- No painel avançado, a descrição de cada alteração no histórico mostrava a hora em UTC (3 horas a mais). As telas do sistema já mostravam a hora certa.

## [0.22.0-alfa] - 2026-10-20

**Exige `python manage.py migrate`** (migrações 0020 e 0021, só tabelas novas).

### Adicionado
- **Tela Configurações** (menu do administrador): antecedência máxima das reservas, bloqueio do horário quando a aula começa, dias da semana sem aula, ambiente padrão e domínios aceitos no cadastro. Muda na hora, sem editar o `.env` nem reiniciar o site. Enquanto a tela não for salva, continuam valendo os valores do `.env`.
- **Histórico de alterações das reservas**: cada reserva criada, alterada (com o que mudou: "Horário: 07:00 → 13:00"), passada para outro professor, excluída ou restaurada fica registrada com quem fez e quando, inclusive pelo painel avançado. O registro continua depois que a reserva é excluída e não pode ser apagado.
  - Na edição de uma reserva aparece o histórico dela.
  - Página **Alterações de reservas** para a coordenação e o administrador, com busca e filtro por ação.
- **`docs/REGRAS.md`**: as regras do sistema em linguagem da escola, para a coordenação revisar, com as perguntas que ainda precisam de decisão.

## [0.21.0-alfa] - 2026-10-20

Rodada de usabilidade. Não tem migração nova.

### Alterado
- **Nomes das páginas**: a antiga "Agenda" agora se chama **Reservas** (as suas reservas e as da escola), e a antiga "Disponibilidade" agora se chama **Agenda** (a grade do dia). Os endereços continuam os mesmos (`/` e `/disponibilidade/`).
- A nova reserva já começa no **ambiente e na turma da última reserva** da pessoa.
- **Excluir sem janela de confirmação**: a reserva sai na hora e a mensagem traz **Desfazer** por 10 minutos. Na série, a janela continua para escolher o que excluir. Depois de excluir, a pessoa volta para a página onde estava.
- **No celular**, a Agenda (grade) abre no ambiente que a pessoa mais usa, e os filtros de Reservas começam recolhidos.

### Adicionado
- **↻ Repetir última** (em Reservas) e **Repetir** em cada reserva própria: abre a mesma reserva (ambiente, turma, aula e horários do dia) na próxima semana em que a escola abre.
- Na Agenda, **Selecionar vários horários**: marque horários livres de um mesmo ambiente e reserve todos de uma vez.
- **Sugestões clicáveis** quando a reserva dá erro: ambientes livres no mesmo horário e próximos horários livres.
- Acessibilidade: contorno de foco sólido (o anterior tinha contraste de 1,6:1) e o atalho **Pular para o conteúdo** para quem usa o teclado. O contraste de todas as etiquetas e textos foi medido: todos acima de 4,5:1.
- `docs/TESTE_USABILIDADE.md`: roteiro para testar o sistema com professores (tarefas, o que observar e perguntas).

### Corrigido
- Ao reabrir a janela de reserva (Cancelar ou clique na grade), a turma voltava para "Escolha a turma" em vez da que veio preenchida.
- Com o filtro de segmento, o botão Filtrar de Reservas e dos Relatórios caía para uma segunda linha.

## [0.20.0-alfa] - 2026-10-20

Rodada de melhorias a partir de uma revisão. **Exige `python manage.py migrate`** (migrações 0018 e 0019). Para quem ainda está na 0.10 ou antes, o passo a passo com backup está em `docs/PUBLICAR_PYTHONANYWHERE.md` ("Atualizar da 0.10 para a 0.20").

### Adicionado
- **Dias sem aula** (menu do administrador): marcar feriados, recessos e férias, um dia ou um período (os domingos já são fechados). Nesses dias a Disponibilidade e o Calendário mostram "Fechado" com o motivo, a nova reserva é recusada e as séries pulam o dia sem contar. Se já houver reservas nos dias marcados, o sistema avisa (elas não são apagadas).
- **Ano letivo nas turmas.** O mesmo código pode existir em anos diferentes ("71" de 2026 e de 2027); a reserva usa a turma do ano da data, e o histórico não muda na virada do ano. Na tela de turmas: filtro por ano e botão **Copiar para o próximo ano**.
- **Cadastrar várias turmas** de uma vez, colando a lista (uma por linha).
- **Cor de cada segmento**, escolhida na tela de segmentos (8 cores, também no tema escuro). Segmento novo já começa numa cor livre.
- **Filtros por segmento** na Agenda e **por segmento e turma** nos Relatórios e no PDF; gráfico **Por segmento** nos Relatórios.
- O administrador **troca o professor de uma reserva na edição**; quem deixa de ser o dono e quem passa a ser recebem aviso.

### Alterado
- **Limite de antecedência**: professores e coordenação reservam até 60 dias à frente (`RESERVA_MAX_DIAS`); o administrador continua sem limite.
- **Horário que já começou** não aceita mais reserva para hoje (`HORARIO_BLOQUEIA_AO_INICIAR`; com `false`, volta a aceitar até terminar).
- **Avisos por e-mail em segundo plano**: a tela não espera o servidor de e-mail. O código de acesso continua saindo na hora. O aviso de "e-mail já cadastrado" também saiu da espera, e o tempo de resposta do cadastro não denuncia mais que o e-mail existe.
- Menos consultas ao banco por página na Agenda e na Disponibilidade (de ~20 para ~15).

### Testes
- 291 testes (cobertura de 97%; o cadastro está em 100%). Os testes de JavaScript (`tests_js/`, com `node --test`) rodam junto quando o Node.js está instalado.
- A atualização da 0.9.1-alfa para esta versão foi ensaiada numa cópia em SQLite com 81 reservas: nenhuma mudou de turma ou de segmento.

### Dados de desenvolvimento
- O banco local de desenvolvimento ficou sem os dados de demonstração (professores "demo_" e as reservas fictícias). Não afeta o site publicado.

## [0.19.2-alfa] - 2026-10-20

Rode `python manage.py migrate` para os nomes serem traduzidos.

### Alterado
- **Permissões em português** nas telas de grupos (a do sistema e a do painel avançado): "Pode adicionar agendamento", "Pode alterar horário", "Pode excluir turma", "Pode ver segmento", em vez de "Can add agendamento". Vale também para as do Django ("Pode adicionar usuário", "Pode ver grupo"). Os nomes são corrigidos a cada `migrate`, inclusive para modelos novos.
- Os cadastros têm nome com acento no painel avançado (horário, horários).

## [0.19.1-alfa] - 2026-10-20

### Alterado
- Na Disponibilidade, **o professor clica na própria reserva para alterar** (horário, data, ambiente, turma ou aula), como o administrador já fazia com qualquer reserva. Depois de salvar, volta para a mesma grade. Reservas de outras pessoas continuam aparecendo só como "Reservado", e as que já terminaram não podem ser alteradas pela grade.

## [0.19.0-alfa] - 2026-10-20

**Exige `python manage.py migrate`** (migração 0016).

### Alterado
- **Lista oficial de turmas da escola**, com o segmento de cada uma (código = ano + número da turma):
  - **EF I**: 10, 11, 12, 20 a 23, 30 a 33, 40 a 43, 50 a 54;
  - **EF II**: 60 a 64, 70 a 74, 80 a 84, 90 a 94;
  - **EM**: 100 a 103, 200 a 203, 300 a 303;
  - **Outros** (segmento novo, etiqueta laranja): INTEGRAL, OUTROS, INFANTIL, SINTESE.
- As turmas antigas (1º A, 7º B, 1º EM A...) foram **desativadas**: não aparecem mais na nova reserva, mas as reservas já feitas continuam com elas no histórico. Dá para reativar alguma pela tela Turmas e segmentos.

## [0.18.1-alfa] - 2026-10-20

### Adicionado
- **Domingo fechado.** A escola não abre aos domingos, e o sistema mostra isso em vermelho:
  - **Disponibilidade**: aviso "Fechado" no topo e todos os horários livres aparecem como **Fechado**, sem link para reservar. Reservas antigas que já existam num domingo continuam aparecendo;
  - **Calendário**: os domingos ficam em vermelho, com "Fechado";
  - **Nova reserva**: data num domingo é recusada ("A escola está fechada aos domingos"). Se hoje for domingo, o formulário já começa na segunda;
  - **Séries diárias** pulam o domingo sem contar como repetição (a opção "Pular sábados e domingos" continua pulando também o sábado).
- `DIAS_FECHADOS` no `.env` define os dias fechados (0 = segunda ... 6 = domingo; padrão `6`). Ex.: `DIAS_FECHADOS=5,6` fecha sábado e domingo.

## [0.17.0-alfa] - 2026-10-20

### Alterado
- **Na Disponibilidade, clicar em "Livre" abre a janela de nova reserva ali mesmo**, já com a data, o ambiente e o horário clicados, em vez de ir para a Agenda. Depois de confirmar, a pessoa continua na mesma grade (mesma data e mesmo filtro de ambiente), já com o horário aparecendo como reservado. Se algo der errado (conflito, campo faltando), a janela reabre na própria Disponibilidade.
- Sem JavaScript, ou abrindo o link em nova aba, o "Livre" continua levando para a Agenda com a reserva preenchida.

## [0.16.0-alfa] - 2026-10-20

### Alterado
- **Hoje, horário que já terminou não pode ser reservado.** Na lista de horários, os de hoje que já acabaram aparecem como "(encerrado)" e não podem ser escolhidos; a lista se atualiza sozinha a cada minuto com a janela aberta. O sistema também recusa ao salvar ("Já passou hoje: 07:50..."), inclusive nos horários adicionais. Um horário em andamento ainda pode ser reservado até o fim dele.
- O relógio usado é o do servidor, não o do computador de quem reserva.
- Na edição, a reserva que já tem um horário encerrado hoje pode ser salva sem mudar o horário (ex.: corrigir a turma); só a troca para outro horário encerrado é recusada.
- Quando não sobra nenhum horário livre hoje, o formulário avisa para escolher outra data.

## [0.15.1-alfa] - 2026-10-20

### Alterado
- A nova reserva já vem com o **Laboratório de Informática** escolhido no campo Ambiente (antes vinha o primeiro da lista em ordem alfabética, o Anfiteatro). O atalho da grade de Disponibilidade continua abrindo no ambiente clicado, e a edição mantém o ambiente da reserva. Para trocar o padrão, use `AMBIENTE_PADRAO` no `.env` com o código do ambiente.

## [0.15.0-alfa] - 2026-10-20

### Adicionado
- **O administrador reserva em nome de um professor.** Na nova reserva, o campo **Professor** vira uma lista com os professores e administradores ativos (começa no próprio administrador). A reserva fica em nome da pessoa escolhida: aparece na agenda dela, ela pode editar e excluir como qualquer reserva sua, e recebe um e-mail avisando quem reservou. Vale também para séries recorrentes e vários horários.
- Professores e coordenação continuam reservando só em nome próprio. Na edição, a reserva mantém o dono que já tem.

## [0.14.0-alfa] - 2026-10-20

### Adicionado
- **Tela "Turmas e segmentos"** (menu do usuário, só para o administrador), no mesmo estilo de "Usuários e grupos":
  - lista de turmas agrupada por segmento, com busca (sem diferenciar acentos), filtro por segmento e por situação (ativas, inativas, todas) e o número de reservas futuras e totais de cada turma;
  - cadastrar e editar turma (nome e segmento), com **"Salvar e cadastrar outra"** para lançar várias turmas do mesmo segmento seguidas; nome repetido é recusado sem diferenciar maiúsculas;
  - **Ativar/Desativar** com um clique: turma desativada some da nova reserva e continua nas reservas antigas;
  - excluir só turmas sem reservas e segmentos sem turmas (os outros podem ser desativados);
  - aba **Segmentos**: criar, renomear, mudar a posição nas listas e desativar.

### Corrigido
- **Baixar backup** passa a incluir segmentos e turmas. Desde a 0.13.0-alfa o arquivo não trazia essas tabelas e não poderia ser restaurado.
- Testes que às vezes falhavam sem motivo: procuravam textos curtos (ex.: "9Z") que podiam aparecer por acaso no código aleatório da política de segurança.

## [0.13.0-alfa] - 2026-10-20

**Exige `python manage.py migrate`** (migração 0015, que converte as reservas existentes). Faça um backup do banco antes (no PythonAnywhere, uma cópia do `db.sqlite3`).

### Alterado
- **Turma e segmento agora são cadastros no banco**, como já eram ambientes e horários. Cada turma pertence a um segmento (EF I, EF II, EM) e cada reserva aponta para uma turma; o segmento da reserva vem da turma.
- **Nova reserva sem o campo Segmento.** A turma é escolhida numa lista, com uma linha suave separando os segmentos, e o segmento da turma escolhida aparece numa etiqueta ao lado de **Turma**.
- A migração cria os 3 segmentos e uma lista inicial de turmas (1º ao 5º A, 6º ao 9º A, 1º ao 3º EM A) e transforma cada turma já usada nas reservas em cadastro, no segmento em que ela era usada. Nenhuma reserva muda de turma ou de segmento. Dá para voltar com `migrate agendamentos 0014`.
- Turmas e segmentos são mantidos em **Administração (avançado)** → Turmas / Segmentos (a partir da 0.14.0-alfa, também na tela **Turmas e segmentos**). Turma desativada some da nova reserva, mas continua nas reservas antigas; turma com reservas não pode ser excluída.
- A busca da Agenda também encontra pelo segmento (ex.: "EM"). O admin filtra reservas por turma e por segmento.

### Corrigido
- `popular_demo --limpar` voltou a apagar as reservas de demonstração (desde a 0.11.0-alfa elas ficavam sem dono em vez de sumir).

## [0.12.6-alfa] - 2026-10-20

### Alterado
- A lista suspensa de horários passa a ser desenhada pelo sistema (nos navegadores que permitem, como Chrome e Edge recentes), com o visual dos outros campos e uma **linha bem suave** separando os turnos. Nos demais navegadores continua a lista padrão, com a linha do próprio navegador.

### Corrigido
- Esc com a lista de horários aberta fecha só a lista, e não a janela da reserva inteira.

## [0.12.4-alfa] - 2026-10-20

### Alterado
- A linha que separa os turnos na lista de horários ficou bem suave, quase da cor do fundo (no tema escuro, um tom próximo do fundo escuro).

## [0.12.3-alfa] - 2026-10-20

### Adicionado
- Na lista de horários da reserva, uma linha fina separa os turnos (entre 11:30 e 13:00 e entre 17:30 e 19:00).

## [0.12.2-alfa] - 2026-10-20

### Alterado
- A lista de horários da reserva volta a ser uma lista simples, sem os títulos Matutino, Vespertino e Noturno. O turno continua aparecendo na etiqueta ao lado de **Horário**.

## [0.12.1-alfa] - 2026-10-20

### Adicionado
- Ao lado do rótulo **Horário**, na nova reserva e na edição, aparece o turno do horário escolhido (Matutino, Vespertino ou Noturno), com a mesma cor das etiquetas da agenda. Muda na hora em que outro horário é escolhido.

## [0.12.0-alfa] - 2026-10-20

### Alterado
- **Nova reserva sem o campo Turno.** A lista de horários mostra todos os horários agrupados em Matutino, Vespertino e Noturno, e o turno da reserva vem do horário escolhido (no banco, cada horário já pertence a um turno). Vale também para a edição.
- Com "+ Adicionar horário", dá para juntar horários de turnos diferentes no mesmo dia (ex.: uma aula de manhã e outra à tarde). Cada reserva fica no turno do seu horário.

## [0.11.0-alfa] - 2026-10-20

Rodada de melhorias a partir de uma revisão de testes. **Exige `python manage.py migrate`** (migração 0014).

### Adicionado
- **Tela "Usuários e grupos"** (menu do usuário, só para o administrador). Sem precisar do painel avançado:
  - lista com busca (sem diferenciar acentos) e filtros: aguardando liberação, professores, coordenação, administradores, desativados;
  - criar conta (a pessoa recebe por e-mail o link para definir a senha), editar nome, e-mail, papel e grupos;
  - **Liberar** quem se cadastrou com um clique;
  - desativar (com opção de liberar as reservas futuras) e reativar contas; reenviar o link de senha;
  - criar, editar e excluir grupos, com membros e permissões. O grupo "Professores" não pode ser excluído nem renomeado.
  - O sistema impede o administrador de tirar o próprio acesso e de rebaixar ou desativar o último administrador.
- **Baixar backup** no menu do administrador: um arquivo JSON com usuários, grupos, ambientes, horários e reservas.
- **Cadastro confirma o e-mail**: a conta só é criada depois do código de 6 dígitos enviado para o endereço informado. O pedido vale por 1 hora.
- `CADASTRO_DOMINIOS` no `.env` limita o cadastro a domínios da escola (ex.: `csfx.com.br`).
- **Trocar o e-mail no perfil também pede o código**, enviado para o endereço novo; o antigo recebe um aviso.
- Quando a coordenação edita ou exclui a reserva de outra pessoa, **o dono recebe um e-mail** com o que mudou e quem mudou.
- **Páginas de erro** (400, 403, 404, 500 e falha de CSRF) com o visual do sistema e botão para voltar.
- **Política de segurança de conteúdo (CSP)** em todas as páginas: o navegador só executa scripts do próprio sistema e do cdnjs. O Chart.js é conferido por hash (SRI). Um script injetado numa página não roda.
- Disponibilidade: **escolher um ambiente só** (bom no celular).

### Alterado
- **Excluir uma conta não apaga mais o histórico**: as reservas ficam, sem dono. O normal agora é desativar a conta pela tela de usuários.
- **Reservas que já aconteceram fazem parte do histórico**: o professor não as exclui (só a coordenação), e excluir uma série nunca apaga as datas passadas.
- **A sessão termina ao fechar o navegador** e depois de 8 horas sem uso (`SESSAO_HORAS`, `SESSAO_FECHA_COM_NAVEGADOR`). Antes durava 2 semanas.
- O cadastro não revela mais se um e-mail já tem conta: o dono do e-mail recebe um aviso e a tela é a mesma de um cadastro novo.
- Disponibilidade: no celular, a coluna do horário e o nome do turno ficam fixos ao rolar a grade para o lado.
- Calendário: carrega **um mês por vez** em vez do histórico inteiro. O mês exibido fica no endereço.
- Nova reserva já começa no dia de hoje, e **Cancelar** limpa o formulário e os horários adicionados.
- Os números do resumo da Agenda e do Calendário saem de uma consulta só.
- `emails_dev/` apaga sozinho os arquivos com mais de 7 dias.

### Testes
- 195 testes (eram 136). Novos casos: corrida entre duas pessoas reservando o mesmo horário, série sem nenhum horário livre, filtro com data inválida, limite de códigos na primeira etapa do login, cookie de navegador confiável adulterado, política de CSP e scripts/estilos inline nas páginas.

## [0.10.0-alfa] - 2026-10-20

### Adicionado
- Em desenvolvimento, cada e-mail (inclusive o código de acesso) aparece no terminal do servidor e também fica salvo em `emails_dev/`, um arquivo por mensagem. Assim o código pode ser lido mesmo sem ver o terminal. A pasta está no `.gitignore`. Produção não muda.

## [0.9.1-alfa] - 2026-10-19

### Corrigido
- O guia de publicação contava com o MySQL, mas o PythonAnywhere **não oferece MySQL em contas gratuitas** (desde 2026). A publicação gratuita passa a usar **SQLite** (`DB_ENGINE=django.db.backends.sqlite3`).

### Alterado
- SQLite pronto para produção: caminho relativo vale a partir da pasta do projeto, e as gravações esperam a vez (até 20 s) em vez de falhar com "database is locked". Os testes usam as mesmas opções.
- Guia `docs/PUBLICAR_PYTHONANYWHERE.md` reescrito: envio do código por `.zip` ou GitHub, `.env` com SQLite, backup do banco com cópia segura e como migrar para MySQL num plano pago.

## [0.9.0-alfa] - 2026-10-19

Preparação para publicar na web (PythonAnywhere gratuito). Guia em `docs/PUBLICAR_PYTHONANYWHERE.md`.

### Adicionado
- `EMAIL_PROVEDOR` no `.env` escolhe como os e-mails saem: `smtp` (padrão, ex.: Gmail com senha de app), `brevo` ou `mailgun` (por API, via django-anymail) ou `console`.
- Comando `python manage.py testar_email destino@...` para conferir o envio antes de depender dele para entrar.
- Em produção: WhiteNoise para servir CSS/JS/logo com cache longo, cache no banco (limite de login válido para todos os processos), `CSRF_TRUSTED_ORIGINS` a partir de `ALLOWED_HOSTS` e erros no log do servidor.

### Alterado
- Produção confia no cabeçalho HTTPS do proxy (`X-Forwarded-Proto`) e deixa o redirecionamento para HTTPS a cargo do provedor ("Force HTTPS").
- Conexões com o MySQL são reaproveitadas por até 4 minutos e conferidas antes do uso. O MySQL usa `utf8mb4` em qualquer servidor.
- O `manage.py` lê o `.env` antes de escolher as configurações, então `DJANGO_SETTINGS_MODULE=core.settings.prod` no `.env` vale também para os comandos.
- Se o provedor de e-mail falhar no login, aparece um aviso claro em vez de erro 500, e a falha vai para o log.

## [0.8.0-alfa] - 2026-10-19

**Exige `python manage.py migrate`** (tabela de códigos de verificação). Em produção, o **SMTP precisa estar configurado** no `.env`; sem ele, ninguém consegue receber o código e entrar.

### Adicionado
- **Verificação em duas etapas por e-mail (MFA) para todos os usuários.** Depois da senha correta, o sistema envia um código de 6 dígitos para o e-mail da conta; o acesso só é liberado com o código.
  - O código vale por 10 minutos, é de uso único e aceita até 5 tentativas. O banco guarda só o hash, nunca o código.
  - "Reenviar código" com espera de 60 segundos e limite de 6 códigos por hora. Pedir um código novo invalida o anterior.
  - A etapa do código precisa ser concluída em até 30 minutos depois da senha. "Voltar para o login" cancela.
  - Opção **"Confiar neste navegador por 30 dias"**: o navegador não pede o código nesse período. Vale só para aquela conta, e trocar a senha cancela a confiança.
  - O login do `/admin/` agora passa pela mesma verificação.
  - Contas sem e-mail não conseguem entrar e recebem um aviso para falar com a coordenação.
  - Tudo é configurável no `.env` (`MFA_ATIVO`, `MFA_CODIGO_MINUTOS`, `MFA_MAX_TENTATIVAS`, `MFA_REENVIO_SEGUNDOS`, `MFA_MAX_CODIGOS_POR_HORA`, `MFA_CONFIAR_DIAS`). `MFA_ATIVO=false` desliga a verificação em caso de emergência.
  - O admin mostra quando os códigos foram pedidos e usados (só consulta).

## [0.7.0-alfa] - 2026-10-19

**Exige `python manage.py migrate`**: a migração 0012 converte as contas existentes.

### Alterado
- **Fim do nome de usuário para usuários comuns.** O cadastro pede só **Nome, E-mail e Senha**, e o login é feito pelo **e-mail** (sem diferenciar maiúsculas). Internamente o nome de usuário passa a ser o próprio e-mail e nunca é pedido nem mostrado.
- Só o **administrador** (superusuário) mantém o nome de usuário: pode entrar com ele ou com o e-mail. Uma pessoa comum que tente entrar com um nome de usuário é recusada.
- O perfil tem só **Nome** e **E-mail**. Ao trocar o e-mail, o login passa a ser o e-mail novo.
- O menu do usuário, o perfil e o e-mail de recuperação de senha mostram o e-mail em vez do nome de usuário.
- O comando `criar_usuario_teste` recebe `--email` e `--nome` e cria um professor no grupo Professores. Antes criava com `is_staff`, o que hoje daria acesso de coordenação.

## [0.6.0-alfa] - 2026-10-19

### Alterado
- **Menu do usuário** no topo: o ícone de perfil virou um menu com o nome e o papel da pessoa (Administrador, Coordenação, Professor ou Aguardando liberação), e com as opções **Meu perfil**, **Administração** (só coordenação e superusuário) e **Sair**.
- O link "Administração" saiu do menu principal, e o botão "Sair" agora fica dentro do menu do usuário.
- O menu fecha ao clicar fora ou com Esc, e pode ser usado pelo teclado (setas para cima e para baixo).

## [0.5.0-alfa] - 2026-10-19

### Adicionado
- Botão **"+ Adicionar horário"** na nova reserva: é possível reservar vários horários do mesmo turno, no mesmo dia e ambiente, de uma vez. Cada linha pode ser removida com "×"; horários já escolhidos ou reservados ficam indisponíveis nas outras linhas, e o botão se desativa quando não sobra horário livre. Para o superusuário, os horários adicionais se combinam com a recorrência (ex.: 2 horários × 3 semanas = 6 reservas).
- As reservas criadas juntas formam um grupo ("Vários horários" no cartão) e podem ser excluídas de uma vez.

### Alterado
- Os conflitos passam a ser listados com data e horário (ex.: "30/10 (Sex) às 08:40"). Sempre que a criação envolve mais de uma reserva, dá para criar só as livres.
- O e-mail de aviso de várias reservas lista cada data e horário criado.

## [0.4.0-alfa] - 2026-10-19

### Alterado
- O professor (usuário padrão) vê apenas as próprias reservas em todo o sistema. Na Disponibilidade, os horários reservados por outras pessoas aparecem só como "Reservado", sem turma nem nome; os dele aparecem como "Sua reserva". A coordenação e o superusuário continuam vendo os detalhes.
- Agenda, Histórico, Calendário, Relatórios e PDF já mostravam ao professor só as reservas dele. Agora há testes que garantem isso, inclusive com `?todos=1` no endereço.

## [0.3.0-alfa] - 2026-10-19

### Alterado
- O botão que trocava entre "Ver todos" e "Ver só os meus" virou um seletor único **Meus | Todos**, que mostra qual opção está ativa. Aparece na Agenda, no Histórico, no Calendário e nos Relatórios.
- O **superusuário** abre essas telas já em "Todos"; a coordenação continua abrindo em "Meus". A escolha é mantida ao filtrar, limpar, paginar e exportar o PDF.

## [0.2.0-alfa] - 2026-10-19

### Adicionado
- Na Disponibilidade, o **superusuário** pode clicar num horário ocupado para alterar aquela reserva. Depois de salvar ou cancelar, volta para a grade do mesmo dia. Horários já encerrados não têm o link, e os demais perfis continuam vendo a célula só como informação.

## [0.1.1-alfa] - 2026-10-19

### Alterado
- O botão da coordenação "Ver de todos" passou a se chamar "Ver todos".

## [0.1.0-alfa] - 2026-10-19

### Adicionado
- Comando `python manage.py popular_demo`: cria 5 professores fictícios (`demo_*`, sem senha utilizável) e cerca de 80 agendamentos em dias úteis, nas 3 semanas anteriores e nas 3 seguintes, com 2 séries semanais. Com `--limpar`, remove só esses dados.

### Alterado
- Os gráficos dos relatórios ficam 2 por linha, em vez de 3 e 1 sozinho embaixo.

## [0.0.3-alfa] - 2026-10-19

Correções encontradas no teste do formulário pelo navegador.

### Corrigido
- O menu do topo transbordava (rolagem horizontal) em telas entre 900 e 1300 px, e o botão ☰ aparecia também em telas largas.
- "Pular sábados e domingos" aparecia mesmo sem recorrência, porque o atributo `hidden` perdia para o CSS.
- Conflito ao editar mostrava uma segunda mensagem técnica ("Agendamento com este Data, Ambiente e Horario já existe").
- Os erros do formulário apareciam duas vezes (no topo e junto dos campos).
- A página de edição mostrava no subtítulo a data ainda não salva quando havia erro.

## [0.0.2-alfa] - 2026-10-19

Reestruturação completa. **Exige `python manage.py migrate`**: os agendamentos
existentes são convertidos automaticamente (faça backup antes).

### Adicionado
- Ambientes e horários cadastrados no banco e editáveis pelo admin, com opção de desativar.
- Página **Disponibilidade**: grade do dia com todos os ambientes; um clique num horário livre abre a reserva preenchida.
- O formulário marca os horários já reservados no ambiente e na data escolhidos.
- Recorrência **semanal**, além da diária, com opção de pular fins de semana.
- Antes de criar uma série, o sistema lista as datas em conflito e pergunta se deve criar só as livres. A série é gravada numa transação e pode ser excluída inteira.
- Grupo **Professores**: só membros (e administradores) criam reservas. Contas novas aguardam liberação.
- A coordenação (`is_staff`) vê, edita e exclui as reservas de todos ("Ver de todos").
- Recuperação de senha por e-mail e troca de senha no perfil.
- Bloqueio temporário do login após várias tentativas erradas.
- Relatórios com nomes legíveis, gráfico por dia da semana, lista por turma e filtro de período e ambiente.
- PDF em paisagem, com logo, filtros e coluna de professor para a coordenação.
- Admin com filtros, busca, navegação por data e exportação para CSV.
- Tema escuro que segue o sistema, layout para celular e menu único em todas as páginas.
- 75 testes automatizados, README e documentação de acesso.

### Alterado
- Configurações separadas em `core.settings.dev`, `prod` e `test`. Os testes agora usam `--settings=core.settings.test`.
- Views divididas por assunto em `agendamentos/views/`; regras de recorrência, PDF e login em `agendamentos/services/`.
- Todas as páginas herdam de um template base; CSS (`app.css`) e scripts saíram dos templates.
- A unicidade da reserva passou a ser data + ambiente + horário (o turno vem do horário). Índices por usuário/data e data/ambiente.
- "Passado" e "futuro" consideram o horário de término da aula.
- Edição de reserva numa página própria, com o mesmo formulário da criação.
- O arquivo `style.css` antigo (54 KB) e o Bootstrap deixaram de ser usados.

### Corrigido
- O histórico mostrava "Nenhum agendamento passado" mesmo quando havia agendamentos.
- Os cartões "Agendamentos" e "Próximos" da página inicial mostravam o mesmo número.
- A paginação perdia os filtros ao trocar de página.
- O e-mail do perfil aceitava qualquer texto, inclusive vazio.
- O login ignorava o `?next=` e sempre levava à página inicial; agora volta à página pedida (só endereços do próprio site).
- O Chart.js era carregado sem versão fixa.

### Removido
- `temp.html`, `output.log` e o `ANALISE_PROJETO.md` desatualizado.
- `criar_usuario_teste.py` com senha fixa, substituído pelo comando
  `python manage.py criar_usuario_teste` (gera senha aleatória).

## [0.0.1-alfa] - 2026-10-19

Primeira versão sob controle de versão, já com as correções de LOGIN_URL,
recorrência por quantidade de dias, fuso horário, XSS e mensagens de erro do registro.
