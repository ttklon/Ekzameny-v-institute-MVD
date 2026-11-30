# -*- coding: utf-8 -*-
"""Схема-плакат на один лист A4 (книжная ориентация), DOCX.

Всё построено на нативных таблицах Word: рамки блоков, полоса стадий,
стрелки, «формулы». Ни картинок, ни цветных плашек.
Запуск:  python3 build_poster_docx.py "Схема_плакат_A4.docx"
"""
import sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

import poster as P

FONT = "PT Astra Serif"
INK = "000000"
GREY = "595959"
LINE = "808080"
LIGHT = "EDEDED"

USABLE = 18.0          # 21 - 1.5 - 1.5
GAP = 0.5              # зазор между блоками
COL = (USABLE - GAP) / 2


def _el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn("w:" + k), str(v))
    return e


def set_run(run, size=9, bold=False, italic=False, color=INK, spacing=None, caps=False):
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
    if caps:
        run.font.all_caps = True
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
                    "just": WD_ALIGN_PARAGRAPH.JUSTIFY,
                    "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    return p


def add_p(container, text="", **kw):
    p = container.add_paragraph()
    p_fmt(p, kw.pop("before", 0), kw.pop("after", 0), kw.pop("line", 1.0),
          kw.pop("align", "left"), kw.pop("indent", 0), kw.pop("first_line", 0),
          kw.pop("keep_next", False))
    if text:
        set_run(p.add_run(text), kw.pop("size", 9), kw.pop("bold", False),
                kw.pop("italic", False), kw.pop("color", INK),
                kw.pop("spacing", None), kw.pop("caps", False))
    return p


# ------------------------------------------------------------------ оформление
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


def shade(cell, color=LIGHT):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(_el("w:shd", val="clear", color="auto", fill=color))


def margins(cell, top=90, bottom=90, left=140, right=140):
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
        trPr = row._tr.get_or_add_trPr()
        trPr.append(_el("w:cantSplit"))
        for cell, w in zip(row.cells, cms):
            cell.width = Cm(w)


def spacing_zero(table):
    """Убирает интервалы между абзацами внутри ячеек таблиц."""
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p_fmt(p, 0, 0, 1.0, "left")


def rule(container, before=2, after=2):
    p = add_p(container, "", before=before, after=after, line=1.0)
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bdr.append(_el("w:bottom", val="single", sz=6, space=1, color=INK))
    pPr.append(bdr)
    p.paragraph_format.space_before = Pt(before)
    return p


def keep(p):
    pPr = p._p.get_or_add_pPr()
    pPr.append(_el("w:keepLines"))


# ------------------------------------------------------------------ документ
doc = Document()

normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(9)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
normal.paragraph_format.space_after = Pt(0)
normal.paragraph_format.line_spacing = 1.0

sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = Cm(1.4)
sec.bottom_margin = Cm(1.2)
sec.left_margin = Cm(1.5)
sec.right_margin = Cm(1.5)
sec.header_distance = Cm(0.6)
sec.footer_distance = Cm(0.6)

# --- титульная строка
p = add_p(doc, "", after=2)
p = add_p(doc, "МИНИСТЕРСТВО ВНУТРЕННИХ ДЕЛ РОССИЙСКОЙ ФЕДЕРАЦИИ  ·  "
               "БАРНАУЛЬСКИЙ ЮРИДИЧЕСКИЙ ИНСТИТУТ", size=7.5, color=GREY, spacing=0.6)
add_p(doc, "СХЕМА", size=8, spacing=2.4, color=GREY, after=1)
add_p(doc, P.TITLE, size=19, bold=True, spacing=0.3)
add_p(doc, P.TITLE2, size=19, bold=True, spacing=0.3, after=4)
add_p(doc, "пять блоков: пробел в праве · стадии · дефицит нормы · "
           "возбуждение дела · предложение", size=9.5, italic=True, color=GREY, after=5)
rule(doc, 2, 6)

# ------------------------------------------------------------------ полоса стадий
add_p(doc, P.STRIP_CAPTION.upper(), size=8, spacing=1.0, color=GREY, after=3)

n = len(P.STRIP)
cells = 2 * n - 1
t = doc.add_table(rows=1, cols=cells)
no_borders(t)
ws = []
for i in range(cells):
    ws.append(0.42 if i % 2 else (USABLE - 0.42 * (n - 1)) / n)
widths(t, ws)

