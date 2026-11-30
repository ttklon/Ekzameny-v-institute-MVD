# -*- coding: utf-8 -*-
"""
Академическая схема из 5 блоков: DOCX, А4 вертикально, PT Astra Serif.
Чёрно-белая типографика: тонкие линии, таблицы с номерами, примечания под таблицей.
"""
import sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_TAB_ALIGNMENT, WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

import content as C

FONT = "PT Astra Serif"
INK = "000000"
GREY = "595959"
LINE = "808080"
LIGHT = "F2F2F2"

USABLE = 17.0  # 21 - 2 - 2


# ------------------------------------------------------------------ утилиты
def _el(tag, **a):
    e = OxmlElement(tag)
    for k, v in a.items():
        e.set(qn("w:" + k), str(v))
    return e


def set_run(run, size=12, bold=False, italic=False, color=INK, caps=False, spacing=None):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)
    if caps:
        run.font.all_caps = True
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


def keep_lines(p):
    pPr = p._p.get_or_add_pPr()
    for tag in ("w:keepLines", "w:keepNext"):
        e = OxmlElement(tag)
        e.set(qn("w:val"), "1")
        pPr.append(e)


def p_fmt(p, before=0, after=0, line=1.15, align="just", indent=0, first_line=0,
          keep_next=False):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.alignment = {"just": WD_ALIGN_PARAGRAPH.JUSTIFY, "left": WD_ALIGN_PARAGRAPH.LEFT,
                    "center": WD_ALIGN_PARAGRAPH.CENTER,
                    "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    pf.left_indent = Cm(indent)
    pf.first_line_indent = Cm(first_line)
    pf.keep_with_next = keep_next
    return p


def add_p(container, text="", size=12, bold=False, italic=False, color=INK,
          align="just", before=0, after=0, line=1.15, indent=0, first_line=0,
          caps=False, keep_next=False, spacing=None):
    p = container.add_paragraph()
    p_fmt(p, before, after, line, align, indent, first_line, keep_next)
    if text:
        set_run(p.add_run(text), size, bold, italic, color, caps, spacing)
    return p


def cell_borders(cell, color=LINE, sz=4, edges=("top", "left", "bottom", "right")):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders")
        tcPr.append(b)
    for e in edges:
        for old in b.findall(qn("w:" + e)):
            b.remove(old)
        b.append(_el("w:" + e, val="single", sz=sz, space=0, color=color))


def table_borders(table, color=LINE, sz=4, inside=True):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    b = OxmlElement("w:tblBorders")
    for e in ["top", "left", "bottom", "right"] + (["insideH", "insideV"] if inside else []):
        b.append(_el("w:" + e, val="single", sz=sz, space=0, color=color))
    tblPr.append(b)


def no_borders(table):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    b = OxmlElement("w:tblBorders")
    for e in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        b.append(_el("w:" + e, val="none", sz=0, space=0, color="auto"))
    tblPr.append(b)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    tcPr.append(_el("w:shd", val="clear", color="auto", fill=color))


def margins(cell, top=90, bottom=90, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(old)
    m = OxmlElement("w:tcMar")
    for name, v in (("top", top), ("start", left), ("bottom", bottom), ("end", right)):
        m.append(_el("w:" + name, w=v, type="dxa"))
    tcPr.append(m)


def no_split(row):
    row._tr.get_or_add_trPr().append(_el("w:cantSplit"))


def header_row(table):
    trPr = table.rows[0]._tr.get_or_add_trPr()
    trPr.append(_el("w:tblHeader"))


def widths(table, cms):
    table.autofit = False
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(old)
    tblPr.append(_el("w:tblLayout", type="fixed"))
    for row in table.rows:
        for cell, w in zip(row.cells, cms):
            cell.width = Cm(w)


def repeat_caption_keep(p):
    p.paragraph_format.keep_with_next = True
    return p


# ------------------------------------------------------------------ документ
doc = Document()

# базовый стиль
normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
normal.paragraph_format.space_after = Pt(0)
normal.paragraph_format.line_spacing = 1.15

sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = Cm(2)
sec.bottom_margin = Cm(2)
sec.left_margin = Cm(2)
sec.right_margin = Cm(2)
sec.header_distance = Cm(1.0)
sec.footer_distance = Cm(1.0)

# колонтитул: название работы (в одну строку, с правым табулятором и линейкой)
sec.different_first_page_header_footer = True

hp = sec.header.paragraphs[0]
p_fmt(hp, 0, 0, 1.0, "left")
hp.paragraph_format.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT)
set_run(hp.add_run("Предварительная проверка информации об административном "
                   "правонарушении\tСхема из пяти блоков"), 8, False, False, GREY)
pPr = hp._p.get_or_add_pPr()
bdr = OxmlElement("w:pBdr")
bdr.append(_el("w:bottom", val="single", sz=4, space=4, color="808080"))
pPr.append(bdr)

fp = sec.footer.paragraphs[0]
p_fmt(fp, 0, 0, 1.0, "center")
set_run(fp.add_run("— "), 9, False, False, GREY)
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
fp._p.append(fld)
set_run(fp.add_run(" —"), 9, False, False, GREY)

# первая страница (титул): без верхнего колонтитула, номер страницы внизу
ffp = sec.first_page_footer.paragraphs[0]
p_fmt(ffp, 0, 0, 1.0, "center")
set_run(ffp.add_run("— "), 9, False, False, GREY)
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
ffp._p.append(fld)
set_run(ffp.add_run(" —"), 9, False, False, GREY)


_bm = [0]


def bookmark(paragraph, name):
    """Ставит закладку на абзац (для поля PAGEREF)."""
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(100 + _bm[0]))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(100 + _bm[0]))
    _bm[0] += 1
    paragraph._p.insert(0, start)
    paragraph._p.append(end)


