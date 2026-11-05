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
