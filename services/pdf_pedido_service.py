from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.pdfgen import canvas as rl_canvas

# ── Paleta ────────────────────────────────────────────────────────────────────
DARK        = colors.HexColor("#A5A5A5") #Fundo do cabeçalho
ACCENT      = colors.HexColor("#000000") #Listras e contornos
LIGHT_GRAY  = colors.HexColor("#000000") #Linha no final do relatório
MID_GRAY    = colors.HexColor("#000000") #Nome do cliente + Data
RED         = colors.HexColor("#C0392B") #Total Final
WHITE       = colors.HexColor("#000000") #Nome do relatório e cabeçalho
BLACK       = colors.HexColor("#000000")

from utils import resource_path

LOGO_PATH   = Path(resource_path("assets/logo.png"))
OUTPUT_DIR  = Path(resource_path("exports"))

# ── Watermark + Header/Footer canvas ──────────────────────────────────────────
def _make_canvas_factory(pedido: dict, logo_path: Path):
    cliente  = pedido.get("cliente", "Cliente")
    data_str = pedido.get("data", "")
    hora_str = pedido.get("hora", "")

    def on_page(canv: rl_canvas.Canvas, doc):
        w, h = A4

        # ── fundo suave no cabeçalho ──────────────────────────────────────────
        canv.saveState()
        canv.setFillColor(DARK)
        canv.rect(0, h - 3.8 * cm, w, 3.8 * cm, fill=1, stroke=0)
        canv.restoreState()

        # ── logotipo watermark (centralizado, transparente) ───────────────────
        if logo_path.exists():
            canv.saveState()
            canv.setFillAlpha(0.18)
            logo_size = 20 * cm
            canv.drawImage(
                str(logo_path),
                (w - logo_size) / 2,
                (h - logo_size) / 2 - 1 * cm,
                width=logo_size,
                height=logo_size,
                preserveAspectRatio=True,
                mask="auto",
            )
            canv.restoreState()

        # ── título no cabeçalho ───────────────────────────────────────────────
        canv.saveState()
        canv.setFillColor(WHITE)
        canv.setFont("Helvetica-Bold", 17)
        canv.drawString(1.8 * cm, h - 1.7 * cm, f"Relatório de Pedido")
        canv.setFont("Helvetica-Bold", 11)
        canv.setFillColor(MID_GRAY)
        canv.drawString(1.8 * cm, h - 2.45 * cm, cliente)

        # data/hora — canto superior direito
        canv.setFont("Helvetica", 9)
        canv.setFillColor(MID_GRAY)
        dt_text = f"{data_str}  {hora_str}"
        canv.drawRightString(w - 1.8 * cm, h - 1.5 * cm, dt_text)

        # ── rodapé ────────────────────────────────────────────────────────────
        canv.saveState()
        canv.setStrokeColor(LIGHT_GRAY)
        canv.setLineWidth(0.5)
        canv.line(1.8 * cm, 1.6 * cm, w - 1.8 * cm, 1.6 * cm)
        canv.setFont("Helvetica", 8)
        canv.setFillColor(MID_GRAY)
        canv.drawString(1.8 * cm, 1.1 * cm, "Documento gerado automaticamente · LK Sistema de Pedidos")
        canv.drawRightString(w - 1.8 * cm, 1.1 * cm,
                             f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        canv.restoreState()

    return on_page


# ── Estilos de parágrafo ──────────────────────────────────────────────────────
def _styles():
    return {
        "section": ParagraphStyle(
            "section",
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=ACCENT,
            spaceAfter=4,
            leading=13,
        ),
        "cell_bold": ParagraphStyle(
            "cell_bold",
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=BLACK,
            leading=12,
        ),
        "cell": ParagraphStyle(
            "cell",
            fontName="Helvetica",
            fontSize=9,
            textColor=BLACK,
            leading=12,
        ),
        "footer_label": ParagraphStyle(
            "footer_label",
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=BLACK,
            alignment=TA_RIGHT,
            leading=16,
        ),
        "footer_total": ParagraphStyle(
            "footer_total",
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=RED,
            alignment=TA_RIGHT,
            leading=18,
        ),
        "footer_value": ParagraphStyle(
            "footer_value",
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=BLACK,
            alignment=TA_RIGHT,
            leading=16,
        ),
    }


# ── Tabela de itens ───────────────────────────────────────────────────────────
def _build_items_table(itens: list, st: dict) -> Table:
    cell_center_bold = ParagraphStyle(
        "cell_center_bold",
        parent=st["cell_bold"],
        alignment=TA_CENTER,
    )

    header = [
        Paragraph("PRODUTO",        st["cell_bold"]),     # esquerda
        Paragraph("QTD",            cell_center_bold),     # centro
        Paragraph("VALOR UNITÁRIO", cell_center_bold),     # centro
        Paragraph("TOTAL DO ITEM",  cell_center_bold),     # centro
    ]

    rows = [header]
    for item in itens:
        qtd      = item.get("qtd", 0)
        subtotal = item.get("subtotal", 0.0)
        unit     = subtotal / qtd if qtd else 0.0

        cell_center = ParagraphStyle(
            "cell_center",
            parent=st["cell"],
            alignment=TA_CENTER,
        )

        rows.append([
            Paragraph(item.get("nome", ""),  st["cell"]),        # esquerda
            Paragraph(str(qtd),              cell_center),        # centro
            Paragraph(f"R$ {unit:.2f}",      cell_center),        # centro
            Paragraph(f"R$ {subtotal:.2f}",  cell_center),        # centro
        ])

    col_widths = [8.5 * cm, 2 * cm, 4 * cm, 4 * cm]

    tbl = Table(rows, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        # cabeçalho
        ("BACKGROUND",    (0, 0), (-1, 0),  DARK),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  WHITE),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0),  9),
        # linhas de dados
        ("ROWBACKGROUND", (0, 1), (-1, -1), [WHITE, LIGHT_GRAY]),
        ("FONTNAME",      (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 1), (-1, -1), 9),
        ("TEXTCOLOR",     (0, 1), (-1, -1), WHITE),
        # padding
        ("TOPPADDING",    (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
        # ── alinhamentos ──────────────────────────────────────────
        ("ALIGN",         (0, 0), (0, -1),  "LEFT"),    # Produto: esquerda
        ("ALIGN",         (1, 0), (1, -1),  "CENTER"),  # QTD: centro
        ("ALIGN",         (2, 0), (2, -1),  "CENTER"),  # Valor unitário: centro
        ("ALIGN",         (3, 0), (3, -1),  "CENTER"),  # Total item: centro
        # cabeçalho alinhado igual às colunas
        ("ALIGN",         (1, 0), (-1, 0),  "CENTER"),
    ]))
    return tbl


