"""Avisos por e-mail ao dono de uma reserva criada, alterada ou excluída por outra pessoa"""

from collections import defaultdict

from django.conf import settings
from django.urls import reverse

from ..usuarios import nome_exibicao
from .convite import anexo
from .envio import enviar_agora, enviar_depois


def descrever(agendamento):
    return (f'{agendamento.data:%d/%m/%Y}, {agendamento.horario} — {agendamento.ambiente.nome} '
            f'({agendamento.turma}, {agendamento.aula})')


def quer_avisos(usuario):
    """A pessoa quer e-mail quando outra pessoa mexe nas reservas dela? (Meu perfil; sem perfil, sim)"""
    from ..models import PerfilUsuario
    preferencia = PerfilUsuario.objects.filter(usuario=usuario).values_list('receber_avisos', flat=True).first()
    return preferencia is not False


def _enviar(destinatario, assunto, corpo, anexos=None, sempre=False):
    """sempre=True: sai mesmo para quem desligou os avisos (pedido pela própria pessoa ou reserva cancelada)"""
    if not destinatario.email or not destinatario.is_active:
        return
    if not sempre and not quer_avisos(destinatario):
        return
    enviar_depois(assunto, corpo, [destinatario.email], anexos)


def link(caminho):
    """Endereço completo para o e-mail (SITE_URL no .env), ou vazio se não estiver configurado"""
    return f'{settings.SITE_URL}{caminho}' if settings.SITE_URL else ''


CONVITE = 'O arquivo anexo (.ics) adiciona ao seu calendário (Google Agenda, Outlook ou celular).\n'


def avisar_lembrete(dono, agendamentos):
    """Véspera: as reservas do próximo dia de aula, com o convite. Envia na hora (roda na tarefa diária)."""
    if not dono.email or not dono.is_active or not agendamentos:
        return False
    from ..models import PerfilUsuario
    if PerfilUsuario.objects.filter(usuario=dono, receber_lembrete=False).exists():
        return False  # desligou o lembrete em Meu perfil
    dia = agendamentos[0].data
    lista = '\n'.join(f'- {a.horario} — {a.ambiente.nome} ({a.turma}, {a.aula})' for a in agendamentos)
    endereco = link(reverse('home'))
    return enviar_agora(
        f'Lembrete: suas reservas de {dia:%d/%m}',
        f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
        f'Suas reservas para {dia:%d/%m/%Y}:\n\n{lista}\n\n{CONVITE}'
        + (f'\nPara alterar ou cancelar: {endereco}\n' if endereco else ''),
        [dono.email], [anexo(agendamentos, f'reservas-{dia:%Y-%m-%d}.ics')],
    )


def avisar_liberacao(interessado, data, ambiente, horario):
    """"Avise-me se liberar": um horário do turno ficou livre"""
    endereco = link(f'{reverse("disponibilidade")}?data={data:%Y-%m-%d}&ambiente={ambiente.pk}')
    _enviar(
        interessado,
        f'Liberou um horário no {ambiente.nome}',
        f'Olá{", " + interessado.first_name if interessado.first_name else ""}!\n\n'
        f'Você pediu para ser avisado: ficou livre {data:%d/%m/%Y}, {horario} no {ambiente.nome}.\n\n'
        'Quem reservar primeiro fica com o horário.'
        + (f' Reserve aqui: {endereco}\n' if endereco else ' Entre no sistema para reservar.\n'),
        sempre=True,  # foi a própria pessoa que pediu o aviso
    )


def avisar_oferta(oferta):
    """Lista de espera: o horário ficou guardado para a pessoa por um tempo"""
    from django.utils import timezone
    pessoa = oferta.usuario
    ate = timezone.localtime(oferta.expira_em)
    endereco = link(reverse('home'))
    _enviar(
        pessoa,
        f'Guardamos um horário para você no {oferta.ambiente.nome}',
        f'Olá{", " + pessoa.first_name if pessoa.first_name else ""}!\n\n'
        f'Você estava na lista de espera e liberou {oferta.data:%d/%m/%Y}, {oferta.horario} no {oferta.ambiente.nome}.\n\n'
        f'O horário fica guardado para você até as {ate:%H:%M}. Na página Reservas aparecem os botões '
        '"Reservar" e "Não preciso"; se não responder até lá, ele passa para o próximo da fila.\n'
        + (f'\nEntre aqui: {endereco}\n' if endereco else ''),
        sempre=True,  # foi a própria pessoa que pediu o aviso
    )


