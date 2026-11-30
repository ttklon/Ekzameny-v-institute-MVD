# -*- coding: utf-8 -*-
"""Схема на листе A4 (альбомная ориентация). Сборка DOCX.

Оформление по правилам служебной переписки (ГОСТ Р 7.0.97-2016):
шрифт Times New Roman 12 для основного текста, в таблицах 8, кегль без
межбуквенного разрежения, поля 2 / 1 / 1 / 1 см, номера страниц внизу по центру.
Все линии и заливки построены на нативных таблицах Word.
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

FONT = "Times New Roman"
INK = "000000"
GREY = "404040"
LINE = "000000"
GREY_FILL = "D9D9D9"       # «серая зона»

PAGE_W, PAGE_H = 29.7, 21.0
ML, MR, MT, MB = 2.0, 1.0, 1.5, 1.0
USABLE = PAGE_W - ML - MR
GAP = 0.18
N = len(P.COLS)
COLW = (USABLE - GAP * (N - 1)) / N


def _el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn("w:" + k), str(v))
    return e


def set_run(run, size=8, bold=False, italic=False, color=INK):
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
        set_run(p.add_run(text), kw.pop("size", 8), kw.pop("bold", False),
                kw.pop("italic", False), kw.pop("color", INK))
    return p


def cell_borders(cell, sz=6, edges=("top", "left", "bottom", "right"), val="single"):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders")
        tcPr.append(b)
    for e in edges:
        for old in b.findall(qn("w:" + e)):
            b.remove(old)
        b.append(_el("w:" + e, val=val, sz=sz, space=0, color=LINE))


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


def margins(cell, top=50, bottom=50, left=80, right=80):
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


def rule(container, sz=8, before=0, after=0):
    """Горизонтальная линейка средствами абзацной границы."""
    p = add_p(container, "", before=before, after=after)
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bdr.append(_el("w:bottom", val="single", sz=sz, space=1, color=INK))
    pPr.append(bdr)
    return p


# ------------------------------------------------------------------ документ
doc = Document()

normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
normal.paragraph_format.space_after = Pt(0)
normal.paragraph_format.line_spacing = 1.0

sec = doc.sections[0]
sec.orientation = WD_ORIENT.LANDSCAPE
sec.page_width, sec.page_height = Cm(PAGE_W), Cm(PAGE_H)
sec.left_margin, sec.right_margin = Cm(ML), Cm(MR)
sec.top_margin, sec.bottom_margin = Cm(MT), Cm(MB)
sec.header_distance, sec.footer_distance = Cm(0.5), Cm(0.5)

# колонтитул: номер страницы снизу по центру (как в служебных документах)
fp = sec.footer.paragraphs[0]
p_fmt(fp, 0, 0, 1.0, "center")
set_run(fp.add_run("— "), 10, False, False, INK)
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
fp._p.append(fld)
set_run(fp.add_run(" —"), 10, False, False, INK)

# --- шапка
add_p(doc, "МИНИСТЕРСТВО ВНУТРЕННИХ ДЕЛ РОССИЙСКОЙ ФЕДЕРАЦИИ", size=10, bold=True,
      align="center", after=1)
add_p(doc, "Барнаульский юридический институт", size=10, align="center", after=8)
add_p(doc, P.TITLE, size=13, bold=True, align="center", after=2)
add_p(doc, P.SUBTITLE, size=9, italic=True, align="center", after=6)
rule(doc, 12, after=6)

# --- сетка стадий: заголовок + тело
t = doc.add_table(rows=2, cols=2 * N - 1)
no_borders(t)
ws = []
for i in range(2 * N - 1):
    ws.append(GAP if i % 2 else COLW)
widths(t, ws)

for i, c in enumerate(P.COLS):
    cell = t.cell(0, i * 2)
    margins(cell, 40, 40, 60, 60)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    if c["grey"]:
        shade(cell, GREY_FILL)
    cell_borders(cell, 8)
    p = cell.paragraphs[0]
    p_fmt(p, 0, 0, 1.0, "center")
    set_run(p.add_run("%s. %s" % (c["num"], c["name"])), 8.5, True)
    p2 = cell.add_paragraph()
    p_fmt(p2, 1, 0, 1.0, "center")
    set_run(p2.add_run("%s, %s" % (c["kicker"], c["glava"])) if c["grey"]
            else p2.add_run("%s (%s)" % (c["glava"], c["kicker"].replace(" КоАП РФ", ""))),
            7.5, False, True, GREY)
    t.rows[0].height = Cm(0.9)

for i, c in enumerate(P.COLS):
    cell = t.cell(1, i * 2)
    margins(cell, 60, 60, 80, 80)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    cell_borders(cell, 8)
    first = True
    for j, (label, lines) in enumerate(c["blocks"]):
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        first = False
        p_fmt(p, 0 if j == 0 else 5, 1.5, 1.0, "left", keep_next=True)
        set_run(p.add_run(label), 8, True)
        if j:
            pPr = p._p.get_or_add_pPr()
            bdr = OxmlElement("w:pBdr")
            bdr.append(_el("w:top", val="single", sz=4, space=3, color="808080"))
            pPr.append(bdr)
        for ln in lines:
            pp = cell.add_paragraph()
            if isinstance(ln, tuple):          # ветвь развилки
                mark, txt = ln
                p_fmt(pp, 0, 1.5, 1.0, "left", indent=0.7, first_line=-0.5)
                pPr = pp._p.get_or_add_pPr()
                bdr = OxmlElement("w:pBdr")
                bdr.append(_el("w:left", val="single", sz=6, space=5, color=INK))
                pPr.append(bdr)
                set_run(pp.add_run(mark + " "), 8, True)
                set_run(pp.add_run(txt), 8)
            else:
                p_fmt(pp, 0, 1.4, 1.0, "left", indent=0.3, first_line=-0.3)
                set_run(pp.add_run(ln), 8)

# --- примечание к схеме и вывод
rule(doc, 4, before=8, after=4)
add_p(doc, P.LEGEND, size=7.5, italic=True, color=GREY, align="just", after=5)
add_p(doc, P.FOOT, size=9, align="just")

zero_spacing(t)

# --- свойства файла: без следов автора и генератора
cp = doc.core_properties
cp.author = ""
cp.last_modified_by = ""
cp.title = "Схема предварительной проверки информации об административном правонарушении"
cp.subject = "Пять блоков: пробел в праве, стадии производства, этап проверки"
cp.comments = ""
cp.keywords = ""
cp.category = ""
cp.revision = 1
cp.identifier = ""

out = sys.argv[1] if len(sys.argv) > 1 else "Схема_плакат_A4.docx"
doc.save(out)
print("saved:", out)
