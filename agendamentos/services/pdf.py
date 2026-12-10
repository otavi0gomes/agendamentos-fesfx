from io import BytesIO
from xml.sax.saxutils import escape

from django.contrib.staticfiles import finders
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..usuarios import nome_exibicao
from ..utils import plural

AZUL = colors.HexColor('#0b5cad')
AZUL_CLARO = colors.HexColor('#eaf2fb')


def _logo():
    caminho = finders.find('agendamentos/images/logo fsfx.png')
    if not caminho:
        return None
    logo = Image(caminho)
    proporcao = logo.imageHeight / logo.imageWidth
    logo.drawWidth = 3.2 * cm
    logo.drawHeight = 3.2 * cm * proporcao
    return logo


def gerar_pdf_agendamentos(agendamentos, usuario, descricao_filtro, incluir_professor=False):
    """Relatório em PDF (A4 paisagem) com os agendamentos informados"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=landscape(A4),
        leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.2 * cm, bottomMargin=1.2 * cm,
        title='Relatório de reservas',
    )
    estilos = getSampleStyleSheet()
    titulo = ParagraphStyle('Titulo', parent=estilos['Heading1'], fontSize=16, textColor=AZUL, alignment=TA_CENTER)
    celula = ParagraphStyle('Celula', parent=estilos['Normal'], fontSize=9, leading=11)

    elementos = []
    logo = _logo()
    if logo:
        elementos.append(logo)
    elementos.append(Paragraph('Relatório de reservas', titulo))
    elementos.append(Paragraph(
        f'<b>Usuário:</b> {escape(nome_exibicao(usuario))} &nbsp;&nbsp; '
        f'<b>Filtro:</b> {escape(descricao_filtro)} &nbsp;&nbsp; '
        f'<b>Gerado em:</b> {timezone.localtime():%d/%m/%Y %H:%M}',
        estilos['Normal'],
    ))
    elementos.append(Spacer(1, 0.4 * cm))

    cabecalho = ['Data', 'Horário', 'Turno', 'Ambiente', 'Turma', 'Aula', 'Segmento']
    if incluir_professor:
        cabecalho.insert(4, 'Professor')

    linhas = [cabecalho]
    for agendamento in agendamentos:
        linha = [
            agendamento.data.strftime('%d/%m/%Y'),
            str(agendamento.horario),
            agendamento.get_turno_display(),
            Paragraph(escape(agendamento.ambiente.nome), celula),
            Paragraph(escape(agendamento.turma.nome), celula),
            Paragraph(escape(agendamento.aula), celula),
            agendamento.get_segmento_extenso(),
        ]
        if incluir_professor:
            linha.insert(4, Paragraph(escape(agendamento.professor), celula))
        linhas.append(linha)

    if len(linhas) == 1:
        elementos.append(Paragraph('<b>Nenhum agendamento encontrado para este filtro.</b>', estilos['Normal']))
    else:
        tabela = Table(linhas, repeatRows=1)
        tabela.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), AZUL),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, AZUL_CLARO]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#c5d3e3')),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elementos.append(tabela)
        elementos.append(Spacer(1, 0.3 * cm))
        elementos.append(Paragraph(f'Total: {plural(len(linhas) - 1, "reserva")}', estilos['Normal']))

    doc.build(elementos)
    return buffer.getvalue()


def _estilo_tabela(primeira_coluna_negrito=False):
    estilo = [
        ('BACKGROUND', (0, 0), (-1, 0), AZUL),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, AZUL_CLARO]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#c5d3e3')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]
    if primeira_coluna_negrito:
        estilo.append(('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'))
    return TableStyle(estilo)


def gerar_pdf_chamados(dados, usuario):
    """Relatório dos chamados das salas (A4 paisagem): o resumo, os totais e a lista, com o filtro da página"""
    from reportlab.platypus import KeepTogether

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=landscape(A4),
        leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.2 * cm, bottomMargin=1.2 * cm,
        title='Relatório de Chamados',
    )
    estilos = getSampleStyleSheet()
    titulo = ParagraphStyle('Titulo', parent=estilos['Heading1'], fontSize=16, textColor=AZUL, alignment=TA_CENTER)
    subtitulo = ParagraphStyle('Subtitulo', parent=estilos['Heading2'], fontSize=12, textColor=AZUL, spaceBefore=10)
    celula = ParagraphStyle('Celula', parent=estilos['Normal'], fontSize=8.5, leading=10.5)
    administrador = dados.get('administrador')

    elementos = []
    logo = _logo()
    if logo:
        elementos.append(logo)
    elementos.append(Paragraph('Relatório de Chamados', titulo))
    elementos.append(Paragraph(
        f'<b>Usuário:</b> {escape(nome_exibicao(usuario))} &nbsp;&nbsp; '
        f'<b>Filtro:</b> {escape(dados.get("descricao_filtro", ""))} &nbsp;&nbsp; '
        f'<b>Gerado em:</b> {timezone.localtime():%d/%m/%Y %H:%M}',
        estilos['Normal'],
    ))
    elementos.append(Spacer(1, 0.3 * cm))

    if not dados['total']:
        elementos.append(Paragraph('<b>Nenhum chamado aberto para este filtro.</b>', estilos['Normal']))
        doc.build(elementos)
        return buffer.getvalue()

    def porcentagem(valor):
        return f'{valor}%' if valor is not None else '—'

    resumo = Table([
        ['Abertos', 'Resolvidos', 'Fechados sem resolver', 'Em aberto', 'Assumidos no prazo', 'Resolvidos no prazo',
         'Média para assumir', 'Média para resolver'],
        [dados['total'], dados['resolvidos'], dados['fechados'], dados['em_aberto'],
         f'{porcentagem(dados["pct_assumir"])} ({dados["assumidos_no_prazo"]} de {dados["assumidos_com_prazo"]})',
         f'{porcentagem(dados["pct_resolver"])} ({dados["resolvidos_no_prazo"]} de {dados["resolvidos_com_prazo"]})',
         dados['media_assumir'], dados['media_resolver']],
    ], hAlign='LEFT')
    resumo.setStyle(_estilo_tabela())
    elementos.append(resumo)
    elementos.append(Paragraph('Os tempos e os prazos contam só o horário de aula.', celula))

    # Totais lado a lado: por equipamento e por sala
    def tabela_total(titulo_coluna, linhas):
        tabela = Table([[titulo_coluna, 'Chamados', 'Resolvidos', 'Fora do prazo']] +
                       [[Paragraph(escape(linha['nome']), celula), linha['total'], linha['resolvidos'],
                         linha['fora_do_prazo']] for linha in linhas],
                       colWidths=[5.6 * cm, 2 * cm, 2 * cm, 2.3 * cm], repeatRows=1)
        tabela.setStyle(_estilo_tabela())
        return tabela

    lado_a_lado = Table([[tabela_total('Equipamento', dados['por_tipo']), tabela_total('Sala', dados['por_sala'])]],
                        colWidths=[12.8 * cm, 12.8 * cm], hAlign='LEFT')
    lado_a_lado.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0)]))
    elementos.append(Paragraph('Por equipamento e por sala', subtitulo))
    elementos.append(lado_a_lado)

    if dados.get('problemas_comuns'):
        problemas = Table([['Equipamento', 'Problema', 'Vezes']] +
                          [[item['equipamento'], Paragraph(escape(item['problema']), celula), item['total']]
                           for item in dados['problemas_comuns']],
                          colWidths=[5 * cm, 15 * cm, 2 * cm], repeatRows=1, hAlign='LEFT')
        problemas.setStyle(_estilo_tabela())
        elementos.append(KeepTogether([Paragraph('Problemas que mais se repetem', subtitulo), problemas]))

    # Tipo de incidente (só o administrador classifica), como a aba TOTAIS da planilha antiga
    if administrador:
        partes = []
        for titulo_tabela, primeira, tabela in (('Por segmento', 'Segmento', dados['incidente_por_segmento']),
                                                ('Por atendente', 'Atendente', dados['incidente_por_atendente'])):
            if not tabela['linhas']:
                continue
            linhas = [[primeira] + tabela['colunas'] + ['Total']]
            linhas += [[Paragraph(escape(linha['nome']), celula)] + linha['valores'] + [linha['total']]
                       for linha in tabela['linhas']]
            linhas.append(['Total'] + tabela['totais'] + [tabela['total']])
            corpo = Table(linhas, repeatRows=1)
            corpo.setStyle(_estilo_tabela(primeira_coluna_negrito=True))
            partes.append(KeepTogether([Paragraph(f'Tipo de incidente · {titulo_tabela.lower()}', subtitulo), corpo]))
        elementos.extend(partes)

    # A lista dos chamados
    elementos.append(Paragraph('Chamados', subtitulo))
    cabecalho = ['Nº', 'Aberto em', 'Sala', 'Turma', 'Equipamento', 'Professor', 'Situação', 'Responsável', 'Tempo']
    larguras = [1.2, 2.6, 3.2, 2.2, 3, 3.6, 3, 3.6, 2]  # com o Incidente: 26,6 cm de 26,7 úteis
    if administrador:
        cabecalho.append('Incidente')
        larguras.append(2.2)
    linhas = [cabecalho]
    for c in dados['chamados']:
        linha = [
            c.pk, f'{timezone.localtime(c.aberto_em):%d/%m/%Y %H:%M}', Paragraph(escape(c.sala.nome_com_segmento), celula),
            Paragraph(escape(c.nome_turma or '—'), celula),
            Paragraph(escape(c.get_tipo_display()), celula), Paragraph(escape(c.professor), celula),
            Paragraph(escape(c.get_situacao_display()), celula),
            Paragraph(escape(c.nome_responsavel or '—'), celula),
            c.tempo_ate_concluir or '—',
        ]
        if administrador:
            linha.append(c.get_incidente_display() or '—')
        linhas.append(linha)
    lista = Table(linhas, colWidths=[n * cm for n in larguras], repeatRows=1, hAlign='LEFT')
    lista.setStyle(_estilo_tabela())
    elementos.append(lista)
    elementos.append(Spacer(1, 0.3 * cm))
    elementos.append(Paragraph(f'Total: {plural(dados["total"], "chamado")}', estilos['Normal']))

    doc.build(elementos)
    return buffer.getvalue()


# ----- Adesivos para chamar a Tecnologia Educacional (Configurações → Salas de aula → placas) -----
# 2 por folha A4 em retrato, 19 x 13 cm cada, com a linha de corte. O mesmo desenho da tela (placas.html),
# feito aqui para abrir no leitor de PDF do navegador antes de imprimir.

ADESIVO_LARGURA, ADESIVO_ALTURA = 19 * cm, 13 * cm
AZUL_ESCURO = colors.HexColor('#102646')
CINZA = colors.HexColor('#4a5a70')
FAIXA_CLARA = colors.HexColor('#e8f1fb')


def _fontes_poppins():
    """Registra a Poppins (a mesma das telas; fontes/ttf, convertida do .woff2) uma vez. Sem os arquivos, fica a Helvetica."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    if 'Poppins' in pdfmetrics.getRegisteredFontNames():
        return 'Poppins', 'Poppins-SemiBold'
    normal = finders.find('agendamentos/fontes/ttf/poppins-400.ttf')
    forte = finders.find('agendamentos/fontes/ttf/poppins-600.ttf')
    if not (normal and forte):
        return 'Helvetica', 'Helvetica-Bold'
    pdfmetrics.registerFont(TTFont('Poppins', normal))
    pdfmetrics.registerFont(TTFont('Poppins-SemiBold', forte))
    return 'Poppins', 'Poppins-SemiBold'