def page_ref(paragraph, name, fallback):
    """Вставляет поле PAGEREF: в Word номер страницы обновится сам."""
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), " PAGEREF %s \\h " % name)
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rf = OxmlElement("w:rFonts")
    for a in ("ascii", "hAnsi", "cs", "eastAsia"):
        rf.set(qn("w:" + a), FONT)
    rPr.append(rf)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "22")
    rPr.append(sz)
    r.append(rPr)
    t = OxmlElement("w:t")
    t.text = fallback
    r.append(t)
    fld.append(r)
    paragraph._p.append(fld)


def tbl_caption(text):
    p = add_p(doc, text, size=11, italic=False, align="left", before=8, after=3,
              line=1.0, keep_next=True)
    return p


def tbl_note(text):
    if text:
        add_p(doc, text, size=9.5, italic=True, color=GREY, align="just", before=3,
              after=8, line=1.0, first_line=0)


def render_table(spec):
    tbl_caption(spec["caption"])
    w = spec["widths"]
    rows = spec["rows"]
    ncols = len(w)
    t = doc.add_table(rows=len(rows) + 1, cols=ncols)
    table_borders(t, LINE, 4)
    widths(t, w)
    header_row(t)
    # шапка
    for j, htxt in enumerate(spec["header"]):
        c = t.cell(0, j)
        shade(c, LIGHT)
        margins(c, 70, 70, 100, 100)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = c.paragraphs[0]
        p_fmt(p, 0, 0, 1.0, "left")
        if htxt:
            set_run(p.add_run(htxt), 9.5, True, False, INK)
    for i, row in enumerate(rows, 1):
        no_split(t.rows[i])
        for j, val in enumerate(row):
            c = t.cell(i, j)
            margins(c, 60, 60, 100, 100)
            c.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            p = c.paragraphs[0]
            centered = spec["widths"][j] <= 2.2
            p_fmt(p, 0, 0, 1.05, "center" if centered else "left")
            set_run(p.add_run(val), 10, j == 0 and len(val) < 40, False, INK)
    tbl_note(spec.get("note", ""))


