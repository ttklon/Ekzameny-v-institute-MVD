# -*- coding: utf-8 -*-
"""Схема-плакат A4, АЛЬБОМНАЯ ориентация: столбцы = стадии производства.

Серым выделена «серая зона» — этап предварительной проверки, не урегулированный
главой 28 КоАП РФ. Вся графика — нативные таблицы Word.
Запуск: python3 build_poster_docx.py "Схема_плакат_A4.docx"
"""
import sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

import poster as P

FONT = "PT Astra Serif"
INK = "000000"
GREY = "595959"
LINE = "9A9A9A"
GREY_FILL = "E6E6E6"      # «серая зона»
ACCENT_FILL = "F4F4F4"    # блок предложения

# A4 landscape
PAGE_W, PAGE_H = 29.7, 21.0
ML, MR, MT, MB = 1.2, 1.2, 0.7, 0.7
USABLE = PAGE_W - ML - MR          # 27.3
GAP = 0.22
N = len(P.COLS)
COLW = (USABLE - GAP * (N - 1)) / N


def _el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn("w:" + k), str(v))
    return e


def set_run(run, size=8, bold=False, italic=False, color=INK, spacing=None):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.append(rf)
    for a in ("ascii", "hAnsi", "cs", "eastAsia"):
        rf.set(qn("w:" + a), FONT)
    if spacing:
        rPr.append(_el("w:spacing", val=int(spacing * 20)))
    return run


def p_fmt(p, before=0, after=0, line=1.0, align="left", indent=0, first_line=0,
          keep_next=False):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.left_indent = Cm(indent)
    pf.first_line_indent = Cm(first_line)
    pf.keep_with_next = keep_next
    pf.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT,
                    "center": WD_ALIGN_PARAGRAPH.CENTER,
                    "just": WD_ALIGN_PARAGRAPH.JUSTIFY}[align]
    return p


def add_p(container, text="", **kw):
    p = container.add_paragraph()
    p_fmt(p, kw.pop("before", 0), kw.pop("after", 0), kw.pop("line", 1.0),
          kw.pop("align", "left"), kw.pop("indent", 0), kw.pop("first_line", 0),
          kw.pop("keep_next", False))
    if text:
        set_run(p.add_run(text), kw.pop("size", 8), kw.pop("bold", False),
                kw.pop("italic", False), kw.pop("color", INK), kw.pop("spacing", None))
    return p


def cell_borders(cell, color=INK, sz=8, edges=("top", "left", "bottom", "right")):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders")
        tcPr.append(b)
    for e in edges:
        for old in b.findall(qn("w:" + e)):
            b.remove(old)
        b.append(_el("w:" + e, val="single", sz=sz, space=0, color=color))


def no_borders(table):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    b = OxmlElement("w:tblBorders")
    for e in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b.append(_el("w:" + e, val="nil"))
    tblPr.append(b)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(_el("w:shd", val="clear", color="auto", fill=color))


