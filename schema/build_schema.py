# -*- coding: utf-8 -*-
"""
Схема из 5 блоков к НИР «Правовое регулирование и практика проведения
предварительной проверки информации об административном правонарушении».

Все элементы — НАТИВНЫЕ таблицы Word (заливка, рамки, колонтитулы).
Любая надпись правится в Word как обычный текст.
"""
import sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# --------------------------------------------------------------------------
# ПАЛИТРА
# --------------------------------------------------------------------------
INK, MUTED = "1F2A37", "5A6672"
SLATE, SLATE_D = "33414F", "222C37"
GREY_BG, GREY_BG2, GREY_L = "D9D9D9", "C9C9C9", "F2F2F2"
RED, RED_L, RED_BG = "A61C1C", "FBE7E7", "EFD5D5"
GOLD, GOLD_L = "94710A", "FFF2CC"
GREEN, GREEN_L = "3F6B27", "E2EFDA"
ORANGE, ORANGE_L = "B5540F", "FCE4D6"
PURPLE, PURPLE_L = "5B2A86", "E9DFF5"
BLUE, BLUE_L = "1F4E79", "DEEAF6"
BROWN, BROWN_L = "6E4B12", "FCF3E2"
WHITE = "FFFFFF"
FONT = "Times New Roman"


# --------------------------------------------------------------------------
# OOXML-ХЕЛПЕРЫ
# --------------------------------------------------------------------------
def _el(tag, **a):
    e = OxmlElement(tag)
    for k, v in a.items():
        e.set(qn("w:" + k), str(v))
    return e


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    tcPr.append(_el("w:shd", val="clear", color="auto", fill=color))


def margins(cell, top=70, bottom=70, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(old)
    m = OxmlElement("w:tcMar")
    for name, v in (("top", top), ("start", left), ("bottom", bottom), ("end", right)):
        m.append(_el("w:" + name, w=v, type="dxa"))
    tcPr.append(m)


def valign(cell, v="center"):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:vAlign")):
        tcPr.remove(old)
    tcPr.append(_el("w:vAlign", val=v))


def borders(cell, edges, color="7F7F7F", sz=8):
    tcPr = cell._tc.get_or_add_tcPr()
    tcB = tcPr.find(qn("w:tcBorders"))
    if tcB is None:
        tcB = OxmlElement("w:tcBorders")
        tcPr.append(tcB)
    for e in edges:
        for old in tcB.findall(qn("w:" + e)):
            tcB.remove(old)
        tcB.append(_el("w:" + e, val="single", sz=sz, space=0, color=color))


def table_borders(table, color="8EA0B0", sz=8, inside=True):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    b = OxmlElement("w:tblBorders")
    edges = ["top", "left", "bottom", "right"] + (["insideH", "insideV"] if inside else [])
    for e in edges:
        b.append(_el("w:" + e, val="single", sz=sz, space=0, color=color))
    tblPr.append(b)


def free_table(table):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    b = OxmlElement("w:tblBorders")
    for e in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        b.append(_el("w:" + e, val="none", sz=0, space=0, color="auto"))
    tblPr.append(b)


def fixed(table):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(old)
    tblPr.append(_el("w:tblLayout", type="fixed"))


def no_split(row):
    row._tr.get_or_add_trPr().append(_el("w:cantSplit"))


def row_h(row, cm, exact=False):
    trPr = row._tr.get_or_add_trPr()
    for old in trPr.findall(qn("w:trHeight")):
        trPr.remove(old)
    trPr.append(_el("w:trHeight", val=int(cm * 567), hRule="exact" if exact else "atLeast"))


def widths(table, cm_list):
    table.autofit = False
    fixed(table)
    for row in table.rows:
        for cell, w in zip(row.cells, cm_list):
            cell.width = Cm(w)


def merge(table, r1, c1, r2, c2):
    return table.cell(r1, c1).merge(table.cell(r2, c2))


# --------------------------------------------------------------------------
# ТЕКСТ
# --------------------------------------------------------------------------
def _style_run(r, size, bold, color, italic, caps):
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.name = FONT
    r.font.color.rgb = RGBColor.from_string(color)
    if caps:
        r.font.all_caps = True
    rPr = r._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.append(rf)
    for a in ("ascii", "hAnsi", "cs", "eastAsia"):
        rf.set(qn("w:" + a), FONT)


def _new_p(cell, first, before, after, line, align):
    if first and len(cell.paragraphs) == 1 and not cell.paragraphs[0].text:
        p = cell.paragraphs[0]
    else:
        p = cell.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER,
                    "right": WD_ALIGN_PARAGRAPH.RIGHT, "just": WD_ALIGN_PARAGRAPH.JUSTIFY}[align]
    return p


def para(cell, text="", size=9, bold=False, color=INK, align="left", before=0,
         after=0, italic=False, first=False, line=1.0, caps=False):
    p = _new_p(cell, first, before, after, line, align)
    if text:
        _style_run(p.add_run(text), size, bold, color, italic, caps)
    return p


def rich(cell, parts, size=9, align="left", before=0, after=0, first=False,
         line=1.0, color=INK, caps=False):
    p = _new_p(cell, first, before, after, line, align)
    for item in parts:
        text, bold = item[0], item[1]
        col = item[2] if len(item) > 2 and item[2] else color
        it = item[3] if len(item) > 3 else False
        _style_run(p.add_run(text), size, bold, col, it, caps)
    return p


def clear(cell):
    for p in list(cell.paragraphs)[1:]:
        p._element.getparent().remove(p._element)
    cell.paragraphs[0].text = ""


def header_band(cell, text, fill, color=WHITE, size=8.2, align="left"):
    shade(cell, fill)
    margins(cell, 60, 60, 120, 110)
    clear(cell)
    para(cell, text, size=size, bold=True, color=color, first=True, caps=True, align=align)


def item(cell, lead, body, size=8.2, mark="—", mark_color=None, first=False,
         after=3, lead_color=INK):
    rich(cell, [(mark + " ", True, mark_color or lead_color), (lead + ". ", True, lead_color),
                (body, False, INK)], size=size, align="just", after=after,
         first=first, line=1.05)


# --------------------------------------------------------------------------
# ДОКУМЕНТ
# --------------------------------------------------------------------------
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(1.25)
sec.left_margin = sec.right_margin = Cm(1.4)
sec.header_distance = Cm(0.6)
sec.footer_distance = Cm(0.6)

st = doc.styles["Normal"]
st.font.name = FONT
st.font.size = Pt(10)
st.paragraph_format.space_after = Pt(0)
st.paragraph_format.line_spacing = 1.0
USABLE = 18.2

# --- колонтитулы -----------------------------------------------------------
hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = hp.add_run("Предварительная проверка информации об административном правонарушении · схема из 5 блоков")
_style_run(r, 7.2, False, MUTED, False, False)

fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("— ")
_style_run(r, 7.5, False, MUTED, False, False)
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
fp._p.append(fld)
r = fp.add_run(" —")
_style_run(r, 7.5, False, MUTED, False, False)


def gap(h=0.18):
    t = doc.add_table(rows=1, cols=1)
    free_table(t)
    widths(t, [USABLE])
    row_h(t.rows[0], h, exact=True)
    margins(t.cell(0, 0), 0, 0, 0, 0)
    return t


def block_title(num, title, tail, tint, dark):
    t = doc.add_table(rows=1, cols=2)
    table_borders(t, dark, 6)
    widths(t, [1.8, USABLE - 1.8])
    c0, c1 = t.cell(0, 0), t.cell(0, 1)
    shade(c0, dark); shade(c1, tint)
    margins(c0, 100, 100, 60, 60); margins(c1, 110, 110, 170, 140)
    valign(c0); valign(c1)
    clear(c0); clear(c1)
    para(c0, "БЛОК", size=7, bold=True, color=WHITE, align="center", first=True, caps=True)
    para(c0, str(num), size=28, bold=True, color=WHITE, align="center", line=0.9)
    para(c1, title, size=12, bold=True, color=INK, first=True)
    para(c1, tail, size=8.6, bold=True, color=dark, before=3)
    no_split(t.rows[0])


# =========================================================================
# ТИТУЛ
# =========================================================================
t = doc.add_table(rows=1, cols=1)
table_borders(t, SLATE, 12)
widths(t, [USABLE])
c = t.cell(0, 0)
shade(c, "F7F9FB")
margins(c, 300, 300, 300, 300)
clear(c)
para(c, "Схема-визуализация к научно-исследовательской работе", size=8.5, bold=True,
     color=MUTED, align="center", first=True, caps=True)
para(c, "ПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА ИНФОРМАЦИИ", size=18, bold=True, color=INK,
     align="center", before=8)
para(c, "ОБ АДМИНИСТРАТИВНОМ ПРАВОНАРУШЕНИИ", size=18, bold=True, color=INK, align="center")
para(c, "правовой вакуум · пять блоков · точки перехода между стадиями", size=9.5,
     color=MUTED, align="center", before=8, italic=True)
para(c, "Конкурс «Закон и правопорядок» · тематический раздел: повышение эффективности "
        "административной деятельности ОВД", size=8, color=MUTED, align="center", before=8)
