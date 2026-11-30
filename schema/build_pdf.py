# -*- coding: utf-8 -*-
"""PDF-версия схемы (A4, PT Serif — метрический аналог PT Astra Serif)."""
import sys, os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Table, TableStyle, KeepTogether,
                                PageBreak, Flowable, ListFlowable, ListItem)

import content as C

FDIR = os.environ.get("PDF_FONTS", "/tmp/fonts")
pdfmetrics.registerFont(TTFont("Serif", os.path.join(FDIR, "PTSerif-Regular.ttf")))
pdfmetrics.registerFont(TTFont("Serif-B", os.path.join(FDIR, "PTSerif-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Serif-I", os.path.join(FDIR, "PTSerif-Italic.ttf")))
pdfmetrics.registerFont(TTFont("Serif-BI", os.path.join(FDIR, "PTSerif-BoldItalic.ttf")))
pdfmetrics.registerFont(TTFont("Arrow", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"))
pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-B",
                              italic="Serif-I", boldItalic="Serif-BI")

INK = colors.HexColor("#000000")
GREY = colors.HexColor("#595959")
LINE = colors.HexColor("#808080")
LIGHT = colors.HexColor("#F2F2F2")

W, H = A4
LM = RM = 2 * cm
TM = BM = 2 * cm
USABLE = W - LM - RM

ss = lambda **k: ParagraphStyle("x", fontName="Serif", fontSize=k.pop("fs", 12),
                               leading=k.pop("ld", 15), **k)

BODY = ParagraphStyle("body", fontName="Serif", fontSize=11.5, leading=16.5,
                      alignment=TA_JUSTIFY, spaceAfter=5, firstLineIndent=1.25 * cm,
                      textColor=INK)
H1 = ParagraphStyle("h1", fontName="Serif-B", fontSize=12.5, leading=16, spaceBefore=13,
                    spaceAfter=7, textColor=INK, keepWithNext=1)
H2 = ParagraphStyle("h2", fontName="Serif-B", fontSize=11.8, leading=15, spaceBefore=9,
                    spaceAfter=4, textColor=INK)
CAP = ParagraphStyle("cap", fontName="Serif", fontSize=10, leading=13, spaceBefore=8,
                     spaceAfter=3.5, textColor=INK, keepWithNext=1)
NOTE = ParagraphStyle("note", fontName="Serif-I", fontSize=9.3, leading=12.3,
                      spaceBefore=3, spaceAfter=9, textColor=GREY, alignment=TA_JUSTIFY)
TH = ParagraphStyle("th", fontName="Serif-B", fontSize=9.3, leading=12, textColor=INK)
TD = ParagraphStyle("td", fontName="Serif", fontSize=9.6, leading=12.8, textColor=INK,
                    alignment=TA_LEFT)
TDJ = ParagraphStyle("tdj", parent=TD, alignment=TA_JUSTIFY)
TDC = ParagraphStyle("tdc", parent=TD, alignment=TA_CENTER)
QUOTE = ParagraphStyle("q", fontName="Serif-I", fontSize=11.5, leading=16.5,
                       alignment=TA_JUSTIFY, textColor=INK, leftIndent=14, spaceBefore=4,
                       spaceAfter=8)


class HR(Flowable):
    def __init__(self, w=USABLE, thick=0.5, color=INK, space=6):
        super().__init__()
        self.w, self.thick, self.color, self.space = w, thick, color, space
        self.height = space * 2

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thick)
        self.canv.line(0, self.space, self.w, self.space)


def P(text, st=TD):
    return Paragraph(text, st)


# ---------------------------------------------------------------- шаблон страницы
def page(canv, doc):
    canv.saveState()
    canv.setFont("Serif", 8)
    canv.setFillColor(GREY)
    canv.drawString(LM, H - TM + 14, "Предварительная проверка информации об административном правонарушении")
    canv.drawRightString(W - RM, H - TM + 14, "Схема из пяти блоков")
    canv.setStrokeColor(LINE)
    canv.setLineWidth(0.4)
    canv.line(LM, H - TM + 8, W - RM, H - TM + 8)
    canv.line(LM, BM - 10, W - RM, BM - 10)
    canv.drawCentredString(W / 2, BM - 22, "— %d —" % doc.page)
    canv.restoreState()


def plain(canv, doc):
    canv.saveState()
    canv.setFont("Serif", 9)
    canv.setFillColor(GREY)
    canv.drawCentredString(W / 2, BM - 22, "— %d —" % doc.page)
    canv.restoreState()


doc = BaseDocTemplate(sys.argv[1] if len(sys.argv) > 1 else "Схема_5_блоков.pdf",
                      pagesize=A4, leftMargin=LM, rightMargin=RM,
                      topMargin=TM, bottomMargin=BM,
                      title="Схема предварительной проверки информации об административном правонарушении",
                      author="Барнаульский юридический институт МВД России")
frame = Frame(LM, BM, USABLE, H - TM - BM, id="f", leftPadding=0, rightPadding=0,
              topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate(id="first", frames=[frame], onPage=plain),
                      PageTemplate(id="main", frames=[frame], onPage=page)])