def render_figure(spec):
    tbl_caption(spec["caption"])
    boxes = spec["boxes"]
    n = len(boxes)
    # [box][arrow][box][arrow]...
    cols = n * 2 - 1
    t = doc.add_table(rows=1, cols=cols)
    no_borders(t)
    ws = []
    for i in range(cols):
        ws.append(0.7 if i % 2 else (USABLE - 0.7 * (n - 1)) / n)
    widths(t, ws)
    for i, txt in enumerate(boxes):
        c = t.cell(0, i * 2)
        cell_borders(c, INK, 6)
        margins(c, 60, 60, 40, 40)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = c.paragraphs[0]
        p_fmt(p, 0, 0, 1.0, "center")
        lines = txt.split("\n")
        set_run(p.add_run(lines[0]), 9, True, False, INK)
        for ln in lines[1:]:
            p2 = c.add_paragraph()
            p_fmt(p2, 0, 0, 1.0, "center")
            set_run(p2.add_run(ln), 9, False, False, INK)
        if i < n - 1:
            a = t.cell(0, i * 2 + 1)
            margins(a, 0, 0, 0, 0)
            a.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = a.paragraphs[0]
            p_fmt(p, 0, 0, 1.0, "center")
            set_run(p.add_run("\u2192"), 11, False, False, INK)
    no_split(t.rows[0])
    tbl_note("Переходами служат: 1 — составление протокола; 2 — передача материалов "
             "(ч. 1 ст. 28.8 КоАП РФ); 3 — вынесение постановления; "
             "4 — вступление в законную силу (ст. 31.1 КоАП РФ).")


# ------------------------------------------------------------------ титул
p = add_p(doc, "", align="center", before=0, after=0)
add_p(doc, "МИНИСТЕРСТВО ВНУТРЕННИХ ДЕЛ РОССИЙСКОЙ ФЕДЕРАЦИИ", size=11,
      align="center", before=0, after=2, line=1.0, bold=True)
add_p(doc, "Барнаульский юридический институт МВД России", size=11, align="center",
      after=0, line=1.0)
add_p(doc, "", after=0)
for _ in range(3):
    add_p(doc, "", after=0, line=1.0)
add_p(doc, "СХЕМА-ВИЗУАЛИЗАЦИЯ", size=13, align="center", after=10, line=1.0,
      bold=True, spacing=1.2)
add_p(doc, "ПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА ИНФОРМАЦИИ", size=19, align="center", after=0,
      line=1.15, bold=True)
add_p(doc, "ОБ АДМИНИСТРАТИВНОМ ПРАВОНАРУШЕНИИ", size=19, align="center", after=0,
      line=1.15, bold=True)
add_p(doc, "пять блоков: пробел в праве, стадии, этап проверки,", size=12,
      align="center", before=14, after=0, italic=True)
add_p(doc, "возбуждение дела и предложения по совершенствованию законодательства",
      size=12, align="center", after=0, italic=True)
for _ in range(4):
    add_p(doc, "", after=0, line=1.0)
add_p(doc, "к научно-исследовательской работе", size=11, align="center", after=4)
add_p(doc, "«Правовое регулирование и практика проведения предварительной проверки "
           "информации об административном правонарушении: проблемы и пути их решения»",
      size=11, align="center", after=0, italic=True, indent=2.5, line=1.15)
for _ in range(5):
    add_p(doc, "", after=0, line=1.0)
add_p(doc, "Всероссийский конкурс научно-исследовательских работ «Закон и правопорядок»",
      size=10, align="center", after=0, color=GREY)
add_p(doc, "Тематический раздел: повышение эффективности административной деятельности "
           "органов внутренних дел Российской Федерации по обеспечению общественного "
           "порядка и общественной безопасности", size=10, align="center", after=0,
      color=GREY, indent=2.0)
for _ in range(4):
    add_p(doc, "", after=0, line=1.0)
add_p(doc, "2026", size=12, align="center", after=0, bold=True)

doc.add_page_break()

# ------------------------------------------------------------------ содержание
add_p(doc, "СОДЕРЖАНИЕ", size=13, align="center", after=10, bold=True, line=1.0)

TOC = [
    ("Перечень сокращений", "3"),
    ("Блок 1. «Серая зона»: неурегулированный этап проверки", "3"),
    ("     1.1. Существо пробела", "3"),
    ("     1.2. Способы восполнения пробела, сложившиеся на практике", "4"),
    ("     1.3. Правонарушения, выявляемые до и после возбуждения дела", "5"),
    ("     1.4. Процессуальные средства и меры принуждения на этапе проверки", "5"),
    ("Блок 2. Стадии производства и моменты перехода", "6"),
    ("Блок 3. Этап предварительной проверки: потребность, отсутствие нормы, "
     "границы аналогий", "7"),
    ("     3.1. Что требуется и что обеспечено нормой", "7"),
    ("     3.2. Шесть отсутствующих элементов", "8"),
    ("     3.3. Почему аналогии не заменяют этап", "8"),
    ("Блок 4. Глава 28 КоАП РФ: возбуждение дела", "9"),
    ("Блок 5. Решение: обособление предварительной проверки", "10"),
    ("Нормативные правовые акты и судебная практика", "12"),
]
BMAP = ["_Ref%d" % (i + 1) for i in range(len(TOC))]

