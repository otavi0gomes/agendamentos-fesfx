"""Prazos dos chamados (SLA) contados só no horário escolar (ver docs/REGRAS.md, "Prazos dos chamados").

O horário escolar de um dia são os turnos: de cada turno, do primeiro ao último horário de aula ativo
(o intervalo entre as aulas conta). Dias fechados (dia da semana sem aula ou Dias sem aula da escola
toda) não têm horário escolar. Tudo em data e hora local, com fuso.
"""

from datetime import datetime, timedelta

from django.utils import timezone

# Até onde procurar o próximo horário escolar (férias longas cabem)
DIAS_A_PROCURAR = 120
# Chamado urgente aberto a menos disso do fim do turno: o prazo de resolver vai para o fim do turno seguinte
MINUTOS_MINIMOS_NO_TURNO = 30


class Calendario:
    """Os turnos de cada dia, com as consultas ao banco feitas uma vez só"""

    def __init__(self, a_partir_de):
        from ..config import horarios_em_uso
        from ..dias import dias_sem_aula
        turnos = {}
        for turno, inicio, fim in horarios_em_uso().values_list('turno', 'inicio', 'fim'):
            ini, fi = turnos.get(turno, (inicio, fim))
            turnos[turno] = (min(ini, inicio), max(fi, fim))
        self.turnos = sorted(turnos.values())
        dia = timezone.localtime(a_partir_de).date() - timedelta(days=DIAS_A_PROCURAR)
        self.fechados = dias_sem_aula(dia, dia + timedelta(days=3 * DIAS_A_PROCURAR))
        self.fuso = timezone.get_current_timezone()

    def aberto(self, dia):
        from ..dias import esta_fechado
        return not esta_fechado(dia, self.fechados)

    def periodos_do_dia(self, dia):
        if not self.turnos or not self.aberto(dia):
            return []
        return [(timezone.make_aware(datetime.combine(dia, ini), self.fuso),
                 timezone.make_aware(datetime.combine(dia, fim), self.fuso)) for ini, fim in self.turnos]

    def periodos_desde(self, momento):
        """Os turnos que ainda não terminaram em momento, em ordem"""
        dia = timezone.localtime(momento).date()
        for _ in range(DIAS_A_PROCURAR):
            for inicio, fim in self.periodos_do_dia(dia):
                if fim > momento:
                    yield inicio, fim
            dia += timedelta(days=1)


def somar_minutos(inicio, minutos, calendario=None):
    """O momento em que se completam esses minutos de horário escolar contados de inicio (ou None)"""
    calendario = calendario or Calendario(inicio)
    restante = timedelta(minutes=minutos)
    for comeco, fim in calendario.periodos_desde(inicio):
        comeco = max(comeco, inicio)
        if restante <= fim - comeco:
            return comeco + restante
        restante -= fim - comeco
    return None