for i, (name, note, gap) in enumerate(P.STRIP):
    c = t.cell(0, i * 2)
    cell_borders(c, INK, 18 if gap else 8)
    if gap:
        shade(c, LIGHT)
    margins(c, 90, 90, 60, 60)
    c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = c.paragraphs[0]
    p_fmt(p, 0, 0, 1.0, "center")
    set_run(p.add_run(name), 9, True, False, INK)
    p2 = c.add_paragraph()
    p_fmt(p2, 1, 0, 1.0, "center")
    set_run(p2.add_run(note), 7.5, False, True if gap else False, GREY if gap else INK)
    if i < n - 1:
        a = t.cell(0, i * 2 + 1)
        a.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        ap = a.paragraphs[0]
        p_fmt(ap, 0, 0, 1.0, "center")
        set_run(ap.add_run("\u2192"), 10, False, False, INK)

add_p(doc, P.STAGE_NOTE, size=7.4, italic=True, color=GREY, before=4, after=10)

# ------------------------------------------------------------------ пять блоков
grid = doc.add_table(rows=3, cols=2)
no_borders(grid)
widths(grid, [COL, COL])


def render_block(cell, b, span=False):
    margins(cell, 100, 100, 150, 150)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    cell_borders(cell, INK, 10)

    # шапка блока
    p = cell.paragraphs[0]
    p_fmt(p, 0, 0, 1.0, "left")
    set_run(p.add_run("БЛОК %s" % b["num"]), 8.5, True, False, INK, spacing=1.2)
    set_run(p.add_run("   " + b["mark"]), 7.5, False, True, GREY, spacing=1.2)

    p = cell.add_paragraph()
    p_fmt(p, 2, 4, 1.0, "left", keep_next=True)
    set_run(p.add_run(b["title"]), 10.2, True, False, INK)

    for ln in b.get("lines", []):
        pp = cell.add_paragraph()
        p_fmt(pp, 0, 2.2, 1.08, "just", indent=0.3, first_line=-0.3)
        set_run(pp.add_run("— "), 8.6, False, False, INK)
        set_run(pp.add_run(ln), 8.6, False, False, INK)

    for chip in b.get("chips", []):
        pp = cell.add_paragraph()
        p_fmt(pp, 0, 1.6, 1.0, "left", indent=0.45)
        set_run(pp.add_run("·    " + chip), 8.6, False, False, INK)

    if b.get("quote"):
        pp = cell.add_paragraph()
        p_fmt(pp, 1, 3, 1.0, "just", indent=0.4)
        set_run(pp.add_run(b["quote"]), 8.6, False, True, INK)

    if b.get("formula"):
        pp = cell.add_paragraph()
        p_fmt(pp, 4, 1, 1.0, "left", keep_next=bool(b.get("formula_note")))
        set_run(pp.add_run(b["formula"]), 9.6, True, False, INK)

    if b.get("formula_note"):
        pp = cell.add_paragraph()
        p_fmt(pp, 0, 0, 1.0, "left")
        set_run(pp.add_run(b["formula_note"]), 8, False, True, GREY)


render_block(grid.cell(0, 0), P.BLOCKS[0])
render_block(grid.cell(0, 1), P.BLOCKS[1])
render_block(grid.cell(1, 0), P.BLOCKS[2])
render_block(grid.cell(1, 1), P.BLOCKS[3])

last = grid.cell(2, 0).merge(grid.cell(2, 1))
render_block(last, P.BLOCKS[4])

# ------------------------------------------------------------------ вывод
p = add_p(doc, "", before=8, after=0)
pPr = p._p.get_or_add_pPr()
bdr = OxmlElement("w:pBdr")
bdr.append(_el("w:top", val="single", sz=12, space=6, color=INK))
pPr.append(bdr)
add_p(doc, P.FOOT, size=9.5, bold=True, align="just", before=5)

add_p(doc, "Нормативная основа: Конституция РФ (ст. 33) · КоАП РФ (гл. 24, 25, 27, 28–31; "
           "ст. 28.1, 28.1.1, 28.2, 28.5, 28.7–28.9, 26.10) · ФЗ «О полиции» (ст. 12, 13) · "
           "ФЗ № 59-ФЗ (ч. 2 ст. 1, ст. 8, 12) · приказ МВД России от 29.08.2014 № 736 "
           "(п. 5, 40, 58–62) · приказ МВД России от 05.05.2012 № 403 · "
           "постановление КС РФ от 30.03.2021 № 9-П.",
       size=7.2, color=GREY, align="just", before=5, line=1.05)

spacing_zero(grid)
spacing_zero(t)

out = sys.argv[1] if len(sys.argv) > 1 else "Схема_плакат_A4.docx"
doc.save(out)
print("saved:", out)