# ── Tabela de rodapé financeiro ───────────────────────────────────────────────
def _build_footer_table(pedido: dict, st: dict) -> Table:
    subtotal       = pedido.get("subtotal", 0.0)
    desconto_pct   = pedido.get("desconto_pct", 0.0)
    desconto_valor = pedido.get("desconto_valor", 0.0)
    total          = pedido.get("total", 0.0)

    rows = [
        [Paragraph("Subtotal:",              st["footer_label"]),
         Paragraph(f"R$ {subtotal:.2f}",     st["footer_value"])],
    ]

    if desconto_valor > 0:
        rows.append([
            Paragraph(f"Desconto ({desconto_pct:.0f}%):", st["footer_label"]),
            Paragraph(f"- R$ {desconto_valor:.2f}",       st["footer_value"]),
        ])

    rows.append([
        Paragraph("Total Final:",          st["footer_total"]),
        Paragraph(f"R$ {total:.2f}",       st["footer_total"]),
    ])

    tbl = Table(rows, colWidths=[10 * cm, 4.5 * cm])
    tbl.setStyle(TableStyle([
        ("ALIGN",         (0, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEABOVE",     (0, -1), (-1, -1), 1, ACCENT),
        ("TOPPADDING",    (0, -1), (-1, -1), 8),
    ]))
    return tbl


# ── Função pública ────────────────────────────────────────────────────────────
def gerar_pdf_pedido(pedido: dict) -> str:
    cliente_raw  = pedido.get("cliente", "cliente")
    # formata igual ao dialog: primeira maiúscula resto minúsculo por palavra
    cliente_fmt  = cliente_raw.title()
    cliente_slug = cliente_fmt.replace(" ", "_")

    # ← subpasta com nome do cliente
    cliente_dir  = OUTPUT_DIR / cliente_slug
    cliente_dir.mkdir(parents=True, exist_ok=True)

    ts       = datetime.now().strftime("%d_%m-%H_%M")
    filename = cliente_dir / f"pedido_{ts}.pdf"

    st = _styles()
    on_page = _make_canvas_factory(pedido, LOGO_PATH)

    doc = SimpleDocTemplate(
        str(filename),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=4.4 * cm,      # espaço para o cabeçalho escuro
        bottomMargin=2.4 * cm,
    )

    story = []

    # ── rótulo de seção ───────────────────────────────────────────────────────
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("ITENS DO PEDIDO", st["section"]))
    story.append(Spacer(1, 0.15 * cm))

    # ── tabela de itens ───────────────────────────────────────────────────────
    story.append(_build_items_table(pedido.get("itens", []), st))
    story.append(Spacer(1, 1.0 * cm))

    # ── divisória ─────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5,
                            color=colors.HexColor("#D8DEE9"), spaceAfter=0.6 * cm))

    # ── resumo financeiro (direita) ───────────────────────────────────────────
    w_page = A4[0] - 3.6 * cm   # largura útil
    footer_tbl = _build_footer_table(pedido, st)

    # embrulha numa tabela de layout para empurrar para a direita
    outer = Table(
        [[Paragraph("", st["cell"]), footer_tbl]],
        colWidths=[w_page - 14.5 * cm, 14.5 * cm],
    )
    outer.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(outer)

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return str(filename)