def avisar_serie(dono, agendamentos):
    """Resumo para quem criou várias reservas de uma vez"""
    if len(agendamentos) < 2:
        return
    linhas = '\n'.join(f'- {a.data:%d/%m/%Y}, {a.horario}' for a in agendamentos)
    _enviar(dono, 'Agendamentos criados',
            f'{len(agendamentos)} agendamentos foram criados para você em {agendamentos[0].ambiente}:\n\n{linhas}\n\n{CONVITE}',
            [anexo(agendamentos, 'reservas.ics')])


def avisar_criacao(dono, agendamentos, autor):
    """O administrador reservou em nome de outra pessoa"""
    if not agendamentos or dono.pk == autor.pk:
        return
    lista = '\n'.join(f'- {descrever(a)}' for a in agendamentos)
    _enviar(
        dono,
        'Reserva feita para você' if len(agendamentos) == 1 else f'{len(agendamentos)} reservas feitas para você',
        f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
        f'{nome_exibicao(autor)} fez {"esta reserva" if len(agendamentos) == 1 else "estas reservas"} '
        f'em seu nome no Sistema de Agendamentos CSFX:\n\n{lista}\n\n'
        'Ela aparece em Minhas reservas, e você pode editar ou excluir como qualquer reserva sua.\n\n' + CONVITE,
        [anexo(agendamentos)],
    )


def avisar_transferencia(antigo, agendamento, autor):
    """O administrador passou a reserva para outro professor: avisa quem era o dono"""
    if antigo is None or antigo.pk == autor.pk:
        return
    _enviar(
        antigo,
        'Sua reserva passou para outro professor',
        f'Olá{", " + antigo.first_name if antigo.first_name else ""}!\n\n'
        f'{nome_exibicao(autor)} passou esta reserva para {agendamento.professor}:\n\n'
        f'- {descrever(agendamento)}\n\n'
        'Ela não aparece mais nas suas reservas. Se tiver dúvidas, fale com a coordenação.\n',
    )


def avisar_transferencia_lote(antigo, agendamentos, novo, autor):
    """Várias reservas de uma pessoa passaram para outro professor de uma vez: um e-mail só"""
    if antigo.pk == autor.pk:
        return
    lista = '\n'.join(f'- {descrever(a)}' for a in agendamentos)
    _enviar(
        antigo,
        'Suas reservas passaram para outro professor' if len(agendamentos) > 1 else 'Sua reserva passou para outro professor',
        f'Olá{", " + antigo.first_name if antigo.first_name else ""}!\n\n'
        f'{nome_exibicao(autor)} passou {"estas reservas" if len(agendamentos) > 1 else "esta reserva"} '
        f'para {nome_exibicao(novo)}:\n\n{lista}\n\n'
        'Elas não aparecem mais nas suas reservas. Se tiver dúvidas, fale com a coordenação.\n',
    )


def avisar_cancelamento_dia_sem_aula(agendamentos, motivo):
    """O dia (ou o ambiente) ficou sem aula: um e-mail por professor com as reservas canceladas.
    Sai mesmo para quem desligou os avisos no perfil, porque a reserva deixou de existir."""
    por_dono = defaultdict(list)
    for agendamento in agendamentos:
        if agendamento.usuario_id:
            por_dono[agendamento.usuario].append(descrever(agendamento))
    for dono, linhas in por_dono.items():
        lista = '\n'.join(f'- {linha}' for linha in linhas)
        _enviar(
            dono,
            'Reserva cancelada: dia sem aula' if len(linhas) == 1 else f'{len(linhas)} reservas canceladas: dia sem aula',
            f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
            f'{"Esta reserva foi cancelada" if len(linhas) == 1 else "Estas reservas foram canceladas"} '
            f'porque o dia ficou sem aula ({motivo}):\n\n{lista}\n\n'
            'Se precisar, faça uma nova reserva em outra data.\n',
            sempre=True,
        )


