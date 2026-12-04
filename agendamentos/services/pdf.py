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
        title='Relatório de Agendamentos',
    )
    estilos = getSampleStyleSheet()
    titulo = ParagraphStyle('Titulo', parent=estilos['Heading1'], fontSize=16, textColor=AZUL, alignment=TA_CENTER)
    celula = ParagraphStyle('Celula', parent=estilos['Normal'], fontSize=9, leading=11)

    elementos = []
    logo = _logo()
    if logo:
        elementos.append(logo)
    elementos.append(Paragraph('Relatório de Agendamentos', titulo))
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


# ----- Adesivos para chamar a Tecnologia Educacional (Configurações → Salas de aula → placas) -----
# 2 por folha A4 em retrato, 19 x 13 cm cada, com a linha de corte. O mesmo desenho da tela (placas.html),
# feito aqui para abrir no leitor de PDF do navegador antes de imprimir.

ADESIVO_LARGURA, ADESIVO_ALTURA = 19 * cm, 13 * cm
AZUL_ESCURO = colors.HexColor('#102646')
CINZA = colors.HexColor('#4a5a70')
FAIXA_CLARA = colors.HexColor('#e8f1fb')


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
    tela.setFont('Helvetica-Bold', 17)
    tela.drawRightString(x + w - m - 0.6 * cm, topo - faixa / 2 - 6, 'TECNOLOGIA EDUCACIONAL')
    # Rodapé: nome da sala e "Não precisa entrar no sistema"
    rodape = 1.15 * cm
    base = y + m
    tela.setFillColor(FAIXA_CLARA)
    tela.roundRect(x + m, base, w - 2 * m, rodape, 0.5 * cm, stroke=0, fill=1)
    tela.rect(x + m, base + rodape / 2, w - 2 * m, rodape / 2, stroke=0, fill=1)
    tela.setFillColor(AZUL_ESCURO)
    tela.setFont('Helvetica-Bold', 20)
    tela.drawString(x + m + 0.6 * cm, base + rodape / 2 - 7, sala.nome[:40])
    tela.setFillColor(CINZA)
    tela.setFont('Helvetica', 13)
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
        ('Helvetica-Bold', 25, 29, AZUL, 'Precisa da Tecnologia Educacional?'),
        ('Helvetica', 14.5, 19, AZUL_ESCURO, 'Aponte a câmera do celular para o QR e conte o problema. A equipe vem até a sala.'),
        ('Helvetica', 12.5, 16, CINZA, 'Projetor · Internet · Notebook · Som · Lousa'),
    ]
    linhas = [(fonte, tam, ent, cor, simpleSplit(texto, fonte, tam, largura_texto)) for fonte, tam, ent, cor, texto in blocos]
    espaco = 0.3 * cm
    altura = sum(ent * len(ls) for _, _, ent, _, ls in linhas) + espaco * (len(linhas) - 1)
    cursor = corpo_baixo + (corpo_alto - corpo_baixo + altura) / 2
    for fonte, tam, ent, cor, ls in linhas:
        tela.setFont(fonte, tam)
        tela.setFillColor(cor)
        for linha in ls:
            cursor -= ent
            tela.drawString(texto_x, cursor + (ent - tam) / 2 + 1, linha)
        cursor -= espaco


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
