# -*- coding: utf-8 -*-
"""PDF-превью схемы-плаката: A4 альбомная, столбцы = стадии.

Нужен только для проверки вёрстки. Шрифт — PT Serif (метрический аналог
PT Astra Serif), стрелки — DejaVu Serif (в PT Serif нет глифа «→»).
Запуск: python3 build_poster_pdf.py /tmp/poster.pdf
"""
import sys, os
from reportlab.lib.pagesizes import A4, landscape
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
LINE = colors.HexColor("#9A9A9A")
GREY_FILL = colors.HexColor("#E6E6E6")
GREY_BODY = colors.HexColor("#F7F7F7")
ACCENT_FILL = colors.HexColor("#F4F4F4")

W, H = landscape(A4)                      # 841.9 x 595.3
ML = MR = 1.2 * cm
MT, MB = 0.7 * cm, 0.7 * cm
USABLE = W - ML - MR
GAP = 0.22 * cm
N = len(P.COLS)
COLW = (USABLE - GAP * (N - 1)) / N

st = lambda **k: ParagraphStyle(k.pop("n", "x"), fontName=k.pop("f", "S"),
                                fontSize=k.pop("fs", 7), leading=k.pop("ld", 8.8),
                                textColor=k.pop("c", INK),
                                alignment=k.pop("al", TA_LEFT), **k)

S = []
S.append(Paragraph("МИНИСТЕРСТВО ВНУТРЕННИХ ДЕЛ РОССИЙСКОЙ ФЕДЕРАЦИИ · БАРНАУЛЬСКИЙ "
                   "ЮРИДИЧЕСКИЙ ИНСТИТУТ", st(fs=7.6, c=GREY, ld=9)))
S.append(Paragraph(P.TITLE, st(f="SB", fs=12.8, ld=14.2)))
S.append(Paragraph(P.SUBTITLE, st(f="SI", fs=8.2, c=GREY, ld=9.2)))
S.append(Spacer(1, 2))


class Rule(Flowable):
    def __init__(self, thick=0.8, space=3):
        super().__init__()
        self.t, self.space = thick, space
        self.height = space * 2

    def draw(self):
        self.canv.setStrokeColor(INK)
        self.canv.setLineWidth(self.t)
        self.canv.line(0, self.space, USABLE, self.space)


S.append(Rule(1.0, 3))
S.append(Spacer(1, 3))
S.append(Paragraph(P.LEGEND, st(f="SI", fs=7.2, c=GREY, ld=8.6, al=TA_JUSTIFY)))
S.append(Spacer(1, 5))


def header_flow(c):
    parts = [Paragraph("<b>%s</b>" % c["num"], st(fs=10.5, ld=11.8, al=TA_CENTER)),
             Paragraph("<b>%s</b>" % c["name"], st(fs=7.3, ld=8.6, al=TA_CENTER))]
    kick = c["kicker"] + " · " + c["glava"]
    parts.append(Paragraph(("<i>%s</i>" % kick) if c["grey"] else kick,
                           st(fs=6.3, ld=7.6, al=TA_CENTER, c=INK if c["grey"] else GREY)))
    return parts


def body_flow(c):
    parts = []
    for j, (label, lines) in enumerate(c["blocks"]):
        parts.append(Paragraph("<b>%s</b>" % label.upper(),
                               st(fs=6.7, ld=7.5, spaceBefore=0 if j == 0 else 4,
                                  spaceAfter=1)))
        if all(isinstance(l, tuple) for l in lines):
            # развилка: три ветви под общей вертикальной линейкой-«стволом»
            rows = []
            for mark, txt in lines:
                txt = txt.replace("\u2192", '<font name="Arrow">&#8594;</font>')
                rows.append([Paragraph("<b>%s</b>&nbsp; %s" % (mark, txt),
                                       st(fs=7.4, ld=8.6, al=TA_LEFT))])
            t = Table(rows, colWidths=[COLW - 18], hAlign="LEFT")
            t.setStyle(TableStyle([("LINEBEFORE", (0, 0), (0, -1), 1.0, INK),
                                   ("LEFTPADDING", (0, 0), (-1, -1), 6),
                                   ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                   ("TOPPADDING", (0, 0), (-1, -1), 0),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            parts.append(t)
        else:
            for ln in lines:
                parts.append(Paragraph("— " + ln,
                                       st(fs=7.4, ld=8.62, al=TA_JUSTIFY, leftIndent=5,
                                          firstLineIndent=-5, spaceAfter=0.6)))
    return parts


hdr, bdy = [], []
for i, c in enumerate(P.COLS):
    hdr.append(header_flow(c))
    bdy.append(body_flow(c))
    if i < N - 1:                     # пустая колонка-зазор
        hdr.append("")
        bdy.append("")

col_w = []
for i in range(N):
    col_w.append(COLW)
    if i < N - 1:
        col_w.append(GAP)

t = Table([hdr, bdy], colWidths=col_w, hAlign="LEFT")
style = [("VALIGN", (0, 0), (-1, 0), "MIDDLE"),
         ("VALIGN", (0, 1), (-1, 1), "TOP"),
         ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
         ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
         ("TOPPADDING", (0, 0), (-1, 0), 4),
         ("BOTTOMPADDING", (0, 0), (-1, 0), 4),
         ("TOPPADDING", (0, 1), (-1, 1), 3.0),
         ("BOTTOMPADDING", (0, 1), (-1, 1), 3.0)]
for i, c in enumerate(P.COLS):
    j = i * 2
    fill = GREY_FILL if c["grey"] else (ACCENT_FILL if c.get("accent") else colors.white)
    w = 1.3 if (c["grey"] or c.get("accent")) else 0.6
    style.append(("BOX", (j, 0), (j, 0), w, INK))
    style.append(("BOX", (j, 1), (j, 1), w, INK))
    style.append(("BACKGROUND", (j, 0), (j, 0), fill))
    if c["grey"]:
        style.append(("BACKGROUND", (j, 1), (j, 1), GREY_BODY))
t.setStyle(TableStyle(style))
S.append(t)

S.append(Spacer(1, 2))
S.append(Rule(1.2, 3))
S.append(Spacer(1, 2))
S.append(Paragraph("<b>%s</b>" % P.FOOT, st(fs=7.3, ld=8.6, al=TA_JUSTIFY)))
S.append(Paragraph(P.SOURCES, st(fs=5.5, ld=6.6, c=GREY, al=TA_JUSTIFY, spaceBefore=1.2)))


def plain(canv, docp):
    canv.saveState()
    canv.setFont("S", 7)
    canv.setFillColor(GREY)
    canv.drawCentredString(W / 2, MB - 11, "— %d —" % docp.page)
    canv.restoreState()


doc = BaseDocTemplate(sys.argv[1] if len(sys.argv) > 1 else "/tmp/poster.pdf",
                      pagesize=landscape(A4), leftMargin=ML, rightMargin=MR,
                      topMargin=MT, bottomMargin=MB,
                      title="Схема: стадии производства по делу об административном "
                            "правонарушении и место предварительной проверки",
                      author="Барнаульский юридический институт МВД России")
frame = Frame(ML, MB, USABLE, H - MT - MB, id="f",
              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=plain)])
doc.build(S)
print("saved:", doc.filename)