def avisar_restauracao(agendamentos, autor):
    """Quem excluiu a reserva de outra pessoa clicou em "Desfazer": avisa o dono que ela voltou"""
    por_dono = defaultdict(list)
    for agendamento in agendamentos:
        if agendamento.usuario_id and agendamento.usuario_id != autor.pk:
            por_dono[agendamento.usuario].append(descrever(agendamento))
    for dono, linhas in por_dono.items():
        lista = '\n'.join(f'- {linha}' for linha in linhas)
        _enviar(
            dono,
            'Reserva restaurada',
            f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
            f'{nome_exibicao(autor)} desfez a exclusão e a reserva voltou para as suas reservas:\n\n{lista}\n',
        )


def avisar_alteracao(dono, antes, depois, autor):
    """antes: texto da reserva antes da edição; depois: a reserva já salva"""
    if dono is None or dono.pk == autor.pk:
        return
    _enviar(
        dono,
        'Sua reserva foi alterada',
        f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
        f'{nome_exibicao(autor)} alterou uma reserva sua no Sistema de Agendamentos CSFX.\n\n'
        f'Antes:  {antes}\nAgora:  {descrever(depois)}\n\n'
        'Se tiver dúvidas, fale com quem fez a alteração ou com a coordenação.\n',
    )


def avisar_exclusao(agendamentos, autor):
    """Uma mensagem por dono, listando as reservas dele que foram excluídas por outra pessoa"""
    por_dono = defaultdict(list)
    for agendamento in agendamentos:
        if agendamento.usuario_id and agendamento.usuario_id != autor.pk:
            por_dono[agendamento.usuario].append(descrever(agendamento))
    for dono, linhas in por_dono.items():
        lista = '\n'.join(f'- {linha}' for linha in linhas)
        _enviar(
            dono,
            'Reserva excluída' if len(linhas) == 1 else f'{len(linhas)} reservas excluídas',
            f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
            f'{nome_exibicao(autor)} excluiu {"esta reserva sua" if len(linhas) == 1 else "estas reservas suas"} '
            f'no Sistema de Agendamentos CSFX:\n\n{lista}\n\n'
            'O horário ficou livre. Se precisar dele, faça uma nova reserva.\n',
        )


def _lugar(agendamento):
    return f'{agendamento.data:%d/%m/%Y}, {agendamento.horario} ({agendamento.ambiente.nome})'


def avisar_pedido_troca(pedido):
    """Troca de horário: o outro professor propôs trocar uma reserva dele pela sua"""
    dono = pedido.destinatario
    recado = f'\nRecado: "{pedido.recado}"\n' if pedido.recado else ''
    endereco = link(reverse('home'))
    _enviar(
        dono,
        f'{nome_exibicao(pedido.solicitante)} quer trocar de horário com você',
        f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
        f'{nome_exibicao(pedido.solicitante)} propôs uma troca de horário:\n\n'
        f'- Você fica com: {_lugar(pedido.oferecida)}\n'
        f'- {nome_exibicao(pedido.solicitante)} fica com a sua: {_lugar(pedido.pedida)} '
        f'({pedido.pedida.turma}, {pedido.pedida.aula})\n'
        f'{recado}\nCada reserva continua com a turma e a aula dela; só trocam o dia, o horário e o ambiente.\n'
        'Na página Reservas aparecem os botões "Aceitar" e "Recusar".\n'
        + (f'\nEntre aqui: {endereco}\n' if endereco else ''),
        sempre=True,  # pede uma resposta da pessoa
    )


def avisar_resposta_troca(pedido, aceito):
    """Quem propôs a troca fica sabendo da resposta"""
    pessoa = pedido.solicitante
    ola = f'Olá{", " + pessoa.first_name if pessoa.first_name else ""}!\n\n'
    if aceito:
        a = pedido.oferecida
        corpo = (f'{ola}A troca de horário foi aceita. A sua reserva ({a.turma}, {a.aula}) agora é em '
                 f'{_lugar(a)}.\n\n' + CONVITE)
        _enviar(pessoa, 'Troca de horário aceita', corpo, [anexo([a])], sempre=True)
    else:
        corpo = (f'{ola}O pedido de troca pelo horário {_lugar(pedido.pedida)} foi recusado. '
                 f'A sua reserva continua em {_lugar(pedido.oferecida)}.\n')
        _enviar(pessoa, 'Troca de horário recusada', corpo, sempre=True)