no_split(t.rows[0])
gap(0.22)

# лента-навигатор
t = doc.add_table(rows=1, cols=9)
free_table(t)
widths(t, [3.55, 0.62, 3.55, 0.62, 3.55, 0.62, 3.55, 0.62, 1.2])
nav = [("1", "СЕРАЯ ЗОНА", "пробел в праве"), None,
       ("2", "ЧЕТЫРЕ СТАДИИ", "гл. 28–31 КоАП РФ"), None,
       ("3", "ЭТАП ПРОВЕРКИ", "чего нет в гл. 28"), None,
       ("4", "ВОЗБУЖДЕНИЕ", "гл. 28 КоАП РФ"), None,
       ("5", "РЕШЕНИЕ", "ч. 3.1.1 ст. 28.1")]
for i, m in enumerate(nav):
    cc = t.cell(0, i)
    margins(cc, 50, 50, 50, 50)
    clear(cc)
    if m is None:
        para(cc, "▸", size=12, bold=True, color="AEBBC7", align="center", first=True)
    else:
        num, name, sub = m
        para(cc, num, size=14, bold=True, color=BLUE, align="center", first=True, line=0.9)
        para(cc, name, size=7, bold=True, color=INK, align="center")
        para(cc, sub, size=6.6, color=MUTED, align="center")
no_split(t.rows[0])
gap(0.18)

# легенда
t = doc.add_table(rows=2, cols=7)
free_table(t)
widths(t, [2.6] * 7)
leg = [("СЕРАЯ ЗОНА", "пробел", GREY_BG2), ("ПРОБЛЕМА", "риск, нарушение", RED),
       ("ГЛ. 28", "возбуждение", GOLD), ("ГЛ. 29", "рассмотрение", GREEN),
       ("ГЛ. 30", "пересмотр", ORANGE), ("ГЛ. 31", "исполнение", PURPLE),
       ("РЕШЕНИЕ", "предложение", BLUE)]
for i, (h, s, col) in enumerate(leg):
    cc = t.cell(0, i)
    shade(cc, col)
    margins(cc, 40, 40, 40, 40)
    clear(cc)
    para(cc, h, size=6.8, bold=True, color=WHITE if col != GREY_BG2 else INK,
         align="center", first=True)
    cc2 = t.cell(1, i)
    margins(cc2, 30, 30, 30, 30)
    clear(cc2)
    para(cc2, s, size=6.4, color=MUTED, align="center", first=True, italic=True)
for r_ in t.rows:
    no_split(r_)

gap(0.14)
# цепочка проблемы
t = doc.add_table(rows=1, cols=9)
free_table(t)
widths(t, [3.5, 0.55, 3.5, 0.55, 3.5, 0.55, 3.5, 0.55, 2.0])
chain = [("сообщение поступило", "КУСП, приказ № 736", SLATE),
         ("проверка идёт", "фактически, ежедневно", SLATE),
         ("нормы нет", "гл. 28 КоАП РФ молчит", RED),
         ("чужие инструменты", "59-ФЗ · ст. 144–145 УПК РФ", BROWN),
         ("серая зона", "усмотрение и риск", RED)]
for i, m in enumerate(chain):
    cc = t.cell(0, i * 2)
    shade(cc, m[2])
    margins(cc, 70, 70, 70, 70)
    valign(cc, "center")
    clear(cc)
    para(cc, m[0], size=8.0, bold=True, color=WHITE, align="center", first=True)
    para(cc, m[1], size=6.8, color="E7ECF1", align="center", before=2)
    if i < 4:
        ac = t.cell(0, i * 2 + 1)
        margins(ac, 0, 0, 0, 0)
        clear(ac)
        para(ac, "→", size=13, bold=True, color="8FA0B0", align="center", first=True)
no_split(t.rows[0])

gap(0.12)
# статистика
t = doc.add_table(rows=1, cols=4)
table_borders(t, "C9D2DA", 6)
widths(t, [3.5, 3.5, 3.5, 7.7])
stat = [("5,89 млн", "дел об АП поступило в суды за 2025 год"),
        ("298 930", "уголовных дел поступило в суды общей юрисдикции"),
        ("в 19 раз", "административная юрисдикция «перевешивает» уголовную")]
for i, (num, txt) in enumerate(stat):
    cc = t.cell(0, i)
    shade(cc, "F7F9FB")
    margins(cc, 70, 70, 70, 70)
    valign(cc, "center")
    clear(cc)
    para(cc, num, size=15, bold=True, color=BLUE, align="center", first=True, line=1.0)
    para(cc, txt, size=6.9, color=MUTED, align="center", before=2, line=1.05)
cc = t.cell(0, 3)
shade(cc, "FFF8EE")
margins(cc, 70, 70, 95, 90)
valign(cc, "center")
clear(cc)
para(cc, "Данные Судебного департамента при Верховном Суде РФ за 2025 год. Массовость "
        "административной юрисдикции делает любой пробел на её «входе» системной проблемой, "
        "а не единичной ошибкой правоприменителя.", size=7.2, align="just", first=True,
     line=1.08)
no_split(t.rows[0])

gap(0.18)
t = doc.add_table(rows=4, cols=4)
table_borders(t, "C9D2DA", 6)
widths(t, [2.0, 7.1, 2.0, 7.1])
pas = [("ОБЪЕКТ", "отношения при проверке информации об административных правонарушениях "
        "и аналогичные отношения в досудебном производстве", SLATE),
       ("ПРЕДМЕТ", "нормы КоАП РФ, УПК РФ и ведомственных актов, практика применения и "
        "доктринальные подходы", SLATE),
       ("ЦЕЛЬ", "выявить пробелы правового регулирования предварительной проверки и "
        "разработать предложения по их устранению", BLUE),
       ("НОВИЗНА", "обособление предварительной проверки в структуре стадии возбуждения "
        "дела и проект ч. 3.1.1 ст. 28.1 КоАП РФ", BLUE)]
for i, (h, b, col) in enumerate(pas):
    r, cc_i = divmod(i, 2)
    c = t.cell(r, cc_i * 2)
    shade(c, col); margins(c, 55, 55, 85, 85); clear(c)
    para(c, h, size=6.8, bold=True, color=WHITE, first=True, caps=True)
    c = t.cell(r, cc_i * 2 + 1)
    shade(c, "FBFCFD"); margins(c, 55, 55, 85, 85); valign(c, "center"); clear(c)
    para(c, b, size=7.4, align="just", first=True, line=1.05)
for r_ in t.rows:
    no_split(r_)

gap(0.12)
t = doc.add_table(rows=6, cols=3)
table_borders(t, "C9D2DA", 6)
widths(t, [1.2, 12.0, 5.0])
c = merge(t, 0, 0, 0, 2)
c = t.cell(0, 0)
shade(c, SLATE)
margins(c, 50, 50, 110, 110)
clear(c)
para(c, "СОСТАВ СХЕМЫ", size=7.6, bold=True, color=WHITE, first=True, caps=True)
comp_rows = [
    ("1", "Серая зона: пробел · правонарушения до и после возбуждения · меры принуждения", "с. 2–3", GREY_BG2),
    ("2", "Четыре стадии производства и точки перехода между ними", "с. 4", SLATE),
    ("3", "Этап предварительной проверки в гл. 28 КоАП РФ", "с. 5", RED),
    ("4", "Глава 28 КоАП РФ: поводы и моменты возбуждения дела", "с. 6", GOLD),
    ("5", "Решение: обособление этапа — ч. 3.1.1 ст. 28.1 КоАП РФ", "с. 7", BLUE),
]
for i, (num, txt, page, col) in enumerate(comp_rows, 1):
    c0 = t.cell(i, 0)
    shade(c0, col); margins(c0, 45, 45, 40, 40); valign(c0, "center"); clear(c0)
    para(c0, num, size=9, bold=True, color=WHITE if col != GREY_BG2 else INK,
         align="center", first=True)
    c1 = t.cell(i, 1)
    shade(c1, WHITE); margins(c1, 45, 45, 95, 90); valign(c1, "center"); clear(c1)
    para(c1, txt, size=7.8, first=True)
    c2 = t.cell(i, 2)
    shade(c2, "FBFCFD"); margins(c2, 45, 45, 80, 80); valign(c2, "center"); clear(c2)
    para(c2, page, size=7.2, color=MUTED, align="center", first=True, italic=True)
for r_ in t.rows:
    no_split(r_)

gap(0.12)
t = doc.add_table(rows=1, cols=1)
table_borders(t, RED, 8)
widths(t, [USABLE])
c = t.cell(0, 0)
shade(c, RED_L); margins(c, 90, 90, 130, 130); clear(c)
para(c, "КАК ЧИТАТЬ СХЕМУ", size=7, bold=True, color=RED, first=True, caps=True)
rich(c, [("Блок 1 — «серая зона» и её состав (проблемы, правонарушения на проверке, меры "
          "принуждения). ", False, INK),
         ("Блок 2 — четыре стадии и точки перехода между ними. ", False, INK),
         ("Блок 3 — этап проверки: что требуется, чего нет, почему его не заменяют УПК РФ "
          "и 59-ФЗ. ", False, INK),
         ("Блок 4 — гл. 28 КоАП РФ: поводы и семь моментов возбуждения. ", False, INK),
         ("Блок 5 — авторская модель решения.", True, INK)],
     size=8.0, align="just", before=3, line=1.1)