# Ícones 2D dos equipamentos, no mesmo desenho do adesivo da tela (partials/icones_equipamentos.html):
# coordenadas numa caixa de 24 x 24, com y para baixo, como no SVG
ICONES_EQUIPAMENTOS = ('Projetor', 'Internet', 'Notebook', 'Som', 'Lousa')


def _desenhar_icone(tela, nome, x, y, lado):
    """Um ícone num quadrado de `lado`, com (x, y) no canto de baixo à esquerda"""
    e = lado / 24

    def px(cx):
        return x + cx * e

    def py(cy):
        return y + lado - cy * e

    def caixa(rx, ry, w, h, raio):
        tela.roundRect(px(rx), py(ry + h), w * e, h * e, raio * e, stroke=1, fill=0)

    def linha(*pontos):
        caminho = tela.beginPath()
        caminho.moveTo(px(pontos[0][0]), py(pontos[0][1]))
        for cx, cy in pontos[1:]:
            caminho.lineTo(px(cx), py(cy))
        tela.drawPath(caminho, stroke=1, fill=0)

    def roda(cx, cy, r, cheio=False):
        tela.circle(px(cx), py(cy), r * e, stroke=0 if cheio else 1, fill=1 if cheio else 0)

    def arco(cx, cy, r):
        tela.arc(px(cx) - r * e, py(cy) - r * e, px(cx) + r * e, py(cy) + r * e, 45, 90)

    if nome == 'Projetor':
        caixa(2.5, 8, 19, 9, 2)
        roda(15.5, 12.5, 2.6)
        linha((5.5, 11), (9.5, 11))
        linha((5.5, 14), (9.5, 14))
        linha((6, 17), (6, 19))
        linha((18, 17), (18, 19))
    elif nome == 'Internet':
        # Os mesmos arcos do SVG (raios 12, 7,5 e 3, com o centro abaixo da corda)
        arco(12, 18.47, 12)
        arco(12, 18.8, 7.5)
        arco(12, 19.04, 3)
        roda(12, 19.6, 1, cheio=True)
    elif nome == 'Notebook':
        caixa(5, 5, 14, 10, 1.5)
        linha((2.5, 19), (21.5, 19), (19.5, 15), (4.5, 15), (2.5, 19))
    elif nome == 'Som':
        caixa(6, 2.5, 12, 19, 2)
        roda(12, 14.5, 3.6)
        roda(12, 7.2, 1.4)
    elif nome == 'Lousa':
        caixa(2.5, 3.5, 19, 12.5, 1.5)
        linha((6.5, 12), (9.5, 8.5), (12, 11), (16, 6.5))
        linha((9, 21), (11, 16))
        linha((15, 21), (13, 16))


