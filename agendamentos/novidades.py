"""Página "Novidades": o que mudou, em linguagem simples, para quem usa o sistema.

Diferente do CHANGELOG.md (técnico, para quem mantém o sistema). Cada novidade diz para quem vale:
'todos', 'coordenacao' (coordenação e administrador) ou 'administrador'. A mais nova vem primeiro;
ao publicar algo que os professores vão notar, acrescente um bloco no topo de NOVIDADES.
"""

NOVIDADES = [
    {
        'id': '2026-11-24b',
        'titulo': 'Observação na reserva',
        'data': '24/11/2026',
        'itens': [
            ('todos', 'Ao reservar, você pode escrever o que vai precisar (projetor, um programa instalado, fones...). A observação aparece na sua reserva, no lembrete da véspera e no calendário.'),
            ('todos', 'O "Desfazer" depois de excluir uma reserva ficou mais confiável: às vezes ele dizia que o prazo tinha acabado logo em seguida.'),
            ('coordenacao', 'Em Reservas, o filtro "Com observação" mostra o que precisa ser preparado. Junto com "Hoje", vira a lista do dia.'),
        ],
    },
    {
        'id': '2026-11-24',
        'titulo': 'QR da porta sem precisar entrar',
        'data': '24/11/2026',
        'itens': [
            ('todos', 'O QR code na porta de cada ambiente agora mostra os horários livres sem pedir login. Para reservar, é só tocar em "Reservar" e entrar com sua conta.'),
        ],
    },
    {
        'id': '2026-11-13',
        'titulo': 'Turmas do ano certo e lista de espera mais esperta',
        'data': '13/11/2026',
        'itens': [
            ('todos', 'Na nova reserva, a lista de turmas mostra só as do ano da data escolhida. Se você escolher uma data do ano que vem, aparecem as turmas do ano que vem.'),
            ('todos', '"Avise-me se liberar" agora também avisa quando alguém muda uma reserva de dia, horário ou ambiente e o horário antigo fica livre.'),
            ('coordenacao', 'Na Agenda, clicar na reserva de qualquer professor abre a alteração (antes era só pela página Reservas).'),
        ],
    },
    {
        'id': '2026-11-11',
        'titulo': 'Mais fácil de ler e de tocar',
        'data': '11/11/2026',
        'itens': [
            ('todos', 'Modo escuro: a página atual, o filtro escolhido e o horário selecionado ficaram com letra escura sobre a cor de destaque, mais fácil de ler.'),
            ('todos', 'No celular, o número da reserva (#123), "Mais filtros" e os interruptores da Aparência ficaram maiores para o dedo.'),
            ('todos', 'Quem usa leitor de tela agora ouve a explicação de cada campo dos formulários.'),
            ('todos', 'Lista de espera: se a reserva excluída já foi oferecida a alguém da fila, o "Desfazer" avisa que o horário está guardado para essa pessoa.'),
            ('administrador', 'Desativar uma conta liberando as reservas futuras deixa cada uma registrada em Alterações de reservas.'),
            ('administrador', 'Marcar como "sem aula" um dia que já passou não apaga mais as aulas que aconteceram.'),
        ],
    },
    {
        'id': '2026-11-05',
        'titulo': 'Página Reservas mais enxuta',
        'data': '05/11/2026',
        'itens': [
            ('todos', 'O card Hoje mostra só o turno de agora (de manhã, a manhã). "Ver todos os turnos" mostra o resto.'),
            ('todos', 'Horário cuja aula já começou aparece com borda tracejada e "já começou".'),
            ('todos', 'Suas reservas aparecem mais para cima. Quem ainda não reservou não vê mais números zerados nem a busca vazia.'),
            ('todos', 'No celular, o card Hoje ficou compacto e os horários ficaram maiores para o dedo. O primeiro horário livre de cada ambiente aparece marcado com "próximo", e a nova reserva fica no "+" da barra de baixo.'),
            ('todos', 'Agenda: os horários de hoje que já passaram começam escondidos (o botão "Mostrar passados" mostra), e a aula que já começou aparece com borda tracejada amarela.'),
            ('todos', 'Agenda no celular: menos botões no topo, horários maiores para o dedo e a hora de início em destaque.'),
        ],
    },
    {
        'id': '2026-11-04',
        'titulo': 'Modo escuro no menu',
        'data': '04/11/2026',
        'itens': [
            ('todos', 'O modo escuro saiu do topo da tela: agora é o interruptor "Modo escuro" no menu com o seu nome, junto de Alto contraste e Tamanho da letra.'),
            ('administrador', 'Configurações também fica nesse menu, com o ícone de engrenagem.'),
        ],
    },
    {
        'id': '2026-10-30b',
        'titulo': 'Repetir a semana e resumo por e-mail',
        'data': '30/10/2026',
        'itens': [
            ('todos', 'Em Reservas, no menu ⋯, "Repetir a semana" copia as suas reservas da semana passada para esta (ou desta para a próxima). Antes de confirmar, você vê quais dão certo e desmarca o que não quer.'),
            ('todos', 'No domingo chega um e-mail com as suas reservas da semana, com o arquivo para o calendário. Para não receber, desligue o lembrete em Meu perfil.'),
            ('todos', 'Se um ambiente for bloqueado e a sua reserva cancelada, o e-mail mostra os outros ambientes livres no mesmo horário.'),
            ('todos', 'Errar a senha de outra pessoa da escola não trava mais a sua entrada: o bloqueio agora é por conta.'),
            ('coordenacao', 'Em Relatórios, o "Mapa de uso" mostra quais horários e dias da semana ficam mais cheios e quais nunca são reservados.'),
            ('administrador', 'O backup diário chega no seu e-mail (pode desligar em Configurações). O endereço /saude/ diz se o site está no ar, para ligar um aviso de queda.'),
        ],
    },
    {
        'id': '2026-10-30',
        'titulo': 'Horários sem login no celular',
        'data': '30/10/2026',
        'itens': [
            ('todos', 'Na página de horários aberta a todos (botão "Ver horários" na tela de entrada), o celular mostra um cartão por ambiente com os horários livres em botões. Deslize o dedo para trocar o dia.'),
            ('todos', 'No topo: os próximos dias de aula em botões, com quantos horários livres cada um tem, o próximo horário livre para reservar com um toque e o filtro de turno.'),
            ('todos', 'O ícone de compartilhar manda o link do dia, por exemplo para o grupo dos professores.'),
        ],
    },
    {
        'id': '2026-10-29c',
        'titulo': 'Mais segurança',
        'data': '29/10/2026',
        'itens': [
            ('todos', '"Esqueci minha senha" aceita até 3 pedidos por hora para o mesmo e-mail.'),
            ('coordenacao', 'Na planilha dos Relatórios, um texto que começa com "=" aparece como texto e não vira fórmula no Excel.'),
            ('administrador', 'Configurações → Segurança: quem entrou, senhas erradas, bloqueios, "Ver como", backups e mudanças de conta.'),
            ('administrador', 'Para baixar o backup, confirme a sua senha.'),
        ],
    },
    {
        'id': '2026-10-29b',
        'titulo': 'Novidades no rodapé',
        'data': '29/10/2026',
        'itens': [
            ('todos', 'O link para esta página fica no rodapé, junto com o número da versão. Um ponto vermelho avisa quando há algo novo.'),
            ('todos', 'No fim desta página, a lista de todas as versões do sistema, da primeira até hoje.'),
            ('todos', 'O sistema passa a se chamar Sistema de Agendamentos FESFX.'),
            ('todos', 'O sistema está em fase de teste (alfa): por isso o número da versão começa com 0 e termina com "alfa".'),
        ],
    },
    {
        'id': '2026-10-29',
        'titulo': 'Mais simples e mais claro',
        'data': '29/10/2026',
        'itens': [
            ('todos', 'Esta página: as novidades do sistema, explicadas sem termos técnicos.'),
            ('todos', 'Cada ambiente volta a ter uma reserva por horário (saiu a reserva por quantidade de equipamentos).'),
            ('coordenacao', 'Relatórios, PDF e planilha mostram os segmentos por extenso: Ensino Fundamental 1, Ensino Fundamental 2 e Ensino Médio.'),
        ],
    },
    {
        'id': '2026-10-28',
        'titulo': 'Reservar e acompanhar',
        'data': '28/10/2026',
        'itens': [
            ('todos', 'Durante a aula, dá para reservar o horário até faltarem 15 minutos para ele terminar.'),
            ('todos', 'O botão "Excluir reserva" aparece também na janela de editar a reserva. Excluiu por engano? Use "Desfazer" no aviso.'),
            ('todos', 'O sininho no topo mostra o que espera você: horário guardado da lista de espera e aulas para confirmar o uso.'),
        ],
    },
    {
        'id': '2026-10-27',
        'titulo': 'Uma tela mais fácil de usar',
        'data': '27/10/2026',
        'itens': [
            ('todos', 'Na nova reserva, os horários do dia aparecem como botões: toque em um para escolher e em outros para acrescentar.'),
            ('todos', 'A Agenda abre no horário de agora e tem legenda de cores. No computador, dá para arrastar uma reserva sua para outro horário livre.'),
            ('todos', 'O Calendário tem a visão de semana, além da de mês.'),
            ('todos', 'A busca mostra os resultados enquanto você digita, sem recarregar a página.'),
            ('todos', 'No celular: uma barra embaixo com Reservas, Agenda, Calendário, Histórico e o botão "+" de nova reserva. Deslize para o lado para trocar o dia na Agenda.'),
            ('todos', 'Acessibilidade, no menu com o seu nome: alto contraste, letra maior e modo compacto.'),
            ('todos', 'Lista de espera: no turno lotado, toque em "Avise-me". Se um horário liberar, ele fica guardado para você por um tempo.'),
            ('todos', 'Depois da aula, marque "Usei" ou "Não usei". Ajuda a coordenação a ver o uso de verdade dos ambientes.'),
            ('todos', 'Tecla "?" mostra os atalhos de teclado; "Imprimir" na Agenda gera a folha do dia.'),
            ('coordenacao', 'Relatórios com o uso de verdade (usadas, não usadas e sem resposta) e a tabela de reservas não usadas por professor.'),
            ('administrador', 'Turmas de cada professor (em Usuários ou na tela da turma): na reserva, ele vê só as turmas dele.'),
            ('administrador', 'QR code para a porta de cada ambiente e opção de ligar os computadores antes da aula.'),
        ],
    },
]