# =========================================================================
# БЛОК 1
# =========================================================================
doc.add_page_break()
block_title(1, "СЕРАЯ ЗОНА: ПРОВЕРКА СООБЩЕНИЯ ОБ АП",
            "этап, которого нет в законе, но который есть в ежедневной практике", GREY_BG, SLATE)
gap(0.1)

t = doc.add_table(rows=1, cols=1)
table_borders(t, RED, 12)
widths(t, [USABLE])
c = t.cell(0, 0)
shade(c, GREY_BG2)
margins(c, 120, 120, 170, 170)
clear(c)
rich(c, [("ПРОБЕЛ.  ", True, RED),
         ("КоАП РФ не предусматривает самостоятельного этапа предварительной проверки "
          "информации об административном правонарушении. Глава 28 открывается не процедурой, "
          "а «моментом» (ч. 4 ст. 28.1), поэтому всё, что сотрудник делает до него, "
          "законодательно не оформлено. ", False, INK),
         ("В УПК РФ аналог есть — ст. 144–145. В КоАП РФ аналога нет.", True, INK)],
     size=9.2, align="just", first=True, line=1.1)
no_split(t.rows[0])
gap(0.1)

# три колонки
t = doc.add_table(rows=2, cols=3)
table_borders(t, "9AA7B4", 6)
widths(t, [6.6, 5.6, 6.0])
for i, (txt, fill) in enumerate([("ЧТО ИМЕННО НЕ УРЕГУЛИРОВАНО", SLATE),
                                 ("ЧЕМ ПРОБЕЛ ПЫТАЮТСЯ ЗАКРЫТЬ", RED),
                                 ("ПОСЛЕДСТВИЯ ДЛЯ ПРАВОПРИМЕНИТЕЛЯ", BROWN)]):
    cc = t.rows[0].cells[i]
    shade(cc, fill)
    margins(cc, 60, 60, 110, 110)
    clear(cc)
    para(cc, txt, size=8, bold=True, color=WHITE, align="center", first=True)
no_split(t.rows[0])

c = t.cell(1, 0)
shade(c, GREY_L); margins(c, 100, 100, 110, 110); clear(c)
col1 = [
    ("Процессуальный статус", "у заявителя, очевидца и лица, в отношении которого ведётся "
     "проверка, нет ни прав, ни обязанностей: гл. 25 КоАП РФ включается только «в производстве по делу»."),
    ("Круг субъектов", "ч. 2 ст. 28.1 говорит о «рассмотрении» сообщений лицами из ст. 28.3, "
     "но не о проведении проверочных действий и не о компетенции внутри органа."),
    ("Перечень действий", "в КоАП РФ не закреплены ни опрос, ни истребование документов, "
     "ни осмотр: они опираются на ст. 13 ФЗ «О полиции», а не на процессуальный закон."),
    ("Срок", "подменён ч. 3 ст. 8 и ст. 12 ФЗ № 59-ФЗ (30 суток) и не согласован со ст. 28.5 "
     "и давностью ст. 4.5 КоАП РФ."),
    ("Процессуальная форма", "нет определения о начале проверки и требований к фиксации "
     "результатов; объяснения остаются «вне» ст. 26.2, 26.11 КоАП РФ."),
    ("Судьба вещей и документов", "при отказе в возбуждении дела (п. 2 ч. 1 ст. 24.5) изъятое "
     "юридически «подвешено»."),
    ("Разграничение с УПК РФ", "один и тот же термин «проверка» означает и ст. 144–145 УПК РФ, "
     "и административную проверку — понятия смешиваются."),
]
for i, (h, b) in enumerate(col1, 1):
    item(c, h, b, mark="%d." % i, mark_color=RED, first=(i == 1))

c = t.cell(1, 1)
shade(c, RED_L); margins(c, 100, 100, 110, 110); clear(c)
col2 = [
    ("ФЗ от 02.05.2006 № 59-ФЗ", "ст. 8, 12: «обращение» и 30-суточный срок; ни процессуальных "
     "действий, ни принуждения не даёт. Ч. 2 ст. 1 прямо исключает отношения, урегулированные "
     "иными федеральными законами."),
    ("Приказ МВД России № 736", "п. 5, 40, 58, 59, 62: «разрешение» сообщения, отсылка к КоАП РФ "
     "и 59-ФЗ; полномочий не добавляет — только распределяет поручения."),
    ("Ст. 144–145 УПК РФ", "«обход»: по ст. 7.17 КоАП РФ усматриваются признаки ст. 167 УК РФ, "
     "проводится доследственная проверка, выносится отказ в возбуждении уголовного дела — "
     "и только затем рапорт по КоАП РФ."),
    ("Ст. 28.7 КоАП РФ", "административное расследование: только после возбуждения и лишь по "
     "перечню составов ч. 1 — универсальной заменой не является."),
    ("Ч. 3.1, 3.2 ст. 28.1", "проверка есть, но только по делам о несоблюдении обязательных "
     "требований в рамках ФЗ № 248-ФЗ и № 294-ФЗ."),
    ("Локальные акты ведомств", "ЦИК России (протокол от 27.09.2006 № 187-4-4), ФАС России "
     "(приказ от 19.07.2019 № 980/19) — фрагментарно, без процессуальной формы."),
]
for i, (h, b) in enumerate(col2, 1):
    rich(c, [("%d. " % i, True, RED), (h, True, RED), (" — ", False, INK), (b, False, INK)],
         size=8.1, align="just", after=3, first=(i == 1), line=1.05)

c = t.cell(1, 2)
shade(c, "FFF8EE"); margins(c, 100, 100, 110, 110); clear(c)
col3 = [
    "Нарушение принципа законности (ст. 1.6 КоАП РФ) уже на входе в производство.",
    "Доказательства добываются «вне формы» — допустимость уязвима (ст. 26.2, 26.11 КоАП РФ).",
    "Разнобой практики: ГИБДД работает с базами ЦАФАП, ИАЗ — с запросами, УУП — с опросом.",
    "Риск утраты сроков давности (ст. 4.5 КоАП РФ) и волокита при 30-суточном сроке.",
    "Широкое административное усмотрение — коррупциогенный фактор.",
    "Жалоба «мимо» КоАП РФ: по гл. 30 обжаловать нечего, пока нет процессуального документа.",
    "Законные требования сотрудника на проверке защищены слабее: ст. 17.7 КоАП РФ рассчитана "
    "на требования «в рамках производства по делу».",
]
for i, x in enumerate(col3):
    rich(c, [("■ ", True, BROWN), (x, False, INK)], size=8.1, align="just", after=3,
         first=(i == 0), line=1.05)
for i in range(3):
    valign(t.cell(1, i), "top")

gap(0.1)
t = doc.add_table(rows=1, cols=1)
table_borders(t, SLATE_D, 6)
widths(t, [USABLE])
c = t.cell(0, 0)
shade(c, SLATE_D)
margins(c, 90, 90, 160, 160)
clear(c)
rich(c, [("ИТОГ БЛОКА 1.  ", True, "FFC000"),
         ("Проверка сообщения об административном правонарушении — «серая зона»: деятельность "
          "обязательна (п. 1 ч. 1 ст. 12 ФЗ «О полиции»), но её порядок, сроки, субъекты, "
          "действия и гарантии законом не установлены. Отсюда — обращение к чужому "
          "процессуальному инструментарию и произвольное усмотрение.", False, WHITE)],
     size=8.5, align="just", first=True, line=1.1)
no_split(t.rows[0])

# =========================================================================
# БЛОК 1 (продолжение) — правонарушения и принуждение
# =========================================================================
doc.add_page_break()
block_title(1, "СЕРАЯ ЗОНА: ПРАВОНАРУШЕНИЯ И ПРИНУЖДЕНИЕ",
            "что встречается до возбуждения дела, что — после, и какие меры реально применяются на проверке",
            GREY_BG, SLATE)
gap(0.12)

t = doc.add_table(rows=3, cols=2)
table_borders(t, "9AA7B4", 6)
widths(t, [9.1, 9.1])

header_band(t.cell(0, 0), "① ДО ВОЗБУЖДЕНИЯ ДЕЛА — НА ЭТАПЕ ПРОВЕРКИ", GOLD)
header_band(t.cell(0, 1), "② ПОСЛЕ ВОЗБУЖДЕНИЯ — В РАМКАХ ГЛ. 28 КоАП РФ", GREEN)

c = t.cell(1, 0)
shade(c, "FFFCF2"); margins(c, 100, 100, 110, 110); valign(c, "top"); clear(c)
para(c, "Составы, которые выявляются, фиксируются и «обслуживаются» проверочными "
        "действиями — до появления первого процессуального документа:", size=7.8,
     align="just", first=True, italic=True, color=MUTED)