def margins(cell, top=60, bottom=60, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    m = OxmlElement("w:tcMar")
    m.append(_el("w:top", w=top, type="dxa"))
    m.append(_el("w:left", w=left, type="dxa"))
    m.append(_el("w:bottom", w=bottom, type="dxa"))
    m.append(_el("w:right", w=right, type="dxa"))
    tcPr.append(m)


def widths(table, cms):
    table.autofit = False
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(old)
    tblPr.append(_el("w:tblLayout", type="fixed"))
    for row in table.rows:
        row._tr.get_or_add_trPr().append(_el("w:cantSplit"))
        for cell, w in zip(row.cells, cms):
            cell.width = Cm(w)


def zero_spacing(table):
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p_fmt(p, 0, 0, 1.0, "left")


def para_rule(container, edge="top", sz=14, space=4, before=0, after=0):
    p = add_p(container, "", before=before, after=after)
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bdr.append(_el("w:" + edge, val="single", sz=sz, space=space, color=INK))
    pPr.append(bdr)
    return p


# ------------------------------------------------------------------ документ
doc = Document()
normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(8)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
normal.paragraph_format.space_after = Pt(0)
normal.paragraph_format.line_spacing = 1.0

sec = doc.sections[0]
sec.orientation = WD_ORIENT.LANDSCAPE
sec.page_width, sec.page_height = Cm(PAGE_W), Cm(PAGE_H)
sec.left_margin, sec.right_margin = Cm(ML), Cm(MR)
sec.top_margin, sec.bottom_margin = Cm(MT), Cm(MB)
sec.header_distance, sec.footer_distance = Cm(0.4), Cm(0.4)

# --- шапка листа
p = add_p(doc, "", after=1)
add_p(doc, "МИНИСТЕРСТВО ВНУТРЕННИХ ДЕЛ РОССИЙСКОЙ ФЕДЕРАЦИИ · БАРНАУЛЬСКИЙ "
           "ЮРИДИЧЕСКИЙ ИНСТИТУТ", size=8, color=GREY, spacing=0.5, after=1)
add_p(doc, P.TITLE, size=13.2, bold=True, spacing=0.2, after=1)
add_p(doc, P.SUBTITLE, size=8.6, italic=True, color=GREY, after=2)
para_rule(doc, "top", 12, 4, after=3)
add_p(doc, P.LEGEND, size=7.4, italic=True, color=GREY, after=4, align="just")

# --- сетка стадий
t = doc.add_table(rows=2, cols=2 * N - 1)
no_borders(t)
ws = []
for i in range(2 * N - 1):
    ws.append(GAP if i % 2 else COLW)
widths(t, ws)

HDR_H = 1.05
for i, c in enumerate(P.COLS):
    cell = t.cell(0, i * 2)
    margins(cell, 40, 50, 60, 60)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    shade(cell, GREY_FILL if c["grey"] else (ACCENT_FILL if c.get("accent") else "FFFFFF"))
    cell_borders(cell, INK, 12 if (c["grey"] or c.get("accent")) else 6)
    p = cell.paragraphs[0]
    p_fmt(p, 0, 0, 1.0, "center")
    set_run(p.add_run(c["num"]), 10.5, True, False, INK)
    p2 = cell.add_paragraph()
    p_fmt(p2, 0, 0, 1.0, "center")
    set_run(p2.add_run(c["name"]), 7.6, True, False, INK, spacing=0.3)
    p3 = cell.add_paragraph()
    p_fmt(p3, 1, 0, 1.0, "center")
    set_run(p3.add_run(c["kicker"] + " · " + c["glava"]), 7, False, True,
            GREY if not c["grey"] else INK)
    t.rows[0].height = Cm(HDR_H)

for i, c in enumerate(P.COLS):
    cell = t.cell(1, i * 2)
    margins(cell, 70, 70, 90, 90)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    cell_borders(cell, INK, 12 if (c["grey"] or c.get("accent")) else 6)
    shade(cell, "F7F7F7" if c["grey"] else "FFFFFF")
    first = True
    for j, (label, lines) in enumerate(c["blocks"]):
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        first = False
        p_fmt(p, 0 if j == 0 else 5, 1.5, 1.0, "left", keep_next=True)
        set_run(p.add_run(label), 6.9, True, False, INK, spacing=0.4)
        if label != "ЧТО СОВЕРШАЕТСЯ ФАКТИЧЕСКИ":
            pPr = p._p.get_or_add_pPr()
            bdr = OxmlElement("w:pBdr")
            bdr.append(_el("w:bottom", val="single", sz=4, space=1, color=LINE))
            pPr.append(bdr)
        for ln in lines:
            pp = cell.add_paragraph()
            if isinstance(ln, tuple):          # ветвь развилки
                mark, txt = ln
                p_fmt(pp, 0, 1.6, 1.02, "left", indent=0.8, first_line=-0.55)
                pPr = pp._p.get_or_add_pPr()
                bdr = OxmlElement("w:pBdr")
                bdr.append(_el("w:left", val="single", sz=8, space=6, color=INK))
                pPr.append(bdr)
                set_run(pp.add_run(mark + "  "), 7.7, True, False, INK)
                set_run(pp.add_run(txt), 7.7, False, False, INK)
            else:
                p_fmt(pp, 0, 1.4, 1.02, "just", indent=0.18, first_line=-0.18)
                set_run(pp.add_run("— "), 7.7, False, False, INK)
                set_run(pp.add_run(ln), 7.7, False, False, INK)

# --- вывод
para_rule(doc, "top", 14, 5, before=6, after=2)
add_p(doc, P.FOOT, size=7.9, bold=True, align="just", after=2)
add_p(doc, P.SOURCES, size=6.2, color=GREY, align="just", line=1.02)

zero_spacing(t)

out = sys.argv[1] if len(sys.argv) > 1 else "Схема_плакат_A4.docx"
doc.save(out)
print("saved:", out)