t = doc.add_table(rows=len(TOC), cols=2)
no_borders(t)
widths(t, [15.4, 1.6])
for i, (name, page) in enumerate(TOC):
    c0, c1 = t.cell(i, 0), t.cell(i, 1)
    margins(c0, 20, 20, 0, 0)
    margins(c1, 20, 20, 0, 0)
    p = c0.paragraphs[0]
    p_fmt(p, 0, 0, 1.05, "left")
    set_run(p.add_run(name.strip()), 11, not name.startswith("     "), False, INK)
    p = c1.paragraphs[0]
    p_fmt(p, 0, 0, 1.05, "right")
    page_ref(p, BMAP[i], page)

doc.add_page_break()

# ------------------------------------------------------------------ содержание
_heads = []

for block in C.DOC:
    kind = block[0]

    if kind == "h":
        if block[1].startswith("НОРМАТИВНЫЕ"):
            doc.add_page_break()
        _p = add_p(doc, block[1], size=12.5, bold=True, align="left", before=14, after=8,
                   line=1.0, keep_next=True)
        _heads.append(_p)

    elif kind == "h2":
        _p = add_p(doc, block[1], size=12, bold=True, align="left", before=10, after=4,
                   line=1.0, keep_next=True)
        _heads.append(_p)

    elif kind == "p":
        add_p(doc, block[1], size=12, align="just", after=6, line=1.15,
              first_line=1.25)

    elif kind == "table":
        render_table(block[1])

    elif kind == "fig":
        render_figure(block[1])

    elif kind == "quote":
        t_ = doc.add_table(rows=1, cols=1)
        no_borders(t_)
        widths(t_, [USABLE])
        c = t_.cell(0, 0)
        # левая вертикальная линия
        tcPr = c._tc.get_or_add_tcPr()
        b = OxmlElement("w:tcBorders")
        b.append(_el("w:left", val="single", sz=12, space=0, color=INK))
        tcPr.append(b)
        margins(c, 60, 60, 200, 0)
        p = c.paragraphs[0]
        p_fmt(p, 0, 0, 1.15, "just")
        set_run(p.add_run(block[1]), 12, False, True, INK)
        add_p(doc, "", after=4, line=1.0)

    elif kind == "abbr":
        t_ = doc.add_table(rows=len(block[1]), cols=2)
        no_borders(t_)
        widths(t_, [3.2, 13.8])
        for i, (a, b) in enumerate(block[1]):
            c0, c1 = t_.cell(i, 0), t_.cell(i, 1)
            margins(c0, 20, 20, 0, 100)
            margins(c1, 20, 20, 0, 0)
            p = c0.paragraphs[0]
            p_fmt(p, 0, 0, 1.1, "left")
            set_run(p.add_run(a), 11.5, True, False, INK)
            p = c1.paragraphs[0]
            p_fmt(p, 0, 0, 1.1, "left")
            set_run(p.add_run("— " + b), 11.5, False, False, INK)

    elif kind == "refs":
        for i, ref in enumerate(block[1], 1):
            p = add_p(doc, "", after=4, line=1.1, align="left", indent=0.7,
                      first_line=-0.7)
            set_run(p.add_run("%d. " % i), 11, False, False, INK)
            set_run(p.add_run(ref), 11, False, False, INK)

for _name, _par in zip(BMAP, _heads):
    bookmark(_par, _name)

# Word обновит поля PAGEREF при открытии
_settings = doc.settings.element
_upd = OxmlElement("w:updateFields")
_upd.set(qn("w:val"), "true")
_settings.append(_upd)

out = sys.argv[1] if len(sys.argv) > 1 else "schema/Схема_5_блоков_PT_Astra_Serif.docx"
doc.save(out)
print("saved:", out)