pre = [
    ("Против общественного порядка", "ст. 20.1 (мелкое хулиганство), 20.20, 20.21, 20.22 КоАП РФ"),
    ("В области дорожного движения", "ст. 12.8, 12.26, 12.24, 12.27 КоАП РФ — опрос, "
     "направление на освидетельствование, работа с ЦАФАП"),
    ("Против собственности", "ст. 7.17, 7.27 КоАП РФ — осмотр, истребование документов, "
     "установление стоимости ущерба"),
    ("Против здоровья и личности", "ст. 6.1.1 (побои), 6.9, 5.61 КоАП РФ"),
    ("В области миграции и управления", "ст. 18.8, 18.15, 18.16, 19.7, 19.13, 5.10–5.12 КоАП РФ"),
    ("Против порядка управления", "ст. 19.3 ч. 1 КоАП РФ — неповиновение законному требованию "
     "сотрудника, вытекающему из ФЗ «О полиции»"),
]
for i, (h, b) in enumerate(pre, 1):
    item(c, h, b, size=8.0, mark="▪" if False else "•", mark_color=GOLD, after=2.5)

c = t.cell(1, 1)
shade(c, "F5FBF0"); margins(c, 100, 100, 110, 110); valign(c, "top"); clear(c)
para(c, "Составы, которые «включаются» только тогда, когда дело уже возбуждено и лицо "
        "получило процессуальный статус:", size=7.8, align="just", first=True,
     italic=True, color=MUTED)
post = [
    ("Против порядка управления", "ст. 17.7 КоАП РФ — невыполнение законных требований "
     "должностного лица, «осуществляющего производство по делу»"),
    ("Невыполнение процессуальных обязанностей", "ст. 17.9 (заведомо ложные показания), "
     "17.12, 19.7 КоАП РФ"),
    ("Уклонение от исполнения", "ст. 20.25 КоАП РФ — неуплата штрафа, самовольное оставление "
     "места отбывания ареста"),
    ("Неповиновение в рамках дела", "ст. 19.3 ч. 1 КоАП РФ в части требований, вытекающих "
     "из процессуальных норм гл. 27–28"),
]
for i, (h, b) in enumerate(post, 1):
    item(c, h, b, size=8.0, mark="•", mark_color=GREEN, after=2.5)
para(c, "Ключевой разрыв: до возбуждения требования сотрудника защищены только ст. 19.3 "
        "КоАП РФ, а ст. 17.7 КоАП РФ — нет, потому что «производства по делу» ещё не существует. "
        "Это ещё одно следствие пробела.", size=7.8, align="just", before=5, italic=True,
     color=GREEN)

# нижний ряд: принуждение
header_band(t.cell(2, 0), "③ ПРОЦЕССУАЛЬНЫЕ СРЕДСТВА И МЕРЫ ПРИНУЖДЕНИЯ НА ПРОВЕРКЕ", RED)
header_band(t.cell(2, 1), "④ ГДЕ ПРОХОДИТ ГРАНИЦА: ТОЧКА ПЕРЕХОДА В ГЛ. 28", SLATE_D)
# переносим: строки 2 не хватит — поэтому 3-ю пару делаем отдельной таблицей ниже
for cc in (t.cell(2, 0), t.cell(2, 1)):
    shade(cc, WHITE); margins(cc, 0, 0, 0, 0); clear(cc)
t._tbl.remove(t.rows[2]._tr)

t2 = doc.add_table(rows=1, cols=2)
table_borders(t2, "9AA7B4", 6)
widths(t2, [10.2, 8.0])
c = t2.cell(0, 0)
shade(c, RED_L); margins(c, 100, 100, 110, 110); valign(c, "top"); clear(c)
para(c, "ФАКТИЧЕСКИ ПРИМЕНЯЕТСЯ, ХОТЯ ПРОЦЕССУАЛЬНОЙ ФОРМЫ НЕТ", size=7.6, bold=True,
     color=RED, first=True, caps=True)
meas = [
    ("Проверка документов", "п. 2 ч. 1 ст. 13 ФЗ «О полиции» — полицейское, а не "
     "административно-процессуальное основание"),
    ("Получение объяснений", "п. 3 ч. 1 ст. 13 ФЗ «О полиции» (объяснения — по делам, "
     "материалам, заявлениям и сообщениям), п. 5 Инструкции № 736 — «по факту», без статуса"),
    ("Истребование документов и справок", "п. 4 ч. 1 ст. 13 ФЗ «О полиции»: запросы в банки, "
     "операторам связи, ЕГРН, ИБД-Р — «в связи с проверкой заявлений и сообщений»"),
    ("Осмотр и исследование", "осмотр места, предметов, документов; п. 25 ч. 1 ст. 13 ФЗ "
     "«О полиции» — исследования предметов и документов"),
    ("Доставление", "ст. 27.2 КоАП РФ — уже мера обеспечения, то есть момент возбуждения "
     "(п. 2 ч. 4 ст. 28.1)"),
    ("Административное задержание", "ст. 27.3, 27.5 КоАП РФ — до 3 часов, в отдельных случаях "
     "до 48 часов"),
    ("Личный досмотр, досмотр вещей", "ст. 27.7 КоАП РФ — с понятыми либо видеозаписью"),
    ("Изъятие вещей и документов", "ст. 27.10 КоАП РФ; судьба изъятого при отказе в возбуждении "
     "дела не определена"),
]
for h, b in meas:
    rich(c, [("▪ ", True, RED), (h + " — ", True, INK), (b, False, INK)],
         size=7.8, align="just", after=2.5, line=1.05)

c = t2.cell(0, 1)
shade(c, SLATE_D); margins(c, 110, 110, 120, 120); valign(c, "top"); clear(c)
para(c, "КАК ТОЛЬКО СОСТАВЛЕН ПЕРВЫЙ ПРОТОКОЛ МЕРЫ ОБЕСПЕЧЕНИЯ —", size=7.4, bold=True,
     color="FFC000", first=True, caps=True)
para(c, "дело считается возбуждённым (п. 2 ч. 4 ст. 28.1 КоАП РФ). Проверка юридически "
        "прекращается, хотя фактически продолжается уже «внутри» дела.", size=8.4,
     color=WHITE, align="just", before=3, line=1.1)
para(c, "Следствия такого «перескока»:", size=7.6, bold=True, color="FFC000", before=6)
for x in ["меры принуждения применяются до того, как установлено событие правонарушения;",
          "объём принуждения определяет сотрудник, а не закон;",
          "процессуальные гарантии включаются позже, чем возникает реальное ограничение прав;",
          "исчезает сама возможность «отказать в возбуждении» без применения принуждения."]:
    para(c, "▸ " + x, size=7.8, color=WHITE, align="just", before=2, line=1.05)
para(c, "Именно поэтому этап нужно не «подразумевать», а закрепить: иначе граница между "
        "проверкой и делом определяется не нормой, а действием сотрудника.", size=7.6,
     color="D6DEE7", align="just", before=6, italic=True)
no_split(t2.rows[0])

gap(0.1)
t = doc.add_table(rows=1, cols=1)
table_borders(t, SLATE_D, 6)
widths(t, [USABLE])
c = t.cell(0, 0)
shade(c, "EEF1F4")
margins(c, 90, 90, 160, 160)
clear(c)
rich(c, [("ИТОГ.  ", True, RED),
         ("На этапе проверки полиция фактически применяет и «мягкие» средства (документы, "
          "объяснения, запросы, осмотр), и жёсткие меры обеспечения (доставление, задержание, "
          "досмотр, изъятие) — но первые не оформлены, а вторые сами «превращают» проверку "
          "в возбуждённое дело.", False, INK)], size=8.4, align="just", first=True, line=1.1)

gap(0.12)
t = doc.add_table(rows=1, cols=5)
table_borders(t, SLATE, 8)
widths(t, [3.3, 0.9, 3.3, 0.9, 9.8])
# 1-я ячейка
c = t.cell(0, 0)
shade(c, GOLD_L); margins(c, 95, 95, 105, 100); valign(c, "center"); clear(c)
para(c, "ДО ВОЗБУЖДЕНИЯ", size=7.2, bold=True, color=GOLD, first=True, caps=True)
para(c, "фактическая проверка", size=8.3, bold=True, color=INK, before=2)
para(c, "опрос, запросы, осмотр, справки, работа с базами ЦАФАП; процессуальной формы нет",
     size=7.2, color=MUTED, align="just", before=2)
# стрелка
c = t.cell(0, 1)
margins(c, 0, 0, 0, 0); clear(c)
para(c, "►", size=15, bold=True, color=RED, align="center", first=True)
# 2-я ячейка
c = t.cell(0, 2)
shade(c, GREEN_L); margins(c, 95, 95, 105, 100); valign(c, "center"); clear(c)
para(c, "ПОСЛЕ ВОЗБУЖДЕНИЯ", size=7.2, bold=True, color=GREEN, first=True, caps=True)
para(c, "производство по делу", size=8.3, bold=True, color=INK, before=2)
para(c, "гл. 27–28 КоАП РФ: меры обеспечения, ст. 17.7 КоАП РФ, статус участников, сроки",
     size=7.2, color=MUTED, align="just", before=2)