def _desenhar_icones(tela, x, y, fonte):
    """A fileira de ícones (círculo azul-claro, traço azul e o nome embaixo); (x, y) é o canto de baixo à esquerda"""
    circulo, vao = 1.45 * cm, 0.3 * cm
    for n, nome in enumerate(ICONES_EQUIPAMENTOS):
        cx = x + n * (circulo + vao) + circulo / 2
        cy = y + 0.45 * cm + circulo / 2
        tela.setFillColor(FAIXA_CLARA)
        tela.circle(cx, cy, circulo / 2, stroke=0, fill=1)
        tela.setStrokeColor(AZUL)
        tela.setFillColor(AZUL)
        tela.setLineWidth(1.6)
        tela.setLineCap(1)
        tela.setLineJoin(1)
        _desenhar_icone(tela, nome, cx - 0.475 * cm, cy - 0.475 * cm, 0.95 * cm)
        tela.setFillColor(CINZA)
        tela.setFont(fonte, 8.5)
        tela.drawCentredString(cx, y + 0.05 * cm, nome)
    return 0.45 * cm + circulo


def _desenhar_qr(tela, endereco, x, y, lado):
    """QR em vetor (quadradinhos), nítido em qualquer impressora; (x, y) é o canto de baixo à esquerda"""
    import segno
    linhas = list(segno.make(endereco, error='m').matrix_iter(scale=1, border=2))
    modulo = lado / len(linhas)
    tela.setFillColor(colors.white)
    tela.rect(x, y, lado, lado, stroke=0, fill=1)
    tela.setFillColor(AZUL_ESCURO)
    for i, linha in enumerate(linhas):
        for j, escuro in enumerate(linha):
            if escuro:
                tela.rect(x + j * modulo, y + lado - (i + 1) * modulo, modulo, modulo, stroke=0, fill=1)