from reportlab.platypus import NextPageTemplate

S = [NextPageTemplate("main")]

# ---------------------------------------------------------------- титул
S.append(Spacer(1, 0.4 * cm))
S.append(Paragraph("МИНИСТЕРСТВО ВНУТРЕННИХ ДЕЛ РОССИЙСКОЙ ФЕДЕРАЦИИ",
                   ParagraphStyle("t1", fontName="Serif-B", fontSize=10.5, leading=14,
                                  alignment=TA_CENTER)))
S.append(Paragraph("Барнаульский юридический институт МВД России",
                   ParagraphStyle("t2", fontName="Serif", fontSize=10.5, leading=14,
                                  alignment=TA_CENTER)))
S.append(Spacer(1, 3.6 * cm))
S.append(Paragraph("СХЕМА-ВИЗУАЛИЗАЦИЯ",
                   ParagraphStyle("t3", fontName="Serif-B", fontSize=12, leading=16,
                                  alignment=TA_CENTER, spaceAfter=10)))
S.append(Paragraph("ПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА ИНФОРМАЦИИ",
                   ParagraphStyle("t4", fontName="Serif-B", fontSize=18, leading=24,
                                  alignment=TA_CENTER)))
S.append(Paragraph("ОБ АДМИНИСТРАТИВНОМ ПРАВОНАРУШЕНИИ",
                   ParagraphStyle("t5", fontName="Serif-B", fontSize=18, leading=24,
                                  alignment=TA_CENTER)))
S.append(Spacer(1, 0.5 * cm))
S.append(Paragraph("пять блоков: пробел в праве, стадии, этап проверки,<br/>возбуждение дела "
                   "и предложения по совершенствованию законодательства",
                   ParagraphStyle("t6", fontName="Serif-I", fontSize=11.5, leading=16,
                                  alignment=TA_CENTER)))
S.append(Spacer(1, 4.2 * cm))
S.append(Paragraph("к научно-исследовательской работе",
                   ParagraphStyle("t7", fontName="Serif", fontSize=11, leading=15,
                                  alignment=TA_CENTER, spaceAfter=5)))
S.append(Paragraph("«Правовое регулирование и практика проведения предварительной проверки "
                   "информации об административном правонарушении: проблемы и пути их решения»",
                   ParagraphStyle("t8", fontName="Serif-I", fontSize=11, leading=15,
                                  alignment=TA_CENTER, leftIndent=1.5 * cm,
                                  rightIndent=1.5 * cm)))
S.append(Spacer(1, 3.4 * cm))
S.append(Paragraph("Всероссийский конкурс научно-исследовательских работ «Закон и правопорядок»",
                   ParagraphStyle("t9", fontName="Serif", fontSize=9.5, leading=13,
                                  alignment=TA_CENTER, textColor=GREY)))
S.append(Paragraph("Тематический раздел: повышение эффективности административной деятельности "
                   "органов внутренних дел Российской Федерации по обеспечению общественного "
                   "порядка и общественной безопасности",
                   ParagraphStyle("t10", fontName="Serif", fontSize=9.5, leading=13,
                                  alignment=TA_CENTER, textColor=GREY, leftIndent=1.6 * cm,
                                  rightIndent=1.6 * cm)))
S.append(Spacer(1, 2.9 * cm))
S.append(Paragraph("2026", ParagraphStyle("t11", fontName="Serif-B", fontSize=12, leading=16,
                                         alignment=TA_CENTER)))
S.append(PageBreak())

# ---------------------------------------------------------------- содержание
S.append(Paragraph("СОДЕРЖАНИЕ", ParagraphStyle("h0", fontName="Serif-B", fontSize=13,
                                                leading=17, alignment=TA_CENTER,
                                                spaceAfter=13)))
TOC = [
    ("Перечень сокращений", "3"),
    ("Блок 1. «Серая зона»: неурегулированный этап проверки", "3"),
    ("1.1. Существо пробела", "3"),
    ("1.2. Способы восполнения пробела, сложившиеся на практике", "4"),
    ("1.3. Правонарушения, выявляемые до и после возбуждения дела", "5"),
    ("1.4. Процессуальные средства и меры принуждения на этапе проверки", "5"),
    ("Блок 2. Стадии производства и моменты перехода", "6"),
    ("Блок 3. Этап предварительной проверки: потребность, отсутствие нормы, границы аналогий", "7"),
    ("3.1. Что требуется и что обеспечено нормой", "7"),
    ("3.2. Шесть отсутствующих элементов", "8"),
    ("3.3. Почему аналогии не заменяют этап", "8"),
    ("Блок 4. Глава 28 КоАП РФ: возбуждение дела", "9"),
    ("Блок 5. Решение: обособление предварительной проверки", "10"),
    ("Нормативные правовые акты и судебная практика", "12"),
]
rows = []
for name, pg in TOC:
    bold = not name[0].isdigit()
    style = ParagraphStyle("toc", fontName="Serif-B" if bold else "Serif", fontSize=10.8,
                           leading=15, textColor=INK)
    rows.append([Paragraph(("&nbsp;&nbsp;&nbsp;&nbsp;" if name[0].isdigit() else "") + name, style),
                 Paragraph(pg, ParagraphStyle("tocp", parent=style, alignment=TA_RIGHT))])