# 3-я ячейка — граница
c = t.cell(0, 3)
margins(c, 0, 0, 0, 0); clear(c)
para(c, "◄", size=15, bold=True, color=RED, align="center", first=True)
c = t.cell(0, 4)
shade(c, SLATE_D); margins(c, 95, 95, 120, 110); valign(c, "center"); clear(c)
para(c, "ГРАНИЦА ОПРЕДЕЛЯЕТСЯ НЕ НОРМОЙ, А ДЕЙСТВИЕМ СОТРУДНИКА", size=7.2, bold=True,
     color="FFC000", first=True, caps=True)
para(c, "первый протокол меры обеспечения (п. 2 ч. 4 ст. 28.1 КоАП РФ) «перепрыгивает» "
        "проверку: принуждение уже применено, а событие правонарушения ещё не установлено",
     size=7.8, color=WHITE, align="just", before=3, line=1.1)
no_split(t.rows[0])

# =========================================================================
# БЛОК 2
# =========================================================================
doc.add_page_break()
block_title(2, "ЧЕТЫРЕ СТАДИИ ПРОИЗВОДСТВА ПО ДЕЛУ ОБ АП",
            "и нормативно закреплённый момент перехода из одной стадии в другую", "EEF1F4", SLATE)
gap(0.1)

t = doc.add_table(rows=1, cols=5)
table_borders(t, "9AA7B4", 6)
widths(t, [0.85, 4.2, 6.3, 4.85, 2.0])
for i, h in enumerate(["", "СТАДИЯ · ГЛАВА", "СОДЕРЖАНИЕ СТАДИИ",
                       "МОМЕНТ ПЕРЕХОДА (НОРМА)", "СРОК"]):
    cc = t.cell(0, i)
    shade(cc, SLATE)
    margins(cc, 60, 60, 80, 80)
    clear(cc)
    para(cc, h, size=7.6, bold=True, color=WHITE, align="center", first=True)
no_split(t.rows[0])

stages = [
    ("I", "Возбуждение дела об АП", "ГЛАВА 28", GOLD, GOLD_L,
     "Поводы и достаточные данные (ч. 1, 3 ст. 28.1); протокол осмотра места (ст. 28.1.1); протокол "
     "(ст. 28.2); постановление прокурора (ст. 28.4); определение о возбуждении и "
     "административное расследование (ст. 28.7); направление материалов (ст. 28.8); "
     "прекращение и отказ (ст. 28.9, ч. 5 ст. 28.1).",
     "Один из семи моментов ч. 4 ст. 28.1. Протокол — немедленно либо в 2 суток (ст. 28.5); "
     "при административном расследовании — по его окончании.",
     "2 суток /\nдо 1 мес.\n(АР)"),
    ("II", "Рассмотрение дела и постановление", "ГЛАВА 29", GREEN, GREEN_L,
     "Подготовка к рассмотрению (ст. 29.1); извещение участников; исследование доказательств; "
     "постановление о назначении наказания либо о прекращении (ст. 29.9–29.11); определение "
     "о передаче (п. 4 ч. 1 ст. 29.4).",
     "С получения протокола и материалов дела; срок течёт со дня получения (ч. 1 ст. 29.6). "
     "Переход дальше — вынесением постановления (ст. 29.9, 29.10).",
     "15 суток;\nсуд — 2 мес.\n(+1 мес.)"),
    ("III", "Пересмотр постановлений и решений", "ГЛАВА 30", ORANGE, ORANGE_L,
     "Обжалование (ст. 30.1–30.3), протест прокурора (ст. 30.10); рассмотрение жалобы "
     "(ст. 30.4–30.8); решение по жалобе (ст. 30.7); пересмотр вступивших в силу актов "
     "(ст. 30.12–30.19).",
     "Подача жалобы в 10 суток со дня вручения (получения) копии постановления (ч. 1 ст. 30.3); "
     "для отдельных составов — 5 суток (ч. 3 ст. 30.3); протест прокурора.",
     "10 суток\nна жалобу;\n2 мес. — срок\nрассмотрения"),
    ("IV", "Исполнение постановления", "ГЛАВА 31", PURPLE, PURPLE_L,
     "Вступление в законную силу (ст. 31.1); обращение к исполнению (ст. 31.3); приведение "
     "в исполнение (ст. 31.4–31.8); отсрочка, рассрочка, приостановление (ст. 31.5–31.8); "
     "окончание производства (ст. 31.10).",
     "Вступление в силу — по истечении срока обжалования либо немедленно (ст. 31.1); "
     "направление в орган-исполнитель — в 3 суток со дня вступления в силу (ч. 3 ст. 31.3).",
     "давность\nисполнения —\n2 года\n(ст. 31.9)"),
]
for num, name, glava, dark, light, content, transition, dur in stages:
    r = t.add_row()
    no_split(r)
    c0, c1, c2, c3, c4 = r.cells
    shade(c0, dark); valign(c0, "center"); margins(c0, 50, 50, 25, 25)
    clear(c0); para(c0, num, size=14, bold=True, color=WHITE, align="center", first=True)
    shade(c1, light); valign(c1, "center"); margins(c1, 75, 75, 95, 85)
    clear(c1); para(c1, name, size=8.8, bold=True, color=INK, first=True, line=1.05)
    para(c1, glava, size=7.2, bold=True, color=dark, before=3, caps=True)
    shade(c2, WHITE); valign(c2, "top"); margins(c2, 75, 75, 95, 85)
    clear(c2); para(c2, content, size=7.7, align="just", first=True, line=1.05)
    shade(c3, "FBFCFD"); valign(c3, "top"); margins(c3, 75, 75, 95, 85)
    clear(c3)
    para(c3, "▼ переход", size=6.8, bold=True, color=dark, first=True, caps=True)
    para(c3, transition, size=7.7, align="just", before=2, line=1.05)
    shade(c4, light); valign(c4, "center"); margins(c4, 70, 70, 60, 60)
    clear(c4)
    for k, line in enumerate(dur.split("\n")):
        para(c4, line, size=7.2, bold=(k == 0), color=INK, align="center", first=(k == 0))

gap(0.1)
t = doc.add_table(rows=1, cols=7)
free_table(t)
widths(t, [2.5, 0.45, 2.5, 0.45, 2.5, 0.45, 2.5])
seq = [("I", "повод + данные", GOLD), None,
       ("II", "протокол + материалы", GREEN), None,
       ("III", "постановление", ORANGE), None,
       ("IV", "жалоба / протест", PURPLE)]
for i, m in enumerate(seq):
    cc = t.cell(0, i)
    margins(cc, 30, 30, 30, 30)
    clear(cc)
    if m is None:
        para(cc, "►", size=10, bold=True, color="9AA7B4", align="center", first=True)
    else:
        num, txt, col = m
        rich(cc, [(num + "  ", True, col), ("→  ", True, "9AA7B4"), (txt, False, INK)],
             size=7.4, align="center", first=True)
no_split(t.rows[0])

gap(0.12)
t = doc.add_table(rows=1, cols=2)
table_borders(t, "C9D2DA", 6)
widths(t, [10.8, 7.4])
c = t.cell(0, 0)
shade(c, "F4F7FA"); margins(c, 100, 100, 130, 120); valign(c, "center"); clear(c)
rich(c, [("Схема работает, начиная с момента возбуждения.  ", True, INK),
         ("Стадия I описана «от результата»: она открывается актом (протокол, определение), "
          "а не процедурой, которая к этому акту привела. Поэтому предварительная проверка "
          "оказывается перед гл. 28 — вне её текста, хотя и внутри логики стадии.", False, INK)],
     size=8.3, align="just", first=True, line=1.1)
c = t.cell(0, 1)
shade(c, RED_L); margins(c, 100, 100, 120, 120); valign(c, "center"); clear(c)
para(c, "МЕСТО ПРОБЕЛА", size=7.2, bold=True, color=RED, align="center", first=True, caps=True)
para(c, "сообщение → [ ПРОВЕРКА ] → возбуждение", size=7.8, bold=True, color=INK,
     align="center", before=3)
para(c, "в квадратных скобках — единственный участок, не урегулированный КоАП РФ",
     size=7, color=MUTED, align="center", before=2, italic=True)

gap(0.12)
t = doc.add_table(rows=1, cols=1)
table_borders(t, GOLD, 6)
widths(t, [USABLE])
c = t.cell(0, 0)
shade(c, GOLD)
margins(c, 55, 55, 110, 110)
clear(c)
para(c, "ШКАЛА СРОКОВ: ГДЕ «ПРОВАЛИВАЕТСЯ» 30-СУТОЧНЫЙ СРОК ФЗ № 59-ФЗ", size=7.8, bold=True,
     color=WHITE, first=True, caps=True)

