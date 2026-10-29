"""Página "Novidades": o que mudou, em linguagem simples, para quem usa o sistema.

Diferente do CHANGELOG.md (técnico, para quem mantém o sistema). Cada novidade diz para quem vale:
'todos', 'coordenacao' (coordenação e administrador) ou 'administrador'. A mais nova vem primeiro;
ao publicar algo que os professores vão notar, acrescente um bloco no topo de NOVIDADES.
"""

NOVIDADES = [
    {
        'id': '2026-10-29b',
        'titulo': 'Novidades no rodapé',
        'data': '29/10/2026',
        'itens': [
            ('todos', 'O link para esta página fica no rodapé, junto com o número da versão. Um ponto vermelho avisa quando há algo novo.'),
            ('todos', 'No fim desta página, a lista de todas as versões do sistema, da primeira até hoje.'),
            ('todos', 'O sistema passa a se chamar Sistema de Agendamentos FESFX.'),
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
    ('2.53.0', '29/10/2026', 'Novidades e o histórico de versões no rodapé da página; o nome do sistema passa a ser FESFX.'),
    ('2.52.0', '29/10/2026', 'Página Novidades; cada ambiente volta a ter uma reserva por horário (saíram os equipamentos com unidades).'),
    ('2.51.0', '28/10/2026', 'Segmento por extenso nos relatórios, no PDF e na planilha.'),
    ('2.50.1', '28/10/2026', 'Nome do ambiente nas mensagens sem "no/do" errado.'),
    ('2.50.0', '28/10/2026', 'Saiu a troca de horário entre professores.'),
    ('2.49.0', '28/10/2026', 'Dá para reservar durante a aula até faltarem 15 minutos; "Excluir" na janela de editar.'),
    ('2.48.2', '28/10/2026', 'O sininho e o título da aba mostram o mesmo número.'),
    ('2.48.1', '28/10/2026', 'Botão Imprimir da Agenda com o visual certo.'),
    ('2.48.0', '27/10/2026', 'Horários em botões na nova reserva, legenda e linha do "agora" na Agenda, e várias melhorias de uso.'),
    ('2.47.1', '27/10/2026', 'Busca e filtros mostram os resultados sem recarregar a página.'),
    ('2.47.0', '27/10/2026', 'No celular: barra embaixo da tela e deslizar o dedo para trocar o dia.'),
    ('2.46.1', '27/10/2026', 'Revisão da interface em todas as telas.'),
    ('2.46.0', '27/10/2026', 'Alto contraste e letra maior.'),
    ('2.45.3', '27/10/2026', 'Abas de Configurações em uma linha só.'),
    ('2.45.2', '27/10/2026', 'Transição suave entre as páginas.'),
    ('2.45.1', '27/10/2026', 'Mensagens do rodapé com visual novo.'),
    ('2.45.0', '27/10/2026', 'A página não volta mais para o topo depois de uma ação.'),
    ('2.44.0', '27/10/2026', 'Professor ligado às suas turmas: na reserva, ele vê só as turmas dele.'),
    ('2.43.0', '27/10/2026', 'Professor ligado a segmentos.'),
    ('2.42.0', '27/10/2026', 'Cadastro dos professores a partir de uma lista.'),
    ('2.41.0', '27/10/2026', 'Troca de horário entre professores (retirada na 2.50.0).'),
    ('2.40.0', '27/10/2026', 'Prazo da lista de espera e confirmação de uso nas Configurações.'),
    ('2.39.1', '27/10/2026', 'A confirmação de uso virou um card por cima da página.'),
    ('2.39.0', '27/10/2026', 'Confirmação de uso obrigatória ao entrar.'),
    ('2.38.0', '23/10/2026', 'Botões "Usei" e "Não usei" depois da aula.'),
    ('2.37.0', '22/10/2026', 'Saudação na tela inicial ("Olá, Ana! Bom dia.").'),
    ('2.36.1', '22/10/2026', 'Botões de Reservas sempre na mesma linha, também no celular.'),
    ('2.36.0', '22/10/2026', 'Tabelas viram cartões no celular.'),
    ('2.35.2', '22/10/2026', 'Barra de reservas marcadas sem quebrar de linha.'),
    ('2.35.1', '22/10/2026', 'Botão Voltar no Modo TV.'),
    ('2.35.0', '22/10/2026', 'Número de cada reserva (#245).'),
    ('2.34.0', '22/10/2026', 'Filtros no Histórico.'),
    ('2.33.2', '22/10/2026', '"Em andamento" de volta embaixo de "Livre" na Agenda.'),
    ('2.33.1', '22/10/2026', 'A aula aparece na célula da reserva na Agenda.'),
    ('2.33.0', '22/10/2026', 'A coordenação sempre pode reservar.'),
    ('2.32.5', '22/10/2026', 'Mais espaço entre os dias na página Reservas.'),
    ('2.32.4', '22/10/2026', 'Links do card Hoje em rótulos arredondados.'),
    ('2.32.3', '22/10/2026', 'Card Hoje mais enxuto, uma linha por turno.'),
    ('2.32.2', '21/10/2026', 'A sua reserva aparece como "Você" na Agenda.'),
    ('2.32.1', '21/10/2026', 'As suas reservas em negrito na Agenda.'),
    ('2.32.0', '21/10/2026', 'Agenda clássica, igual à planilha antiga.'),
    ('2.31.8', '21/10/2026', 'Lista de ambientes ao lado da data na Agenda.'),
    ('2.31.7', '21/10/2026', 'Alterações de reservas numa aba de Configurações.'),
    ('2.31.6', '21/10/2026', 'Botão "Ver agenda" no card Hoje.'),
    ('2.31.5', '21/10/2026', 'Aba Backup e administração nas Configurações.'),
    ('2.31.4', '21/10/2026', 'Dias sem aula numa aba de Configurações.'),
    ('2.31.3', '21/10/2026', 'Backup e administração saíram do menu e foram para Configurações.'),
    ('2.31.2', '21/10/2026', 'Troca de senha numa janela, em Meu perfil.'),
    ('2.31.1', '21/10/2026', '"Avise-me se liberar" no rodapé de cada ambiente do card Hoje.'),
    ('2.31.0', '21/10/2026', 'Lista de reservas separada por dia.'),
    ('2.30.0', '21/10/2026', 'Animações curtas e discretas.'),
    ('2.29.1', '21/10/2026', 'Excluir virou um ícone de lixeira nos cards.'),
    ('2.29.0', '21/10/2026', 'Editar a reserva numa janela, sem sair da página.'),
    ('2.28.0', '21/10/2026', 'Cards de próximas reservas com visual novo.'),
    ('2.27.4', '21/10/2026', 'Correção no card Hoje ao trocar o ambiente.'),
    ('2.27.3', '21/10/2026', 'Dados de exemplo como numa escola de verdade.'),
    ('2.27.2', '21/10/2026', 'Dados de exemplo com a ocupação escolhida.'),
    ('2.27.1', '21/10/2026', 'Mais professores e reservas nos dados de exemplo.'),
    ('2.27.0', '21/10/2026', '"Ver como": o administrador vê o sistema como outra pessoa.'),
    ('2.26.2', '21/10/2026', '"Em andamento" embaixo de "Livre", em letra pequena.'),
    ('2.26.1', '21/10/2026', 'Aula já começada continua aceitando reserva, quando configurado.'),
    ('2.26.0', '21/10/2026', 'Bloquear um ambiente só (por exemplo, em manutenção).'),
    ('2.25.4', '21/10/2026', 'Botão "Ver a agenda completa" no card Hoje.'),
    ('2.25.3', '21/10/2026', 'Data dos cards só com dia e mês.'),
    ('2.25.2', '21/10/2026', 'Horário junto da data no topo dos cards.'),
    ('2.25.1', '21/10/2026', 'Nome do turno centralizado no card Hoje.'),
    ('2.25.0', '21/10/2026', 'Card "Hoje" com os horários do dia em Reservas.'),
    ('2.24.3', '21/10/2026', 'No Calendário, o quadro do dia inteiro abre a nova reserva.'),
    ('2.24.2', '21/10/2026', 'Botão "+" redondo no Calendário.'),
    ('2.24.1', '21/10/2026', 'Reservar pelo Calendário.'),
    ('2.24.0', '21/10/2026', 'O turno da noite liga e desliga nas Configurações.'),
    ('2.23.4', '21/10/2026', 'Logo branco no tema escuro.'),
    ('2.23.3', '21/10/2026', 'Ícones novos para o tema claro e escuro.'),
    ('2.23.2', '21/10/2026', 'Nome e sobrenome separados no cadastro.'),
    ('2.23.1', '21/10/2026', 'Botão "Ver horários" na tela de entrada.'),
    ('2.23.0', '21/10/2026', 'Horários dos ambientes sem precisar entrar no sistema.'),
    ('2.22.1', '20/10/2026', 'Excluir volta a pedir confirmação.'),
    ('2.22.0', '20/10/2026', 'Tela Configurações e histórico de alterações de cada reserva.'),
    ('2.21.0', '20/10/2026', 'As páginas passam a se chamar Reservas e Agenda; "Desfazer" ao excluir.'),
    ('2.20.0', '20/10/2026', 'Dias sem aula e ano letivo nas turmas.'),
    ('2.19.2', '20/10/2026', 'Permissões em português.'),
    ('2.19.1', '20/10/2026', 'O professor altera a própria reserva clicando nela.'),
    ('2.19.0', '20/10/2026', 'Lista oficial de turmas da escola.'),
    ('2.18.1', '20/10/2026', 'Domingo fechado.'),
    ('2.17.0', '20/10/2026', 'Clicar em "Livre" abre a reserva ali mesmo.'),
    ('2.16.0', '20/10/2026', 'Horário de hoje que já terminou não pode ser reservado.'),
    ('2.15.1', '20/10/2026', 'A nova reserva já vem com o Laboratório de Informática.'),
    ('2.15.0', '20/10/2026', 'O administrador reserva em nome de um professor.'),
    ('2.14.0', '20/10/2026', 'Tela Turmas e segmentos.'),
    ('2.13.0', '20/10/2026', 'Turmas e segmentos cadastrados no sistema.'),
    ('2.12.6', '20/10/2026', 'Lista de horários com visual novo.'),
    ('2.12.4', '20/10/2026', 'Linha mais suave entre os turnos.'),
    ('2.12.3', '20/10/2026', 'Linha fina separando os turnos na lista de horários.'),
    ('2.12.2', '20/10/2026', 'Lista de horários simples, sem títulos de turno.'),
    ('2.12.1', '20/10/2026', 'Turno ao lado do horário escolhido.'),
    ('2.12.0', '20/10/2026', 'Nova reserva sem o campo Turno.'),
    ('2.11.0', '20/10/2026', 'Tela Usuários e grupos.'),
    ('2.10.0', '20/10/2026', 'Melhorias para quem mantém o sistema.'),
    ('2.9.1', '19/10/2026', 'Preparação para publicar na internet.'),
    ('2.9.0', '19/10/2026', 'Preparação para publicar na internet.'),
    ('2.8.0', '19/10/2026', 'Código enviado por e-mail para entrar.'),
    ('2.7.0', '19/10/2026', 'Entrada pelo e-mail, sem nome de usuário.'),
    ('2.6.0', '19/10/2026', 'Menu com o nome e o papel da pessoa.'),
    ('2.5.0', '19/10/2026', 'Reservar vários horários de uma vez.'),
    ('2.4.0', '19/10/2026', 'O professor vê só as próprias reservas.'),
    ('2.3.0', '19/10/2026', 'Seletor "Meus | Todos".'),
    ('2.2.0', '19/10/2026', 'O administrador altera uma reserva clicando na grade.'),
    ('2.1.1', '19/10/2026', 'Botão "Ver todos".'),
    ('2.1.0', '19/10/2026', 'Dados de exemplo.'),
    ('2.0.1', '19/10/2026', 'Correções no formulário de reserva.'),
    ('2.0.0', '19/10/2026', 'Sistema refeito: ambientes e horários cadastrados e a grade do dia.'),
    ('1.0.0', '19/10/2026', 'Primeira versão.'),
]
