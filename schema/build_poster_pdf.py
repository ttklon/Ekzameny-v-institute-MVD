# -*- coding: utf-8 -*-
"""PDF-превью схемы-плаката (A4 книжная). Нужен только для проверки вёрстки.

Шрифт — PT Serif (метрический аналог PT Astra Serif, в системе его нет).
Запуск: python3 build_poster_pdf.py /tmp/poster.pdf
"""
import sys, os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Table, TableStyle, Flowable)

import poster as P

FDIR = os.environ.get("PDF_FONTS", "/tmp/fonts")
for name, f in (("S", "PTSerif-Regular.ttf"), ("SB", "PTSerif-Bold.ttf"),
                ("SI", "PTSerif-Italic.ttf"), ("SBI", "PTSerif-BoldItalic.ttf")):
    pdfmetrics.registerFont(TTFont(name, os.path.join(FDIR, f)))
pdfmetrics.registerFontFamily("S", normal="S", bold="SB", italic="SI", boldItalic="SBI")
pdfmetrics.registerFont(TTFont("Arrow", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"))

INK = colors.HexColor("#000000")
GREY = colors.HexColor("#595959")
LIGHT = colors.HexColor("#EDEDED")

W, H = A4
LM = RM = 1.5 * cm
TM, BM = 1.4 * cm, 1.2 * cm
USABLE = W - LM - RM
GAP = 0.5 * cm
COL = (USABLE - GAP) / 2

st = lambda **k: ParagraphStyle(k.pop("n", "x"), fontName=k.pop("f", "S"),
                                fontSize=k.pop("fs", 8), leading=k.pop("ld", 10.4),
                                textColor=k.pop("c", INK),
                                alignment=k.pop("al", TA_LEFT), **k)

S = []
S.append(Paragraph("МИНИСТЕРСТВО ВНУТРЕННИХ ДЕЛ РОССИЙСКОЙ ФЕДЕРАЦИИ  ·  "
                   "БАРНАУЛЬСКИЙ ЮРИДИЧЕСКИЙ ИНСТИТУТ",
                   st(fs=9.2, c=GREY, ld=11.5)))
S.append(Spacer(1, 3))
S.append(Paragraph("СХЕМА", st(fs=10, c=GREY, ld=13)))
S.append(Paragraph(P.TITLE, st(f="SB", fs=19, ld=22)))
S.append(Paragraph(P.TITLE2, st(f="SB", fs=19, ld=22)))
S.append(Spacer(1, 3))
S.append(Paragraph("пять блоков: пробел в праве · стадии · дефицит нормы · "
                   "возбуждение дела · предложение", st(f="SI", fs=10.5, c=GREY, ld=13)))
S.append(Spacer(1, 4))


class Rule(Flowable):
    def __init__(self, thick=0.8, space=3):
        super().__init__()
        self.t, self.space = thick, space
        self.height = space * 2

    def draw(self):
        self.canv.setStrokeColor(INK)
        self.canv.setLineWidth(self.t)
        self.canv.line(0, self.space, USABLE, self.space)


S.append(Rule(1.0, 4))
S.append(Spacer(1, 4))

# --- полоса стадий
S.append(Paragraph(P.STRIP_CAPTION.upper(), st(fs=9, c=GREY, ld=11)))
S.append(Spacer(1, 2))
n = len(P.STRIP)
cells, ws = [], []
for i, (name, note, gap) in enumerate(P.STRIP):
    cells.append(Paragraph("<b>%s</b><br/><font size=8.6 color=%s>%s</font>"
                           % (name, "#595959" if gap else "#000000",
                              ("<i>%s</i>" % note) if gap else note),
                           st(fs=9.4, ld=11.4, al=TA_CENTER)))
    ws.append((USABLE - 0.4 * cm * (n - 1)) / n)
    if i < n - 1:
        cells.append(Paragraph("&#8594;", st(f="Arrow", fs=11.5, ld=13, al=TA_CENTER)))
        ws.append(0.4 * cm)
t = Table([cells], colWidths=ws, hAlign="LEFT")
style = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
         ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
         ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]
for i in range(0, len(cells), 2):
    gap = P.STRIP[i // 2][2]
    style.append(("BOX", (i, 0), (i, 0), 1.6 if gap else 0.55, INK))
    if gap:
        style.append(("BACKGROUND", (i, 0), (i, 0), LIGHT))
t.setStyle(TableStyle(style))
S.append(t)
S.append(Spacer(1, 2))
S.append(Paragraph(P.STAGE_NOTE, st(f="SI", fs=8.4, c=GREY, ld=10.6)))
S.append(Spacer(1, 7))


def block_flow(b):
    parts = [Paragraph("<b>БЛОК %s</b>&nbsp;&nbsp;<font size=6.8 color=#595959><i>%s</i></font>"
                       % (b["num"], b["mark"]), st(fs=10.4, ld=12.8)),
             Spacer(1, 1.5),
             Paragraph("<b>%s</b>" % b["title"], st(fs=10.8, ld=13.2))]
    for ln in b.get("lines", []):
        parts.append(Spacer(1, 1.8))
        parts.append(Paragraph("— " + ln, st(fs=9.3, ld=11.9, al=TA_LEFT)))
    for chip in b.get("chips", []):
        parts.append(Spacer(1, 0.8))
        parts.append(Paragraph("·&nbsp;&nbsp;" + chip, st(fs=10.2, ld=13.4, leftIndent=11)))
    if b.get("quote"):
        parts.append(Spacer(1, 1.8))
        q = Paragraph("<i>%s</i>" % b["quote"], st(f="SI", fs=9.3, ld=11.9, al=TA_LEFT,
                                                   leftIndent=11))
        parts.append(q)
    if b.get("formula"):
        parts.append(Spacer(1, 4))
        fml = b["formula"].replace("\u2192", '<font name="Arrow">&#8594;</font>')
        parts.append(Paragraph("<b>%s</b>" % fml, st(fs=10.2, ld=12.6)))
    if b.get("formula_note"):
        parts.append(Paragraph("<i>%s</i>" % b["formula_note"], st(f="SI", fs=8.8, ld=11,
                                                                  c=GREY)))
    return parts


def row(b1, b2=None):
    """Ряд: две рамки одинаковой высоты (или одна на всю ширину)."""
    if b2 is None:
        t = Table([[block_flow(b1)]], colWidths=[USABLE], hAlign="LEFT")
        t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.9, INK),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 7),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                               ("TOPPADDING", (0, 0), (-1, -1), 6),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        return t
    t = Table([[block_flow(b1), "", block_flow(b2)]],
              colWidths=[COL, GAP, COL], hAlign="LEFT")
    t.setStyle(TableStyle([("BOX", (0, 0), (0, 0), 0.9, INK),
                           ("BOX", (2, 0), (2, 0), 0.9, INK),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (0, 0), 7),
                           ("RIGHTPADDING", (0, 0), (0, 0), 7),
                           ("LEFTPADDING", (2, 0), (2, 0), 7),
                           ("RIGHTPADDING", (2, 0), (2, 0), 7),
                           ("LEFTPADDING", (1, 0), (1, 0), 0),
                           ("RIGHTPADDING", (1, 0), (1, 0), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 6),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


B = P.BLOCKS
S.append(row(B[0], B[1]))
S.append(Spacer(1, 7))
S.append(row(B[2], B[3]))
S.append(Spacer(1, 7))
S.append(row(B[4]))
S.append(Spacer(1, 8))
S.append(Rule(1.4, 5))
S.append(Spacer(1, 3))
S.append(Paragraph("<b>%s</b>" % P.FOOT, st(fs=11, ld=14, al=TA_JUSTIFY)))
S.append(Spacer(1, 4))
S.append(Paragraph("Нормативная основа: Конституция РФ (ст. 33) · КоАП РФ (гл. 24, 25, 27, "
                   "28–31; ст. 28.1, 28.1.1, 28.2, 28.5, 28.7–28.9, 26.10) · ФЗ «О полиции» "
                   "(ст. 12, 13) · ФЗ № 59-ФЗ (ч. 2 ст. 1, ст. 8, 12) · приказ МВД России "
                   "от 29.08.2014 № 736 (п. 5, 40, 58–62) · приказ МВД России от 05.05.2012 "
                   "№ 403 · постановление КС РФ от 30.03.2021 № 9-П.",
                   st(fs=7.6, c=GREY, ld=9.8, al=TA_JUSTIFY, spaceBefore=1)))


def plain(canv, docp):
    canv.saveState()
    canv.setFont("S", 8)
    canv.setFillColor(GREY)
    canv.drawCentredString(W / 2, BM - 14, "— %d —" % docp.page)
    canv.restoreState()


doc = BaseDocTemplate(sys.argv[1] if len(sys.argv) > 1 else "/tmp/poster.pdf",
                      pagesize=A4, leftMargin=LM, rightMargin=RM,
                      topMargin=TM, bottomMargin=BM,
                      title="Схема предварительной проверки информации об административном "
                            "правонарушении",
                      author="Барнаульский юридический институт МВД России")
frame = Frame(LM, BM, USABLE, H - TM - BM, id="f",
              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=plain)])
doc.build(S)
print("saved:", doc.filename)