t2 = doc.add_table(rows=3, cols=6)
table_borders(t2, "C9D2DA", 6)
widths(t2, [3.03] * 6)
scale = [
    ("0", "регистрация в КУСП", "сообщение принято и зарегистрировано (п. 8, 26 Инструкции № 736)", SLATE),
    ("1–7", "проверка", "опрос, запросы, осмотр, справки — нормативного срока в КоАП РФ нет", RED),
    ("2 сут.", "протокол", "немедленно после выявления либо в 2 суток (ст. 28.5 КоАП РФ)", GOLD),
    ("до 30 сут.", "59-ФЗ", "фактически применяемый срок «рассмотрения обращения» (ч. 3 ст. 8, ст. 12)", BROWN),
    ("до 1 мес.", "АР", "административное расследование, но только после возбуждения (ст. 28.7)", GREEN),
    ("2 мес. – 1 год", "давность", "срок давности привлечения к ответственности (ст. 4.5 КоАП РФ)", PURPLE),
]
for j, (num, name, txt, col) in enumerate(scale):
    c = t2.cell(0, j)
    shade(c, col); margins(c, 55, 55, 80, 80); clear(c)
    para(c, num, size=9.5, bold=True, color=WHITE, align="center", first=True)
    c = t2.cell(1, j)
    shade(c, WHITE); margins(c, 45, 45, 80, 80); clear(c)
    para(c, name, size=7.4, bold=True, color=col, align="center", first=True, caps=True)
    c = t2.cell(2, j)
    shade(c, "F7F9FA"); margins(c, 55, 55, 80, 80); valign(c, "top"); clear(c)
    para(c, txt, size=7.0, align="just", first=True, line=1.05)
    if j:
        borders(t2.cell(0, j), ["left"], RED, 12)
for r_ in t2.rows:
    no_split(r_)

# =========================================================================
# БЛОК 3
# =========================================================================
doc.add_page_break()
block_title(3, "ЭТАП ПРЕДВАРИТЕЛЬНОЙ ПРОВЕРКИ В ГЛ. 28 КоАП РФ",
            "что объективно требуется, чего нет в законе и почему это не заменяют УПК РФ и 59-ФЗ",
            RED_L, RED)
gap(0.1)

t = doc.add_table(rows=6, cols=4)
table_borders(t, RED, 6)
widths(t, [3.3, 5.9, 4.3, 4.7])
heads = ["ЧТО ТРЕБУЕТСЯ", "ЧТО ФАКТИЧЕСКИ ДЕЛАЕТСЯ", "ОСНОВАНИЕ СЕГОДНЯ", "НОРМА В КоАП РФ"]
cols = [SLATE, SLATE, BROWN, RED]
for i, h in enumerate(heads):
    cc = t.cell(0, i)
    shade(cc, cols[i])
    margins(cc, 55, 55, 90, 85)
    clear(cc)
    para(cc, h, size=7.4, bold=True, color=WHITE, first=True, caps=True)
no_split(t.rows[0])

rows_ = [
    ("Объяснения", "опрос очевидцев, заявителя, лица", "п. 3 ч. 1 ст. 13 ФЗ «О полиции»",
     "нет"),
    ("Документы и сведения", "запросы в банки, операторам связи, ЕГРН, ИБД-Р",
     "п. 4 ч. 1 ст. 13 ФЗ «О полиции»", "нет"),
    ("Осмотр и исследование", "осмотр места, предметов, документов; специалист",
     "п. 25 ч. 1 ст. 13 ФЗ «О полиции»", "нет (ст. 27.1 не в счёт)"),
    ("Срок", "30 суток «по обращению»", "ч. 3 ст. 8, ст. 12 ФЗ № 59-ФЗ",
     "нет; ст. 28.5 не подходит"),
    ("Сохранность вещей и документов", "изъятое «подвешено» до решения", "ст. 27.10 КоАП РФ",
     "нет (судьба не определена)"),
]
for r_, (a, b, c_, d_) in enumerate(rows_, 1):
    cells = [t.cell(r_, i) for i in range(4)]
    for j, (cc, txt) in enumerate(zip(cells, (a, b, c_, d_))):
        shade(cc, "FBFCFD" if j % 2 == 0 else "FFFFFF")
        margins(cc, 55, 55, 85, 80)
        valign(cc, "center")
        clear(cc)
        if j == 0:
            para(cc, txt, size=7.6, bold=True, color=INK, first=True)
        elif j == 3:
            rich(cc, [("✕  ", True, RED), (txt, False, RED)], size=7.4, align="left", first=True)
        else:
            para(cc, txt, size=7.4, align="just", first=True, line=1.05)
    no_split(t.rows[r_])

gap(0.08)
t = doc.add_table(rows=1, cols=1)
table_borders(t, "C9D2DA", 6)
widths(t, [USABLE])
c = t.cell(0, 0)
shade(c, "F7F9FB"); margins(c, 80, 80, 130, 120); clear(c)
rich(c, [("ВЫВОД.  ", True, SLATE),
         ("Проверочные действия обеспечены полицейским законом (ст. 13 ФЗ «О полиции»), но не "
          "административно-процессуальным. В результате они не имеют процессуальной формы, "
          "процессуального срока и процессуальных гарантий — и именно поэтому оказываются "
          "«серой зоной».", False, INK)], size=8.0, align="just", first=True, line=1.1)

gap(0.08)
t = doc.add_table(rows=3, cols=3)
table_borders(t, RED, 6)
widths(t, [6.06] * 3)
c = merge(t, 0, 0, 0, 2)
c = t.cell(0, 0)
shade(c, RED)
margins(c, 45, 45, 95, 95)
clear(c)
para(c, "ЧЕГО ИМЕННО НЕ ХВАТАЕТ: ШЕСТЬ «НЕТ» В КоАП РФ", size=7.4, bold=True, color=WHITE,
     first=True, caps=True)
gaps_ = [
    ("Нет формы начала", "о начале проверки не выносится ни определение, ни постановление — "
     "стартовая точка не фиксируется."),
    ("Нет субъекта", "ст. 28.3 — о составлении протоколов, а не о проведении проверки."),
    ("Нет перечня действий", "закрытого списка допустимых проверочных действий и пределов "
     "принуждения нет."),
    ("Нет срока", "30 суток 59-ФЗ не согласованы со ст. 28.5 и ст. 4.5 КоАП РФ."),
    ("Нет доказательственного значения", "ст. 26.2, 26.11 — о доказательствах «по делу», "
     "которого ещё нет."),
    ("Нет гарантий", "ст. 25.1–25.5 включаются только в производстве по делу."),
]
for i, (h, b) in enumerate(gaps_):
    r_, c_ = 1 + i // 3, i % 3
    if i < 3:
        cc = t.cell(r_, c_)
    else:
        cc = t.cell(r_, c_)
    shade(cc, RED_L if i % 2 == 0 else "FFF5F5")
    margins(cc, 55, 55, 85, 80)
    valign(cc, "top")
    clear(cc)
    rich(cc, [("✕ ", True, RED), (h + ".  ", True, RED), (b, False, INK)],
         size=7.3, align="just", first=True, line=1.05)
no_split(t.rows[0])

gap(0.1)
t = doc.add_table(rows=2, cols=2)
table_borders(t, "9AA7B4", 8)
widths(t, [9.1, 9.1])
header_band(t.cell(0, 0), "③ ПОЧЕМУ СТ. 144–145 УПК РФ НЕ ЗАМЕНЯЮТ ПРОВЕРКУ", BROWN)
header_band(t.cell(0, 1), "④ ПОЧЕМУ ФЗ № 59-ФЗ НЕ ЗАМЕНЯЕТ ПРОВЕРКУ", BLUE)

c = t.cell(1, 0)
shade(c, BROWN_L); margins(c, 100, 100, 120, 110); valign(c, "top"); clear(c)
para(c, "ПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА В УПК РФ", size=7.2, bold=True, color=BROWN,
     first=True, caps=True)
para(c, "проверка сообщения о преступлении: иная отрасль, иной предмет доказывания, иные "
        "решения (постановление о возбуждении либо об отказе в возбуждении уголовного дела, "
        "передача по подследственности — ст. 145, 151 УПК РФ).", size=8.0, align="just",
     before=2, line=1.05)
for x in ["Требует «усмотрения» признаков смежного преступления → искусственная "
          "криминализация (ст. 7.17 КоАП РФ «обслуживается» через ст. 167 УК РФ).",
          "Искажает статистику и нагрузки: следственно-оперативные группы выезжают "
          "по сообщениям без признаков преступления.",
          "Порождает двойной предмет доказывания и риск утраты сроков давности по КоАП РФ.",
          "Постановление об отказе в возбуждении уголовного дела не заменяет определение "
          "по ч. 5 ст. 28.1 КоАП РФ."]:
    rich(c, [("• ", True, BROWN), (x, False, INK)], size=7.8, align="just", after=2.5, line=1.05)

c = t.cell(1, 1)
shade(c, BLUE_L); margins(c, 100, 100, 120, 110); valign(c, "top"); clear(c)
para(c, "ПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА В КоАП РФ (предлагаемая)", size=7.2, bold=True,
     color=BLUE, first=True, caps=True)
