"""Página "Novidades": o que mudou, em linguagem simples, para quem usa o sistema.

Diferente do CHANGELOG.md (técnico, para quem mantém o sistema). Cada novidade diz para quem vale:
'todos', 'coordenacao' (coordenação e administrador) ou 'administrador'. A mais nova vem primeiro;
ao publicar algo que os professores vão notar, acrescente um bloco no topo de NOVIDADES.
"""

NOVIDADES = [
    {
        'id': '2026-10-29',
        'titulo': 'Mais simples e mais claro',
        'data': '29/10/2026',
        'itens': [
            ('todos', 'Esta página: as novidades do sistema, explicadas sem termos técnicos. Um ponto no menu com o seu nome avisa quando há algo novo.'),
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