def para(usuario):
    """As novidades que valem para a pessoa (o professor não vê o que é só da coordenação ou do administrador)"""
    papeis = {'todos'}
    if usuario.is_staff or usuario.is_superuser:
        papeis.add('coordenacao')
    if usuario.is_superuser:
        papeis.add('administrador')
    blocos = []
    for bloco in NOVIDADES:
        itens = [texto for quem, texto in bloco['itens'] if quem in papeis]
        if itens:
            blocos.append({**bloco, 'itens': itens})
    return blocos


def mais_recente():
    """O id da novidade mais nova (o menu mostra um ponto até a pessoa abrir a página)"""
    return NOVIDADES[0]['id'] if NOVIDADES else ''


# Todas as versões, uma linha cada, da mais nova para a mais antiga (o detalhe técnico fica no CHANGELOG.md).
# A cada entrega, acrescente a versão no topo.
VERSOES = [
    ('0.67.0-alfa', '24/11/2026', 'Observação na reserva (o que você vai precisar), filtro "Com observação" e o Desfazer mais confiável.'),
    ('0.66.0-alfa', '24/11/2026', 'QR da porta abre os horários do ambiente sem precisar entrar.'),
    ('0.65.0-alfa', '19/11/2026', 'Editar usuário: a lista de turmas some quando o papel é Administrador.'),
    ('0.64.0-alfa', '19/11/2026', 'Tarefa diária (backup e lembretes) chamada por um computador da escola, já que o PythonAnywhere gratuito não agenda mais tarefas.'),
    ('0.63.0-alfa', '13/11/2026', 'Decisões das regras: coordenação clica nas reservas na Agenda, lista de espera quando a reserva muda de lugar e turmas só do ano da data.'),
    ('0.62.0-alfa', '11/11/2026', 'Revisão geral: correções na lista de espera e no histórico, acessibilidade (leitor de tela, contraste, toque) e testes de ponta a ponta.'),
    ('0.61.0-alfa', '11/11/2026', 'Reservas e Agenda mais limpas, principalmente no celular, e ajustes de duas simulações de uso em produção.'),
    ('0.60.0-alfa', '04/11/2026', 'Revisão de segurança: senhas com Argon2, MySQL estrito, endereço do admin configurável e análise automática do código.'),
    ('0.59.0-alfa', '30/10/2026', 'Repetir a semana, resumo da semana por e-mail, mapa de uso, backup por e-mail e bloqueio de login por conta.'),
    ('0.58.0-alfa', '30/10/2026', 'Horários sem login no celular: dias em botões, próximo horário livre, filtro de turno e compartilhar.'),
    ('0.57.0-alfa', '30/10/2026', 'Horários sem login mais fáceis no celular: um cartão por ambiente com os horários livres em botões.'),
    ('0.56.0-alfa', '29/10/2026', 'Mais segurança: registro de segurança, backup com senha, limite no "Esqueci minha senha" e planilha sem fórmulas.'),
    ('0.55.0-alfa', '29/10/2026', 'Correções de um teste de qualidade: links quebrados, contraste no tema escuro e mensagens mais claras.'),
    ('0.54.0-alfa', '29/10/2026', 'Versões numeradas como alfa: o sistema ainda está em fase de teste.'),
    ('0.53.0-alfa', '29/10/2026', 'Novidades e o histórico de versões no rodapé da página; o nome do sistema passa a ser FESFX.'),
    ('0.52.0-alfa', '29/10/2026', 'Página Novidades; cada ambiente volta a ter uma reserva por horário (saíram os equipamentos com unidades).'),
    ('0.51.0-alfa', '28/10/2026', 'Segmento por extenso nos relatórios, no PDF e na planilha.'),
    ('0.50.1-alfa', '28/10/2026', 'Nome do ambiente nas mensagens sem "no/do" errado.'),
    ('0.50.0-alfa', '28/10/2026', 'Saiu a troca de horário entre professores.'),
    ('0.49.0-alfa', '28/10/2026', 'Dá para reservar durante a aula até faltarem 15 minutos; "Excluir" na janela de editar.'),
    ('0.48.2-alfa', '28/10/2026', 'O sininho e o título da aba mostram o mesmo número.'),
    ('0.48.1-alfa', '28/10/2026', 'Botão Imprimir da Agenda com o visual certo.'),
    ('0.48.0-alfa', '27/10/2026', 'Horários em botões na nova reserva, legenda e linha do "agora" na Agenda, e várias melhorias de uso.'),
    ('0.47.1-alfa', '27/10/2026', 'Busca e filtros mostram os resultados sem recarregar a página.'),
    ('0.47.0-alfa', '27/10/2026', 'No celular: barra embaixo da tela e deslizar o dedo para trocar o dia.'),
    ('0.46.1-alfa', '27/10/2026', 'Revisão da interface em todas as telas.'),
    ('0.46.0-alfa', '27/10/2026', 'Alto contraste e letra maior.'),
    ('0.45.3-alfa', '27/10/2026', 'Abas de Configurações em uma linha só.'),
    ('0.45.2-alfa', '27/10/2026', 'Transição suave entre as páginas.'),
    ('0.45.1-alfa', '27/10/2026', 'Mensagens do rodapé com visual novo.'),
    ('0.45.0-alfa', '27/10/2026', 'A página não volta mais para o topo depois de uma ação.'),
    ('0.44.0-alfa', '27/10/2026', 'Professor ligado às suas turmas: na reserva, ele vê só as turmas dele.'),
    ('0.43.0-alfa', '27/10/2026', 'Professor ligado a segmentos.'),
    ('0.42.0-alfa', '27/10/2026', 'Cadastro dos professores a partir de uma lista.'),
    ('0.41.0-alfa', '27/10/2026', 'Troca de horário entre professores (retirada na 0.50.0-alfa).'),
    ('0.40.0-alfa', '27/10/2026', 'Prazo da lista de espera e confirmação de uso nas Configurações.'),
    ('0.39.1-alfa', '27/10/2026', 'A confirmação de uso virou um card por cima da página.'),
    ('0.39.0-alfa', '27/10/2026', 'Confirmação de uso obrigatória ao entrar.'),
    ('0.38.0-alfa', '23/10/2026', 'Botões "Usei" e "Não usei" depois da aula.'),
    ('0.37.0-alfa', '22/10/2026', 'Saudação na tela inicial ("Olá, Ana! Bom dia.").'),
    ('0.36.1-alfa', '22/10/2026', 'Botões de Reservas sempre na mesma linha, também no celular.'),
    ('0.36.0-alfa', '22/10/2026', 'Tabelas viram cartões no celular.'),
    ('0.35.2-alfa', '22/10/2026', 'Barra de reservas marcadas sem quebrar de linha.'),
    ('0.35.1-alfa', '22/10/2026', 'Botão Voltar no Modo TV.'),
    ('0.35.0-alfa', '22/10/2026', 'Número de cada reserva (#245).'),
    ('0.34.0-alfa', '22/10/2026', 'Filtros no Histórico.'),
    ('0.33.2-alfa', '22/10/2026', '"Em andamento" de volta embaixo de "Livre" na Agenda.'),
    ('0.33.1-alfa', '22/10/2026', 'A aula aparece na célula da reserva na Agenda.'),
    ('0.33.0-alfa', '22/10/2026', 'A coordenação sempre pode reservar.'),
    ('0.32.5-alfa', '22/10/2026', 'Mais espaço entre os dias na página Reservas.'),
    ('0.32.4-alfa', '22/10/2026', 'Links do card Hoje em rótulos arredondados.'),
    ('0.32.3-alfa', '22/10/2026', 'Card Hoje mais enxuto, uma linha por turno.'),
    ('0.32.2-alfa', '21/10/2026', 'A sua reserva aparece como "Você" na Agenda.'),
    ('0.32.1-alfa', '21/10/2026', 'As suas reservas em negrito na Agenda.'),
    ('0.32.0-alfa', '21/10/2026', 'Agenda clássica, igual à planilha antiga.'),
    ('0.31.8-alfa', '21/10/2026', 'Lista de ambientes ao lado da data na Agenda.'),
    ('0.31.7-alfa', '21/10/2026', 'Alterações de reservas numa aba de Configurações.'),
    ('0.31.6-alfa', '21/10/2026', 'Botão "Ver agenda" no card Hoje.'),
    ('0.31.5-alfa', '21/10/2026', 'Aba Backup e administração nas Configurações.'),
    ('0.31.4-alfa', '21/10/2026', 'Dias sem aula numa aba de Configurações.'),
    ('0.31.3-alfa', '21/10/2026', 'Backup e administração saíram do menu e foram para Configurações.'),
    ('0.31.2-alfa', '21/10/2026', 'Troca de senha numa janela, em Meu perfil.'),
    ('0.31.1-alfa', '21/10/2026', '"Avise-me se liberar" no rodapé de cada ambiente do card Hoje.'),
    ('0.31.0-alfa', '21/10/2026', 'Lista de reservas separada por dia.'),
    ('0.30.0-alfa', '21/10/2026', 'Animações curtas e discretas.'),
    ('0.29.1-alfa', '21/10/2026', 'Excluir virou um ícone de lixeira nos cards.'),
    ('0.29.0-alfa', '21/10/2026', 'Editar a reserva numa janela, sem sair da página.'),
    ('0.28.0-alfa', '21/10/2026', 'Cards de próximas reservas com visual novo.'),
    ('0.27.4-alfa', '21/10/2026', 'Correção no card Hoje ao trocar o ambiente.'),
    ('0.27.3-alfa', '21/10/2026', 'Dados de exemplo como numa escola de verdade.'),
    ('0.27.2-alfa', '21/10/2026', 'Dados de exemplo com a ocupação escolhida.'),
    ('0.27.1-alfa', '21/10/2026', 'Mais professores e reservas nos dados de exemplo.'),
    ('0.27.0-alfa', '21/10/2026', '"Ver como": o administrador vê o sistema como outra pessoa.'),
    ('0.26.2-alfa', '21/10/2026', '"Em andamento" embaixo de "Livre", em letra pequena.'),
    ('0.26.1-alfa', '21/10/2026', 'Aula já começada continua aceitando reserva, quando configurado.'),
    ('0.26.0-alfa', '21/10/2026', 'Bloquear um ambiente só (por exemplo, em manutenção).'),
    ('0.25.4-alfa', '21/10/2026', 'Botão "Ver a agenda completa" no card Hoje.'),
    ('0.25.3-alfa', '21/10/2026', 'Data dos cards só com dia e mês.'),
    ('0.25.2-alfa', '21/10/2026', 'Horário junto da data no topo dos cards.'),
    ('0.25.1-alfa', '21/10/2026', 'Nome do turno centralizado no card Hoje.'),
    ('0.25.0-alfa', '21/10/2026', 'Card "Hoje" com os horários do dia em Reservas.'),
    ('0.24.3-alfa', '21/10/2026', 'No Calendário, o quadro do dia inteiro abre a nova reserva.'),
    ('0.24.2-alfa', '21/10/2026', 'Botão "+" redondo no Calendário.'),
    ('0.24.1-alfa', '21/10/2026', 'Reservar pelo Calendário.'),
    ('0.24.0-alfa', '21/10/2026', 'O turno da noite liga e desliga nas Configurações.'),
    ('0.23.4-alfa', '21/10/2026', 'Logo branco no tema escuro.'),
    ('0.23.3-alfa', '21/10/2026', 'Ícones novos para o tema claro e escuro.'),
    ('0.23.2-alfa', '21/10/2026', 'Nome e sobrenome separados no cadastro.'),
    ('0.23.1-alfa', '21/10/2026', 'Botão "Ver horários" na tela de entrada.'),
    ('0.23.0-alfa', '21/10/2026', 'Horários dos ambientes sem precisar entrar no sistema.'),
    ('0.22.1-alfa', '20/10/2026', 'Excluir volta a pedir confirmação.'),
    ('0.22.0-alfa', '20/10/2026', 'Tela Configurações e histórico de alterações de cada reserva.'),
    ('0.21.0-alfa', '20/10/2026', 'As páginas passam a se chamar Reservas e Agenda; "Desfazer" ao excluir.'),
    ('0.20.0-alfa', '20/10/2026', 'Dias sem aula e ano letivo nas turmas.'),
    ('0.19.2-alfa', '20/10/2026', 'Permissões em português.'),
    ('0.19.1-alfa', '20/10/2026', 'O professor altera a própria reserva clicando nela.'),
    ('0.19.0-alfa', '20/10/2026', 'Lista oficial de turmas da escola.'),
    ('0.18.1-alfa', '20/10/2026', 'Domingo fechado.'),
    ('0.17.0-alfa', '20/10/2026', 'Clicar em "Livre" abre a reserva ali mesmo.'),
    ('0.16.0-alfa', '20/10/2026', 'Horário de hoje que já terminou não pode ser reservado.'),
    ('0.15.1-alfa', '20/10/2026', 'A nova reserva já vem com o Laboratório de Informática.'),
    ('0.15.0-alfa', '20/10/2026', 'O administrador reserva em nome de um professor.'),
    ('0.14.0-alfa', '20/10/2026', 'Tela Turmas e segmentos.'),
    ('0.13.0-alfa', '20/10/2026', 'Turmas e segmentos cadastrados no sistema.'),
    ('0.12.6-alfa', '20/10/2026', 'Lista de horários com visual novo.'),
    ('0.12.4-alfa', '20/10/2026', 'Linha mais suave entre os turnos.'),
    ('0.12.3-alfa', '20/10/2026', 'Linha fina separando os turnos na lista de horários.'),
    ('0.12.2-alfa', '20/10/2026', 'Lista de horários simples, sem títulos de turno.'),
    ('0.12.1-alfa', '20/10/2026', 'Turno ao lado do horário escolhido.'),
    ('0.12.0-alfa', '20/10/2026', 'Nova reserva sem o campo Turno.'),
    ('0.11.0-alfa', '20/10/2026', 'Tela Usuários e grupos.'),
    ('0.10.0-alfa', '20/10/2026', 'Melhorias para quem mantém o sistema.'),
    ('0.9.1-alfa', '19/10/2026', 'Preparação para publicar na internet.'),
    ('0.9.0-alfa', '19/10/2026', 'Preparação para publicar na internet.'),
    ('0.8.0-alfa', '19/10/2026', 'Código enviado por e-mail para entrar.'),
    ('0.7.0-alfa', '19/10/2026', 'Entrada pelo e-mail, sem nome de usuário.'),
    ('0.6.0-alfa', '19/10/2026', 'Menu com o nome e o papel da pessoa.'),
    ('0.5.0-alfa', '19/10/2026', 'Reservar vários horários de uma vez.'),
    ('0.4.0-alfa', '19/10/2026', 'O professor vê só as próprias reservas.'),
    ('0.3.0-alfa', '19/10/2026', 'Seletor "Meus | Todos".'),
    ('0.2.0-alfa', '19/10/2026', 'O administrador altera uma reserva clicando na grade.'),
    ('0.1.1-alfa', '19/10/2026', 'Botão "Ver todos".'),
    ('0.1.0-alfa', '19/10/2026', 'Dados de exemplo.'),
    ('0.0.3-alfa', '19/10/2026', 'Correções no formulário de reserva.'),
    ('0.0.2-alfa', '19/10/2026', 'Sistema refeito: ambientes e horários cadastrados e a grade do dia.'),
    ('0.0.1-alfa', '19/10/2026', 'Primeira versão.'),
]