def minutos_entre(inicio, fim, calendario=None):
    """Quantos minutos de horário escolar há entre os dois momentos"""
    if not inicio or not fim or fim <= inicio:
        return 0
    calendario = calendario or Calendario(inicio)
    total = timedelta()
    for comeco, termino in calendario.periodos_desde(inicio):
        if comeco >= fim:
            break
        total += min(termino, fim) - max(comeco, inicio)
    return int(total.total_seconds() // 60)


def fim_do_turno(momento, calendario=None):
    """O fim do turno em andamento (ou do próximo turno, fora do horário escolar)"""
    calendario = calendario or Calendario(momento)
    for _, fim in calendario.periodos_desde(momento):
        return fim
    return None


def fim_do_dia_de_aula(momento, dias, calendario=None):
    """O fim do último turno do n-ésimo dia de aula depois do dia de momento"""
    calendario = calendario or Calendario(momento)
    dia = timezone.localtime(momento).date()
    contados = 0
    for _ in range(DIAS_A_PROCURAR):
        dia += timedelta(days=1)
        periodos = calendario.periodos_do_dia(dia)
        if periodos:
            contados += 1
            if contados >= dias:
                return periodos[-1][1]
    return None


def prazo_resolver(inicio, urgente, calendario=None):
    from ..config import regras
    calendario = calendario or Calendario(inicio)
    if urgente:
        # Precisa sobrar pelo menos meia hora de aula no turno; senão, vale o fim do turno seguinte
        referencia = somar_minutos(inicio, MINUTOS_MINIMOS_NO_TURNO, calendario)
        return fim_do_turno(referencia, calendario) if referencia else None
    return fim_do_dia_de_aula(inicio, regras().chamado_resolver_dias, calendario)


def definir_prazos(chamado, agora=None):
    """Prazos de um chamado novo (chamado.save() chama isto)"""
    from ..config import regras
    agora = agora or timezone.now()
    calendario = Calendario(agora)
    config = regras()
    minutos = config.chamado_assumir_urgente if chamado.impede_aula else config.chamado_assumir_normal
    chamado.prazo_assumir = somar_minutos(agora, minutos, calendario)
    chamado.prazo_resolver = prazo_resolver(agora, chamado.impede_aula, calendario)


def descontar_pausa(chamado, agora=None):
    """Ao sair do "Aguardando": os prazos andam o tempo de aula que ficou parado"""
    agora = agora or timezone.now()
    if not chamado.pausado_em:
        return
    calendario = Calendario(chamado.pausado_em)
    parado = minutos_entre(chamado.pausado_em, agora, calendario)
    if parado and chamado.prazo_resolver:
        chamado.prazo_resolver = somar_minutos(chamado.prazo_resolver, parado, calendario)
    if parado and chamado.prazo_assumir and not chamado.assumido_em:
        chamado.prazo_assumir = somar_minutos(chamado.prazo_assumir, parado, calendario)
    chamado.pausado_em = None


def filtro_atrasados(agora=None):
    """Q dos chamados atrasados (em aberto, fora do Aguardando, com um prazo vencido)"""
    from django.db.models import Q

    from ..models import Chamado
    agora = agora or timezone.now()
    return (Q(situacao__in=(Chamado.ABERTO, Chamado.EM_ATENDIMENTO))
            & (Q(assumido_em__isnull=True, prazo_assumir__lt=agora) | Q(prazo_resolver__lt=agora)))


def ordenar_pelo_prazo(chamados):
    """Em aberto: o prazo que vence primeiro (assumir, enquanto ninguém assumiu; depois, resolver).
    Os que estão em "Aguardando" vão para o fim. O que impede a aula vem sempre antes (11/12/2026); depois, o prazo
    que vence primeiro (os atrasados, com o prazo já vencido, ficam no alto) e o mais antigo."""
    from django.db.models import Case, F, IntegerField, Value, When

    from ..models import Chamado
    return chamados.annotate(
        vencimento=Case(When(assumido_em__isnull=True, prazo_assumir__isnull=False, then=F('prazo_assumir')),
                        default=F('prazo_resolver')),
        pausado=Case(When(situacao=Chamado.AGUARDANDO, then=Value(1)), default=Value(0), output_field=IntegerField()),
    ).order_by('pausado', '-impede_aula', F('vencimento').asc(nulls_last=True), 'aberto_em')


# ----- Relatório (Relatórios → Chamados das salas) -----

def _porcentagem(parte, total):
    return round(100 * parte / total) if total else None


def _duracao(minutos):
    if minutos is None:
        return '—'
    minutos = round(minutos)
    if minutos < 60:
        return f'{minutos} min'
    horas, resto = divmod(minutos, 60)
    return f'{horas} h {resto:02d}' if resto else f'{horas} h'


def relatorio(inicio, fim, filtrar=None):
    """Os números dos chamados abertos entre as duas datas (inclusive); filtrar(queryset) restringe (sala, tipo...)"""
    from collections import Counter

    from ..models import Chamado, ordem_natural
    fuso = timezone.get_current_timezone()
    de = timezone.make_aware(datetime.combine(inicio, datetime.min.time()), fuso)
    ate = timezone.make_aware(datetime.combine(fim + timedelta(days=1), datetime.min.time()), fuso)
    consulta = Chamado.objects.filter(aberto_em__gte=de, aberto_em__lt=ate).select_related('sala__segmento', 'responsavel', 'turma')
    chamados = list(filtrar(consulta) if filtrar else consulta)
    calendario = Calendario(de)

    resolvidos = [c for c in chamados if c.situacao == Chamado.RESOLVIDO]
    assumidos = [c for c in chamados if c.assumido_em and c.prazo_assumir]
    resolvidos_com_prazo = [c for c in resolvidos if c.prazo_resolver and c.concluido_em]
    no_prazo_assumir = sum(1 for c in assumidos if c.assumido_em <= c.prazo_assumir)
    no_prazo_resolver = sum(1 for c in resolvidos_com_prazo if c.concluido_em <= c.prazo_resolver)
    tempos_assumir = [minutos_entre(c.aberto_em, c.assumido_em, calendario) for c in chamados if c.assumido_em]
    tempos_resolver = [minutos_entre(c.aberto_em, c.concluido_em, calendario) for c in resolvidos if c.concluido_em]

    def media(valores):
        return sum(valores) / len(valores) if valores else None

    def agrupar(chave):
        total, resolv, atras = Counter(), Counter(), Counter()
        for c in chamados:
            total[chave(c)] += 1
            if c.situacao == Chamado.RESOLVIDO:
                resolv[chave(c)] += 1
                if c.prazo_resolver and c.concluido_em and c.concluido_em > c.prazo_resolver:
                    atras[chave(c)] += 1
        return [{'nome': nome, 'total': n, 'resolvidos': resolv[nome], 'fora_do_prazo': atras[nome]}
                for nome, n in sorted(total.items(), key=lambda item: (-item[1], ordem_natural(item[0])))]

    return {
        'inicio': inicio, 'fim': fim,
        'total': len(chamados),
        'resolvidos': len(resolvidos),
        'fechados': sum(1 for c in chamados if c.situacao == Chamado.FECHADO),
        'em_aberto': sum(1 for c in chamados if c.em_aberto),
        'assumidos_no_prazo': no_prazo_assumir, 'assumidos_com_prazo': len(assumidos),
        'pct_assumir': _porcentagem(no_prazo_assumir, len(assumidos)),
        'resolvidos_no_prazo': no_prazo_resolver, 'resolvidos_com_prazo': len(resolvidos_com_prazo),
        'pct_resolver': _porcentagem(no_prazo_resolver, len(resolvidos_com_prazo)),
        'media_assumir': _duracao(media(tempos_assumir)),
        'media_resolver': _duracao(media(tempos_resolver)),
        'por_sala': agrupar(lambda c: c.sala.nome_com_segmento),
        'por_tipo': agrupar(lambda c: c.get_tipo_display()),
        # Como a aba TOTAIS da planilha antiga: tipo de incidente por segmento e por atendente
        'incidente_por_segmento': _cruzar(chamados, lambda c: c.sala.segmento.nome if c.sala.segmento else 'Sem segmento'),
        'incidente_por_atendente': _cruzar(chamados, lambda c: _nome_atendente(c.responsavel), so_com_responsavel=True),
        'chamados': chamados,
    }


def _nome_atendente(usuario):
    from ..usuarios import nome_exibicao
    return nome_exibicao(usuario) if usuario else ''


def _cruzar(chamados, chave, so_com_responsavel=False):
    """Tabela linha x tipo de incidente: {'colunas': [...], 'linhas': [{'nome', 'valores', 'total'}], 'totais': [...]}.
    A última coluna é "Sem classificar" (chamados que o administrador ainda não classificou)."""
    from collections import Counter, defaultdict

    from ..models import Chamado, ordem_natural
    codigos = [codigo for codigo, _ in Chamado.INCIDENTES] + ['']
    contagem = defaultdict(Counter)
    for c in chamados:
        if so_com_responsavel and not c.responsavel_id:
            continue
        contagem[chave(c)][c.incidente or ''] += 1
    linhas = [{'nome': nome, 'valores': [cont[c] for c in codigos], 'total': sum(cont.values())}
              for nome, cont in sorted(contagem.items(), key=lambda item: (-sum(item[1].values()), ordem_natural(item[0])))]
    totais = [sum(linha['valores'][i] for linha in linhas) for i in range(len(codigos))]
    return {'colunas': [rotulo for _, rotulo in Chamado.INCIDENTES] + ['Sem classificar'],
            'linhas': linhas, 'totais': totais, 'total': sum(totais)}
