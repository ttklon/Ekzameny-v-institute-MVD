# -*- coding: utf-8 -*-
"""PDF-превью схемы (A4, альбомная ориентация).

Служит только для контроля вёрстки: шрифт Tinos — метрический аналог
Times New Roman; для стрелки «→» подставлен DejaVu Serif.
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
for name, f in (("S", "Tinos-Regular.ttf"), ("SB", "Tinos-Bold.ttf"),
                ("SI", "Tinos-Italic.ttf"), ("SBI", "Tinos-BoldItalic.ttf")):
    pdfmetrics.registerFont(TTFont(name, os.path.join(FDIR, f)))
pdfmetrics.registerFontFamily("S", normal="S", bold="SB", italic="SI", boldItalic="SBI")
pdfmetrics.registerFont(TTFont("Arrow", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"))

INK = colors.HexColor("#000000")
GREY = colors.HexColor("#404040")
GREY_FILL = colors.HexColor("#D9D9D9")

W, H = landscape(A4)
ML, MR = 2.0 * cm, 1.0 * cm
MT, MB = 1.5 * cm, 1.0 * cm
USABLE = W - ML - MR
GAP = 0.18 * cm
N = len(P.COLS)
COLW = (USABLE - GAP * (N - 1)) / N

st = lambda **k: ParagraphStyle(k.pop("n", "x"), fontName=k.pop("f", "S"),
                                fontSize=k.pop("fs", 7), leading=k.pop("ld", 8.4),
                                textColor=k.pop("c", INK),
                                alignment=k.pop("al", TA_LEFT), **k)


class Rule(Flowable):
    def __init__(self, thick=1.0, space=3):
        super().__init__()
        self.t, self.space = thick, space
        self.height = space * 2

    def draw(self):
        self.canv.setStrokeColor(INK)
        self.canv.setLineWidth(self.t)
        self.canv.line(0, self.space, USABLE, self.space)


S = []
S.append(Paragraph("<b>МИНИСТЕРСТВО ВНУТРЕННИХ ДЕЛ РОССИЙСКОЙ ФЕДЕРАЦИИ</b>",
                   st(fs=9, ld=10.5, al=TA_CENTER)))
S.append(Paragraph("Барнаульский юридический институт", st(fs=9, ld=10.5, al=TA_CENTER)))
S.append(Spacer(1, 2))
S.append(Paragraph("<b>%s</b>" % P.TITLE, st(f="SB", fs=12, ld=14, al=TA_CENTER)))
S.append(Paragraph("<i>%s</i>" % P.SUBTITLE, st(f="SI", fs=8.4, ld=10, al=TA_CENTER)))
S.append(Spacer(1, 2))
S.append(Rule(1.4, 2.5))
S.append(Spacer(1, 4))


def header_flow(c):
    parts = [Paragraph("<b>%s. %s</b>" % (c["num"], c["name"]),
                       st(fs=8.8, ld=10.2, al=TA_CENTER))]
    kick = ("%s, %s" % (c["kicker"], c["glava"])) if c["grey"] else \
           "%s (%s)" % (c["glava"], c["kicker"].replace(" КоАП РФ", ""))
    parts.append(Paragraph("<i>%s</i>" % kick, st(fs=7, ld=8.4, al=TA_CENTER, c=GREY)))
    return parts


def body_flow(c):
    parts = []
    for j, (label, lines) in enumerate(c["blocks"]):
        parts.append(Paragraph("<b>%s</b>" % label,
                               st(fs=6.7, ld=7.4, spaceBefore=0 if j == 0 else 3.5,
                                  spaceAfter=0.8)))
        if all(isinstance(l, tuple) for l in lines):
            rows = []
            for mark, txt in lines:
                txt = txt.replace("\u2192", '<font name="Arrow">&#8594;</font>')
                rows.append([Paragraph("<b>%s</b> %s" % (mark, txt),
                                       st(fs=7.3, ld=8.4, al=TA_LEFT))])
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
                parts.append(Paragraph(ln, st(fs=7.3, ld=8.35, al=TA_LEFT,
                                              leftIndent=5, firstLineIndent=-5,
                                              spaceAfter=0.5)))
    return parts


hdr, bdy, col_w = [], [], []
for i, c in enumerate(P.COLS):
    hdr.append(header_flow(c))
    bdy.append(body_flow(c))
    col_w.append(COLW)
    if i < N - 1:
        hdr.append("")
        bdy.append("")
        col_w.append(GAP)

t = Table([hdr, bdy], colWidths=col_w, hAlign="LEFT")
style = [("VALIGN", (0, 0), (-1, 0), "MIDDLE"),
         ("VALIGN", (0, 1), (-1, 1), "TOP"),
         ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
         ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
         ("TOPPADDING", (0, 0), (-1, 0), 3),
         ("BOTTOMPADDING", (0, 0), (-1, 0), 3),
         ("TOPPADDING", (0, 1), (-1, 1), 2.5),
         ("BOTTOMPADDING", (0, 1), (-1, 1), 2.5)]
for i, c in enumerate(P.COLS):
    j = i * 2
    style.append(("BOX", (j, 0), (j, 0), 0.7, INK))
    style.append(("BOX", (j, 1), (j, 1), 0.7, INK))
    if c["grey"]:
        style.append(("BACKGROUND", (j, 0), (j, 0), GREY_FILL))
t.setStyle(TableStyle(style))
S.append(t)

S.append(Spacer(1, 3))
S.append(Paragraph("<i>%s</i>" % P.LEGEND, st(f="SI", fs=7.2, c=GREY, ld=8.6,
                                              al=TA_JUSTIFY)))
S.append(Spacer(1, 3))
S.append(Paragraph(P.FOOT, st(fs=8.6, ld=10.6, al=TA_JUSTIFY)))


def plain(canv, docp):
    canv.saveState()
    canv.setFont("S", 9)
    canv.setFillColor(INK)
    canv.drawCentredString(W / 2, MB - 13, "— %d —" % docp.page)
    canv.restoreState()


doc = BaseDocTemplate(sys.argv[1] if len(sys.argv) > 1 else "/tmp/poster.pdf",
                      pagesize=landscape(A4), leftMargin=ML, rightMargin=MR,
                      topMargin=MT, bottomMargin=MB,
                      title=P.TITLE,
                      author="Барнаульский юридический институт")
frame = Frame(ML, MB, USABLE, H - MT - MB, id="f",
              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=plain)])
doc.build(S)
print("saved:", doc.filename)
