# -*- coding: utf-8 -*-
"""Оценка вёрстки: высоты таблиц в см, переполнение страниц."""
import sys
from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

doc = Document(sys.argv[1])
PAGE_H = 29.7 - 1.4 - 1.4   # 26.9 см
USABLE = 18.0


def pt2cm(pt): return pt / 28.35


def text_width_pt(s, size):
    # Times New Roman: средняя ширина знака ≈ 0.465*size
    return len(s) * 0.465 * size


def cell_lines(tc):
    """Сумма строк текста в ячейке + суммарная высота по параграфам."""
    total = 0.0
    for p in tc.findall(qn("w:p")):
        par = Paragraph(p, None)
        txt = par.text
        if not txt.strip():
            sizes = [r.font.size.pt for r in par.runs if r.font.size] or [10]
            total += 1.16 * max(sizes)
            continue
        size = max([r.font.size.pt for r in par.runs if r.font.size] or [10])
        ls = par.paragraph_format.line_spacing or 1.0
        total += 1.16 * size * ls
    return total


def bar(txt, n, ch="─"): print(ch * n)
print("Файл:", sys.argv[1])
bar("", 78, "=")
y = 0.0
for idx, child in enumerate(doc.element.body.iterchildren()):
    if child.tag == qn("w:p"):
        p = Paragraph(child, None)
        if child.findall(".//" + qn("w:br")):
            print("  [разрыв страницы]  высота страницы до разрыва ≈ %.1f см" % y)
            y = 0.0
            continue
        if p.text.strip():
            y += 1.16 * (max([r.font.size.pt for r in p.runs if r.font.size] or [10])) * 1.0
    elif child.tag == qn("w:br"):
        print("  [разрыв страницы]  высота страницы до разрыва ≈ %.1f см" % y)
        y = 0.0
    elif child.tag == qn("w:tbl"):
        tbl = Table(child, doc)
        # ширины
        grid = tbl._tbl.find(qn("w:tblGrid"))
        cols = [pt2cm(int(g.get(qn("w:w"))) / 20.0) for g in grid.findall(qn("w:gridCol"))]
        h = 0.0
        for tr in tbl._tbl.findall(qn("w:tr")):
            # высота строки = max по ячейкам
            row_h = 0.0
            tcs = tr.findall(qn("w:tc"))
            # распределение ширин по gridSpan
            gi = 0
            for tc in tcs:
                span = tc.find(qn("w:tcPr") + "/" + qn("w:gridSpan"))
                n = int(span.get(qn("w:val"))) if span is not None else 1
                w = sum(cols[gi:gi + n]) if gi < len(cols) else 4
                gi += n
                mar = tc.find(qn("w:tcPr") + "/" + qn("w:tcMar"))
                pad = 0.0
                if mar is not None:
                    top = mar.find(qn("w:top")); bot = mar.find(qn("w:bottom"))
                    pad = ((int(top.get(qn("w:w"))) if top is not None else 0) +
                           (int(bot.get(qn("w:w"))) if bot is not None else 0)) / 20.0
                inner = cell_lines(tc)
                # учтём переносы по ширине
                width_pt = w * 28.35
                wrap = 0.0
                for p in tc.findall(qn("w:p")):
                    par = Paragraph(p, None)
                    if not par.text.strip():
                        continue
                    size = max([r.font.size.pt for r in par.runs if r.font.size] or [10])
                    lines = max(1, int(text_width_pt(par.text, size) / max(20, width_pt)) + 1)
                    wrap_add = (lines - 1) * 1.16 * size * (par.paragraph_format.line_spacing or 1.0)
                    wrap += wrap_add
                row_h = max(row_h, pt2cm(inner + wrap + pad))
            h += row_h
        tag = ""
        try:
            first_txt = " ".join(Table(child, doc).cell(0, 0).text.split())[:60]
        except Exception:
            first_txt = ""
        print("  таблица %-2d: %5.1f см  | строка=%s | %s" % (idx, h, "да" if child.find(qn("w:tr")).find(qn("w:trPr") + "/" + qn("w:cantSplit")) is not None else "нет", first_txt))
        y += h
    if y > PAGE_H + 0.2:
        print("    ⚠ ПЕРЕПОЛНЕНИЕ страницы: накоплено %.1f см (лимит %.1f)" % (y, PAGE_H))
        y = 0.0
print("итог последней страницы: %.1f см" % y)