def _desenhar_adesivo(tela, sala, endereco, x, y):
    from reportlab.lib.utils import simpleSplit
    normal, forte = _fontes_poppins()
    w, h = ADESIVO_LARGURA, ADESIVO_ALTURA
    # Linha de corte
    tela.setStrokeColor(colors.HexColor('#9aa6b8'))
    tela.setLineWidth(0.6)
    tela.setDash(3, 3)
    tela.roundRect(x, y, w, h, 0.8 * cm, stroke=1, fill=0)
    tela.setDash()
    # Moldura azul
    m = 0.35 * cm
    tela.setStrokeColor(AZUL)
    tela.setLineWidth(3)
    tela.roundRect(x + m, y + m, w - 2 * m, h - 2 * m, 0.5 * cm, stroke=1, fill=0)
    # Faixa do topo: logo e "TECNOLOGIA EDUCACIONAL"
    faixa = 1.6 * cm
    topo = y + h - m
    tela.setFillColor(AZUL)
    tela.roundRect(x + m, topo - faixa, w - 2 * m, faixa, 0.5 * cm, stroke=0, fill=1)
    tela.rect(x + m, topo - faixa, w - 2 * m, faixa / 2, stroke=0, fill=1)
    # Logo em branco, com o fundo transparente, direto na faixa azul
    caminho_logo = finders.find('agendamentos/images/logo-fsfx-branco.png')
    if caminho_logo:
        from reportlab.lib.utils import ImageReader
        logo = ImageReader(caminho_logo)
        lw, lh = logo.getSize()
        altura_logo = 1.4 * cm
        largura_logo = altura_logo * lw / lh
        tela.drawImage(logo, x + m + 0.6 * cm, topo - faixa / 2 - altura_logo / 2, largura_logo, altura_logo, mask='auto')
    tela.setFillColor(colors.white)
    tela.setFont(forte, 19)
    tela.drawRightString(x + w - m - 0.6 * cm, topo - faixa / 2 - 6.5, 'Tecnologia Educacional')
    # Rodapé: nome da sala e "Não precisa entrar no sistema"
    rodape = 1.15 * cm
    base = y + m
    tela.setFillColor(FAIXA_CLARA)
    tela.roundRect(x + m, base, w - 2 * m, rodape, 0.5 * cm, stroke=0, fill=1)
    tela.rect(x + m, base + rodape / 2, w - 2 * m, rodape / 2, stroke=0, fill=1)
    tela.setFillColor(AZUL)  # o nome da sala no mesmo azul da faixa
    tela.setFont(forte, 20)
    tela.drawString(x + m + 0.6 * cm, base + rodape / 2 - 7, sala.nome[:40])
    tela.setFillColor(CINZA)
    tela.setFont(normal, 13)
    tela.drawRightString(x + w - m - 0.6 * cm, base + rodape / 2 - 4.5, 'Não precisa entrar no sistema')
    # Corpo: QR à esquerda e o texto à direita
    lado = 6.6 * cm
    corpo_baixo, corpo_alto = base + rodape, topo - faixa
    qr_x = x + m + 0.6 * cm
    qr_y = corpo_baixo + (corpo_alto - corpo_baixo - lado) / 2
    _desenhar_qr(tela, endereco, qr_x, qr_y, lado)
    texto_x = qr_x + lado + 0.7 * cm
    largura_texto = x + w - m - 0.6 * cm - texto_x
    blocos = [
        (forte, 24, 30, AZUL, 'Precisa da Tecnologia Educacional?'),
        (normal, 13.5, 19, AZUL_ESCURO, 'Aponte a câmera do celular para o QR e conte o problema. A equipe vem até a sala.'),
    ]
    linhas = [(fonte, tam, ent, cor, simpleSplit(texto, fonte, tam, largura_texto)) for fonte, tam, ent, cor, texto in blocos]
    espaco = 0.3 * cm
    altura_icones = 0.45 * cm + 1.45 * cm
    altura = sum(ent * len(ls) for _, _, ent, _, ls in linhas) + espaco * len(linhas) + altura_icones
    cursor = corpo_baixo + (corpo_alto - corpo_baixo + altura) / 2
    for fonte, tam, ent, cor, ls in linhas:
        tela.setFont(fonte, tam)
        tela.setFillColor(cor)
        for linha in ls:
            cursor -= ent
            tela.drawString(texto_x, cursor + (ent - tam) / 2 + 1, linha)
        cursor -= espaco
    _desenhar_icones(tela, texto_x, cursor - altura_icones, normal)


def gerar_pdf_adesivos(adesivos):
    """PDF A4 em retrato com 2 adesivos por folha; adesivos = [(sala, endereço do QR), ...]"""
    from reportlab.pdfgen import canvas
    buffer = BytesIO()
    tela = canvas.Canvas(buffer, pagesize=A4)
    tela.setTitle('Adesivos da Tecnologia Educacional')
    largura, altura = A4
    vao = 1 * cm
    x = (largura - ADESIVO_LARGURA) / 2
    topo = altura - (altura - 2 * ADESIVO_ALTURA - vao) / 2
    for n, (sala, endereco) in enumerate(adesivos):
        if n and n % 2 == 0:
            tela.showPage()
        y = topo - ADESIVO_ALTURA if n % 2 == 0 else topo - 2 * ADESIVO_ALTURA - vao
        _desenhar_adesivo(tela, sala, endereco, x, y)
    tela.save()
    return buffer.getvalue()