para(c, "этап стадии возбуждения дела: повод → проверка → одно из трёх решений (возбуждение; "
        "мотивированное определение об отказе; передача по подведомственности).",
     size=8.0, align="just", before=2, line=1.05)
for x in ["59-ФЗ регулирует реализацию ст. 33 Конституции РФ, а не производство по делу.",
          "Ч. 2 ст. 1 ФЗ № 59-ФЗ исключает отношения, урегулированные иными федеральными "
          "законами, — то есть КоАП РФ.",
          "30 суток несовместимы со ст. 28.5 (немедленно / 2 суток) и давностью ст. 4.5.",
          "Ответ заявителю — не процессуальное решение: по гл. 30 КоАП РФ его не обжаловать."]:
    rich(c, [("• ", True, BLUE), (x, False, INK)], size=7.8, align="just", after=2.5, line=1.05)

gap(0.1)
t = doc.add_table(rows=1, cols=1)
table_borders(t, "C9D2DA", 6)
widths(t, [USABLE])
c = t.cell(0, 0)
shade(c, "EEF1F4"); margins(c, 90, 90, 150, 150); clear(c)
rich(c, [("РАЗГРАНИЧЕНИЕ, КОТОРОЕ НЕЛЬЗЯ ТЕРЯТЬ.  ", True, RED),
         ("Ст. 144–145 УПК РФ — проверка сообщения о преступлении (уголовно-процессуальное "
          "право). Предлагаемый этап — проверка сообщения об административном правонарушении "
          "(административно-процессуальное право). Совпадает только слово «проверка».",
          False, INK)], size=8.3, align="just", first=True, line=1.1)

gap(0.12)
t = doc.add_table(rows=2, cols=3)
table_borders(t, "C9D2DA", 6)
widths(t, [6.06] * 3)
c = merge(t, 0, 0, 0, 2)
c = t.cell(0, 0)
shade(c, SLATE)
margins(c, 50, 50, 110, 110)
clear(c)
para(c, "ТРИ ОШИБКИ, КОТОРЫЕ ПОРОЖДАЕТ НЕОПРЕДЕЛЁННЫЙ МОМЕНТ ВОЗБУЖДЕНИЯ", size=7.6,
     bold=True, color=WHITE, first=True, caps=True)
errs = [
    ("Путаница «проверка / дело»", "объяснения и документы, полученные до возбуждения, "
     "оформляются как доказательства по делу, которого ещё нет."),
    ("Принуждение раньше события", "доставление, досмотр и изъятие сами создают момент "
     "возбуждения (п. 2 ч. 4 ст. 28.1) — то есть применяются до установления события."),
    ("Отсутствие предмета обжалования", "пока нет определения или протокола, жалоба «не на что»: "
     "гл. 30 КоАП РФ не запускается."),
]
for i, (h, b) in enumerate(errs):
    cc = t.cell(1, i)
    shade(cc, "F7F9FA")
    margins(cc, 70, 70, 95, 90)
    valign(cc, "top")
    clear(cc)
    rich(cc, [("%d. " % (i + 1), True, RED), (h + ".  ", True, INK), (b, False, INK)],
         size=7.6, align="just", first=True, line=1.05)
no_split(t.rows[0])

# =========================================================================
# БЛОК 4
# =========================================================================
doc.add_page_break()
block_title(4, "ГЛАВА 28 КоАП РФ: ВОЗБУЖДЕНИЕ ДЕЛА",
            "поводы, достаточные данные и семь «моментов», с которых дело считается возбуждённым",
            GOLD_L, GOLD)
gap(0.1)

t = doc.add_table(rows=1, cols=5)
free_table(t)
widths(t, [5.5, 0.75, 5.5, 0.75, 5.7])
tri = [("ПОВОД", "ч. 1, 1.1, 1.3 ст. 28.1 КоАП РФ"),
       ("ДОСТАТОЧНЫЕ ДАННЫЕ", "о наличии события АП — ч. 3 ст. 28.1"),
       ("ПРОЦЕССУАЛЬНЫЙ ДОКУМЕНТ", "один из семи — ч. 4 ст. 28.1")]
for i, (h, s) in enumerate(tri):
    cc = t.cell(0, i * 2)
    shade(cc, GOLD_L)
    borders(cc, ["top", "left", "bottom", "right"], GOLD, 12)
    margins(cc, 85, 85, 85, 85)
    valign(cc, "center")
    clear(cc)
    para(cc, h, size=8.4, bold=True, color=GOLD, align="center", first=True)
    para(cc, s, size=7.2, color=INK, align="center", before=2, italic=True)
    if i < 2:
        pc = t.cell(0, i * 2 + 1)
        clear(pc); margins(pc, 0, 0, 0, 0)
        para(pc, "+" if i == 0 else "=", size=14, bold=True, color=GOLD, align="center", first=True)
no_split(t.rows[0])

gap(0.1)
t = doc.add_table(rows=2, cols=1)
table_borders(t, GOLD, 6)
widths(t, [USABLE])
c = t.cell(0, 0)
shade(c, GOLD); margins(c, 60, 60, 110, 110); clear(c)
para(c, "ПОВОДЫ К ВОЗБУЖДЕНИЮ ДЕЛА — Ч. 1 СТ. 28.1 КоАП РФ", size=8, bold=True,
     color=WHITE, first=True, caps=True)
c = t.cell(1, 0)
shade(c, "FFFDF5"); margins(c, 100, 100, 110, 110); clear(c)
for i, x in enumerate([
    "непосредственное обнаружение должностными лицами, уполномоченными составлять протоколы, "
    "достаточных данных, указывающих на наличие события АП",
    "поступившие из правоохранительных и иных государственных органов, органов местного "
    "самоуправления, от общественных объединений материалы, содержащие такие данные",
    "сообщения и заявления физических и юридических лиц, сообщения в СМИ (исключения — "
    "ч. 2 ст. 5.27 и ст. 14.52 КоАП РФ)",
    "фиксация правонарушения работающими в автоматическом режиме специальными техническими "
    "средствами либо информационной системой мониторинга",
    "подтверждение данных о том, что транспортное средство находилось во владении иного лица",
]):
    rich(c, [("%d) " % (i + 1), True, GOLD), (x, False, INK)], size=7.8, align="just",
         after=2, first=(i == 0), line=1.05)
para(c, "Ограничения: ч. 3.1 ст. 28.1 — по делам о несоблюдении обязательных требований дело "
        "возбуждается только после контрольного (надзорного) мероприятия (ФЗ № 248-ФЗ, "
        "№ 294-ФЗ); ч. 3.2 — исключение при необходимости мер по ст. 27.10, 27.14, 27.16 "
        "с уведомлением прокурора в течение 24 часов.", size=7.3, italic=True, color=MUTED,
     align="just", before=4)
no_split(t.rows[0]); no_split(t.rows[1])

gap(0.1)
t = doc.add_table(rows=4, cols=4)
table_borders(t, GOLD, 6)
widths(t, [4.55] * 4)
c = merge(t, 0, 0, 0, 3)
c = t.cell(0, 0)
shade(c, SLATE)
margins(c, 55, 55, 110, 110)
clear(c)
para(c, "СЕМЬ МОМЕНТОВ, С КОТОРЫХ ДЕЛО СЧИТАЕТСЯ ВОЗБУЖДЁННЫМ — Ч. 4 СТ. 28.1 КоАП РФ",
     size=7.8, bold=True, color=WHITE, first=True, caps=True)
no_split(t.rows[0])

mom = [
    ("составление протокола осмотра места совершения АП (ст. 12.24, ч. 2 ст. 12.30)",
     "ст. 28.1.1"),
    ("составление первого протокола о применении мер обеспечения", "ст. 27.1"),
    ("составление протокола об АП", "ст. 28.2"),
    ("вынесение прокурором постановления о возбуждении дела", "ст. 28.4"),
    ("вынесение определения о возбуждении дела для административного расследования", "ст. 28.7"),
    ("вынесение постановления по делу без составления протокола", "ч. 1, 3, 4 ст. 28.6"),
    ("вынесение определения об истребовании сведений", "ч. 5 ст. 26.10"),
]
for idx, (txt, ref) in enumerate(mom):
    r = idx // 3
    ci = idx % 3
    cc = t.cell(r + 1, ci)
    shade(cc, "FFFDF5")
    margins(cc, 65, 65, 90, 90)
    valign(cc, "center")
    clear(cc)
    rich(cc, [("%d. " % (idx + 1), True, GOLD), (txt, True, INK)], size=7.5, align="left",
         first=True, line=1.05)
    para(cc, ref, size=7.0, italic=True, color=MUTED, before=2)
# 8-я ячейка — примечание
cc = t.cell(3, 3)
shade(cc, "EEF1F4")
margins(cc, 65, 65, 90, 90)
valign(cc, "center")
clear(cc)
para(cc, "Момент «составления» протокола нормативно не определён — в работе предлагается "
        "считать им начало оформления протокола.", size=7.2, italic=True, color=MUTED,
     align="just", first=True, line=1.05)
for r_ in t.rows[1:]:
    no_split(r_)

