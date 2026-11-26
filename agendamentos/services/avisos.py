"""Avisos por e-mail ao dono de uma reserva criada, alterada ou excluída por outra pessoa"""

from collections import defaultdict
from datetime import timedelta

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
    lista = '\n'.join(f'- {a.horario} — {a.ambiente.nome} ({a.turma}, {a.aula})'
                      + (f'\n  Observação: {a.observacao}' if a.observacao else '') for a in agendamentos)
    endereco = link(reverse('home'))
    return enviar_agora(
        f'Lembrete: suas reservas de {dia:%d/%m}',
        f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
        f'Suas reservas para {dia:%d/%m/%Y}:\n\n{lista}\n\n{CONVITE}'
        + (f'\nPara alterar ou cancelar: {endereco}\n' if endereco else ''),
        [dono.email], [anexo(agendamentos, f'reservas-{dia:%Y-%m-%d}.ics')],
    )


def avisar_resumo_semanal(dono, agendamentos, segunda):
    """Domingo: as reservas da semana (segunda a sábado), com o convite. Envia na hora (tarefa diária)."""
    from ..models import PerfilUsuario
    if not dono.email or not dono.is_active or not agendamentos:
        return False
    if PerfilUsuario.objects.filter(usuario=dono, receber_lembrete=False).exists():
        return False  # desligou o lembrete em Meu perfil
    nomes = ('Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo')
    linhas, dia_atual = [], None
    for a in agendamentos:
        if a.data != dia_atual:
            dia_atual = a.data
            linhas.append(f'\n{nomes[a.data.weekday()]}, {a.data:%d/%m}')
        linhas.append(f'- {a.horario} — {a.ambiente.nome} ({a.turma}, {a.aula})')
    sabado = segunda + timedelta(days=5)
    endereco = link(reverse('home'))
    total = len(agendamentos)
    return enviar_agora(
        f'Sua semana: {total} reserva{"s" if total > 1 else ""} de {segunda:%d/%m} a {sabado:%d/%m}',
        f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
        f'Suas reservas desta semana ({segunda:%d/%m} a {sabado:%d/%m}):\n' + '\n'.join(linhas) + f'\n\n{CONVITE}'
        + (f'\nPara alterar ou cancelar: {endereco}\n' if endereco else ''),
        [dono.email], [anexo(agendamentos, f'semana-{segunda:%Y-%m-%d}.ics')],
    )


def avisar_liberacao(interessado, data, ambiente, horario):
    """"Avise-me se liberar": um horário do turno ficou livre"""
    endereco = link(f'{reverse("disponibilidade")}?data={data:%Y-%m-%d}&ambiente={ambiente.pk}')
    _enviar(
        interessado,
        f'Liberou um horário: {ambiente.nome}',
        f'Olá{", " + interessado.first_name if interessado.first_name else ""}!\n\n'
        f'Você pediu para ser avisado: ficou livre {data:%d/%m/%Y}, {horario} — {ambiente.nome}.\n\n'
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
        f'Guardamos um horário para você: {oferta.ambiente.nome}',
        f'Olá{", " + pessoa.first_name if pessoa.first_name else ""}!\n\n'
        f'Você estava na lista de espera e liberou {oferta.data:%d/%m/%Y}, {oferta.horario} — {oferta.ambiente.nome}.\n\n'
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
        f'em seu nome no Sistema de Agendamentos FESFX:\n\n{lista}\n\n'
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


def ambientes_livres(agendamentos):
    """Para cada reserva (data, horário): os outros ambientes ativos livres nesse momento.
    Devolve {(data, horario_id): [ambiente, ...]}. Poucas consultas, para qualquer número de reservas."""
    from ..dias import ambientes_bloqueados
    from ..models import Ambiente
    from ..ocupacao import guardados, ocupados
    if not agendamentos:
        return {}
    datas = sorted({a.data for a in agendamentos})
    ambientes = list(Ambiente.objects.filter(ativo=True).order_by('nome'))
    ids = [amb.pk for amb in ambientes]
    tomados = ocupados(datas, ids) | set(guardados(datas, ids))
    bloqueados = ambientes_bloqueados(datas[0], datas[-1])
    livres = {}
    for a in agendamentos:
        livres[(a.data, a.horario_id)] = [
            amb for amb in ambientes
            if amb.pk != a.ambiente_id and (a.data, amb.pk) not in bloqueados
            and (a.data, amb.pk, a.horario_id) not in tomados]
    return livres


def avisar_cancelamento_dia_sem_aula(agendamentos, motivo, sugerir_outros=False):
    """O dia (ou o ambiente) ficou sem aula: um e-mail por professor com as reservas canceladas.
    Sai mesmo para quem desligou os avisos no perfil, porque a reserva deixou de existir.
    sugerir_outros: só o ambiente fechou; cada reserva traz os outros ambientes livres no mesmo horário."""
    livres = ambientes_livres(agendamentos) if sugerir_outros else {}
    por_dono = defaultdict(list)
    for agendamento in agendamentos:
        if agendamento.usuario_id:
            linha = descrever(agendamento)
            if sugerir_outros:
                outros = livres.get((agendamento.data, agendamento.horario_id)) or []
                if outros:
                    linha += '\n  Livre no mesmo horário: ' + ', '.join(amb.nome for amb in outros[:4])
                    endereco = link(f'{reverse("disponibilidade")}?data={agendamento.data:%Y-%m-%d}')
                    if endereco:
                        linha += f'\n  Reservar: {endereco}'
                else:
                    linha += '\n  Nenhum outro ambiente livre nesse horário.'
            por_dono[agendamento.usuario].append(linha)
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
        f'{nome_exibicao(autor)} alterou uma reserva sua no Sistema de Agendamentos FESFX.\n\n'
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
            'Horário cancelado' if len(linhas) == 1 else f'{len(linhas)} horários cancelados',
            f'Olá{", " + dono.first_name if dono.first_name else ""}!\n\n'
            f'{nome_exibicao(autor)} cancelou {"este horário seu" if len(linhas) == 1 else "estes horários seus"} '
            f'no Sistema de Agendamentos FESFX:\n\n{lista}\n\n'
            'O horário ficou livre. Se precisar dele, faça uma nova reserva.\n',
        )