t = Table(rows, colWidths=[USABLE - 1.2 * cm, 1.2 * cm])
t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                       ("LEFTPADDING", (0, 0), (-1, -1), 0),
                       ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                       ("TOPPADDING", (0, 0), (-1, -1), 2),
                       ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
S.append(t)
S.append(PageBreak())

# ---------------------------------------------------------------- тело
def render_table(spec):
    widths_ = [w * cm for w in spec["widths"]]
    ncol = len(widths_)
    data = [[Paragraph(spec["caption"],
                       ParagraphStyle("capin", fontName="Serif", fontSize=10, leading=13,
                                      spaceBefore=2, spaceAfter=1))] + [""] * (ncol - 1)]
    data.append([Paragraph(h, TH) for h in spec["header"]])
    for row in spec["rows"]:
        cells = []
        for j, v in enumerate(row):
            st = TDC if widths_[j] <= 2.2 * cm else TD
            cells.append(Paragraph(v, st))
        data.append(cells)
    t = Table(data, colWidths=widths_, repeatRows=2, hAlign="LEFT")
    style = [
        ("SPAN", (0, 0), (-1, 0)),
        ("GRID", (0, 1), (-1, -1), 0.45, LINE),
        ("BACKGROUND", (0, 1), (-1, 1), LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, 0), 0),
        ("TOPPADDING", (0, 0), (-1, 0), 7),
    ]
    t.setStyle(TableStyle(style))
    parts = [t]
    if spec.get("note"):
        parts.append(Paragraph(spec["note"], NOTE))
    else:
        parts.append(Spacer(1, 9))
    return parts


def render_figure(spec):
    boxes = spec["boxes"]
    n = len(boxes)
    cells = []
    ws = []
    for i, b in enumerate(boxes):
        cells.append(Paragraph(b.replace("\n", "<br/>"),
                               ParagraphStyle("bx", fontName="Serif", fontSize=8.6,
                                              leading=11, alignment=TA_CENTER)))
        ws.append((USABLE - (n - 1) * 0.7 * cm) / n)
        if i < n - 1:
            cells.append(Paragraph("&#8594;", ParagraphStyle("ar", fontName="Arrow",
                                                             fontSize=12, leading=11,
                                                             alignment=TA_CENTER)))
            ws.append(0.7 * cm)
    t = Table([cells], colWidths=ws, hAlign="LEFT")
    style = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("LEFTPADDING", (0, 0), (-1, -1), 3),
             ("RIGHTPADDING", (0, 0), (-1, -1), 3),
             ("TOPPADDING", (0, 0), (-1, -1), 6),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]
    for i in range(0, len(cells), 2):
        style.append(("BOX", (i, 0), (i, 0), 0.8, INK))
    t.setStyle(TableStyle(style))
    return KeepTogether([Paragraph(spec["caption"], CAP), t,
                         Paragraph("Переходами служат: 1 — составление протокола; 2 — передача "
                                   "материалов (ч. 1 ст. 28.8 КоАП РФ); 3 — вынесение "
                                   "постановления; 4 — вступление в законную силу "
                                   "(ст. 31.1 КоАП РФ).", NOTE)])


for block in C.DOC:
    kind = block[0]
    if kind == "h":
        if block[1].startswith("НОРМАТИВНЫЕ"):
            S.append(PageBreak())
        S.append(Paragraph(block[1], H1))
        S.append(HR(thick=0.7, space=2))
    elif kind == "h2":
        S.append(Paragraph(block[1], H2))
    elif kind == "p":
        S.append(Paragraph(block[1], BODY))
    elif kind == "table":
        S.extend(render_table(block[1]))
    elif kind == "fig":
        S.append(render_figure(block[1]))
    elif kind == "quote":
        S.append(Paragraph(block[1], QUOTE))
    elif kind == "abbr":
        rows = [[Paragraph(a, ParagraphStyle("ab", fontName="Serif-B", fontSize=11,
                                             leading=14.5)),
                 Paragraph("— " + b, ParagraphStyle("ab2", fontName="Serif", fontSize=11,
                                                    leading=14.5, alignment=TA_LEFT))]
                for a, b in block[1]]
        t = Table(rows, colWidths=[3.2 * cm, USABLE - 3.2 * cm], hAlign="LEFT")
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (0, -1), 10),
                               ("TOPPADDING", (0, 0), (-1, -1), 1.5),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
        S.append(t)
    elif kind == "refs":
        for i, ref in enumerate(block[1], 1):
            S.append(Paragraph("%d. %s" % (i, ref),
                               ParagraphStyle("ref", fontName="Serif", fontSize=10.5,
                                              leading=14.5, alignment=TA_LEFT,
                                              leftIndent=0.7 * cm, firstLineIndent=-0.7 * cm,
                                              spaceAfter=3)))

doc.build(S)
print("saved:", doc.filename)