gap(0.1)
t = doc.add_table(rows=1, cols=3)
table_borders(t, "C9D2DA", 6)
widths(t, [6.06] * 3)
notes = [
    ("СРОК ПРОТОКОЛА", "немедленно после выявления; при необходимости дополнительного "
     "выяснения обстоятельств или данных о лице — 2 суток; при административном расследовании — "
     "по его окончании (ст. 28.5). Срок непресекательный: нарушение не влечёт прекращения дела.",
     GOLD, GOLD_L),
    ("ПЕРЕХОД К СТАДИИ II", "направление протокола (постановления прокурора) и материалов "
     "судье, органу, должностному лицу — в течение 3 суток с момента составления "
     "(ч. 1 ст. 28.8). Направление и есть точка перехода.", GREEN, GREEN_L),
    ("АЛЬТЕРНАТИВНЫЙ ИСХОД", "при обстоятельствах ст. 24.5 — прекращение (ст. 28.9); при "
     "недостаточности данных — мотивированное определение об отказе (ч. 5 ст. 28.1), "
     "обжалуемое по гл. 30 (Постановление КС РФ от 30.03.2021 № 9-П).", RED, RED_L),
]
for i, (h, b, dark, light) in enumerate(notes):
    cc = t.cell(0, i)
    shade(cc, light)
    borders(cc, ["top", "left", "bottom", "right"], dark, 8)
    margins(cc, 90, 90, 100, 95)
    valign(cc, "top")
    clear(cc)
    para(cc, h, size=7.2, bold=True, color=dark, first=True, caps=True)
    para(cc, b, size=7.6, align="just", before=3, line=1.05)
no_split(t.rows[0])

# БЛОК 5
# =========================================================================
doc.add_page_break()
block_title(5, "РЕШЕНИЕ: ОБОСОБЛЕНИЕ ПРЕДВАРИТЕЛЬНОЙ ПРОВЕРКИ",
            "авторская модель — ч. 3.1.1 ст. 28.1 КоАП РФ и детализация в приказе МВД России № 736",
            BLUE_L, BLUE)
gap(0.1)

t = doc.add_table(rows=1, cols=2)
free_table(t)
widths(t, [9.4, 8.8])

c = t.cell(0, 0)
shade(c, "F4F8FC")
borders(c, ["top", "left", "bottom"], BLUE, 14)
margins(c, 140, 140, 150, 140)
clear(c)
para(c, "ПРОЕКТ: Ч. 3.1.1 СТ. 28.1 КоАП РФ", size=7.6, bold=True, color=BLUE,
     first=True, caps=True)
para(c, "«В случае поступления информации, содержащей сведения о совершенном или готовящемся "
        "административном правонарушении, при недостаточности данных, указывающих на наличие "
        "события административного правонарушения, уполномоченные должностные лица обязаны "
        "её принять и провести предварительную проверку в пределах компетенции в порядке, "
        "установленном настоящим Кодексом, в срок до 7 суток».", size=9.0, align="just",
     before=6, italic=True, line=1.15)
para(c, "7 суток: достаточно для опроса, запросов и осмотра; согласуется со ст. 28.5 "
        "(2 суток) и оставляет запас до давности ст. 4.5 КоАП РФ.", size=7.2, color=MUTED,
     align="just", before=6, line=1.1)

c = t.cell(0, 1)
margins(c, 0, 0, 60, 0)
clear(c)
inner = c.add_table(rows=4, cols=1)
free_table(inner)
widths(inner, [8.5])
mods = [
    ("СУБЪЕКТ", "должностные лица, уполномоченные составлять протоколы (ст. 28.3 КоАП РФ, "
     "приказ МВД России от 05.05.2012 № 403): круг определён, компетенция разграничена."),
    ("ФОРМА СТАРТА", "рапорт (при обнаружении) либо определение о проведении предварительной "
     "проверки — фиксирует начало, срок и субъекта."),
    ("РЕШЕНИЯ ПО ИТОГУ", "① возбуждение дела (ч. 4 ст. 28.1); ② мотивированное определение "
     "об отказе (ч. 5 ст. 28.1); ③ передача по подведомственности (п. 59.3–59.4 Инструкции № 736)."),
    ("ГАРАНТИИ", "право давать объяснения, представлять документы, знакомиться с материалами, "
     "пользоваться помощью защитника, обжаловать действия по гл. 30 КоАП РФ."),
]
for i, (h, b) in enumerate(mods):
    cc = inner.cell(i, 0)
    shade(cc, WHITE)
    borders(cc, ["top", "left", "bottom", "right"], "A9C3DC", 6)
    margins(cc, 65, 65, 100, 95)
    clear(cc)
    rich(cc, [("▌ ", True, BLUE), (h + ".  ", True, BLUE), (b, False, INK)],
         size=7.7, align="just", first=True, line=1.05)

gap(0.12)
t = doc.add_table(rows=2, cols=4)
table_borders(t, BLUE, 8)
widths(t, [4.55] * 4)
c = merge(t, 0, 0, 0, 3)
c = t.cell(0, 0)
shade(c, BLUE)
margins(c, 55, 55, 110, 110)
clear(c)
para(c, "ЧТО ДАЁТ ОБОСОБЛЕНИЕ ЭТАПА", size=7.8, bold=True, color=WHITE, first=True, caps=True)
eff = [
    ("ЛЕГАЛЬНЫЙ ДОКАЗАТЕЛЬСТВЕННЫЙ БАЗИС", "объяснения, документы и результаты осмотра "
     "получены в процессуальной форме и входят в ст. 26.2, 26.11 КоАП РФ без порока "
     "допустимости."),
    ("ПРИНЦИП ЗАКОННОСТИ", "ст. 1.6 КоАП РФ реализуется на входе в производство, а не только "
     "после составления протокола."),
    ("ФИЛЬТР ОТ НЕОБОСНОВАННОГО ВОЗБУЖДЕНИЯ", "дела не возбуждаются «на всякий случай»; "
     "снижается нагрузка судов и должностных лиц."),
    ("ГАРАНТИИ УЧАСТНИКОВ", "появляются статус, срок, право на защиту и предмет обжалования — "
     "вместо «серой зоны» и 30-суточного ожидания."),
]
for i, (h, b) in enumerate(eff):
    cc = t.cell(1, i)
    shade(cc, "F4F8FC")
    margins(cc, 90, 90, 100, 95)
    valign(cc, "top")
    clear(cc)
    para(cc, h, size=7.2, bold=True, color=BLUE, first=True, caps=True)
    para(cc, b, size=7.6, align="just", before=3, line=1.05)
no_split(t.rows[0])

gap(0.12)
t = doc.add_table(rows=1, cols=2)
table_borders(t, "9AA7B4", 6)
widths(t, [11.0, 7.2])
c = t.cell(0, 0)
shade(c, "EEF1F4"); margins(c, 95, 95, 120, 115); valign(c, "top"); clear(c)
para(c, "ВЕДОМСТВЕННЫЙ УРОВЕНЬ: ПРИКАЗ МВД РОССИИ ОТ 29.08.2014 № 736", size=7.4,
     bold=True, color=SLATE, first=True, caps=True)
para(c, "дополнить Инструкцию разделом «Предварительная проверка сообщений об административных "
        "правонарушениях»: сроки (7 суток), формы рапорта и определения о начале проверки, "
        "перечень проверочных действий, порядок продления, форма мотивированного определения "
        "об отказе, порядок определения судьбы вещей и документов.", size=7.8, align="just",
     before=3, line=1.05)
c = t.cell(0, 1)
shade(c, "FFF8EE"); margins(c, 95, 95, 110, 110); valign(c, "top"); clear(c)
para(c, "ГРАНИЦЫ МОДЕЛИ", size=7.4, bold=True, color=BROWN, first=True, caps=True)
para(c, "одной нормой проблема не снимается: нужны согласование со ст. 28.5, 28.7, 28.8, 24.5 "
        "КоАП РФ, корректировка ч. 2 ст. 28.1 и оговорка о неприменении 30-суточного срока "
        "ФЗ № 59-ФЗ к сообщениям о правонарушениях.", size=7.6, align="just", before=3, line=1.05)

gap(0.14)
t = doc.add_table(rows=1, cols=1)
table_borders(t, SLATE_D, 10)
widths(t, [USABLE])
c = t.cell(0, 0)
shade(c, SLATE_D)
margins(c, 120, 120, 160, 160)
clear(c)
para(c, "СХЕМА В ОДНОМ ПРЕДЛОЖЕНИИ", size=7.4, bold=True, color="FFC000",
     align="center", first=True, caps=True)
para(c, "проверка есть в практике → её нет в КоАП РФ → пробел закрывают 59-ФЗ и ст. 144–145 "
        "УПК РФ → «серая зона» и произвол → обособить этап в ч. 3.1.1 ст. 28.1 КоАП РФ",
     size=9.2, bold=True, color=WHITE, align="center", before=5)

# =========================================================================
out = sys.argv[1] if len(sys.argv) > 1 else "schema/Схема_5_блоков_предварительная_проверка_КоАП.docx"
doc.save(out)
print("saved:", out)
