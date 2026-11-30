# -*- coding: utf-8 -*-
"""Проверка вёрстки PDF-превью: пустоты, переносы таблиц, обрезка строк."""
import sys, pymupdf
d = pymupdf.open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/preview.pdf")
PH = d[0].rect.height
BM = 2 * 28.3465
for i, p in enumerate(d):
    blocks = [b for b in p.get_text("blocks") if b[4].strip()]
    if not blocks:
        print("стр.%d: пустая" % (i + 1)); continue
    body = [b for b in blocks if b[1] > 60 and b[3] < PH - BM + 5]
    ymax = max(b[3] for b in body) if body else 0
    free = (PH - BM) - ymax
    tails = [b[4].strip()[:40].replace("\n", " ") for b in body if abs(b[3] - ymax) < 1]
    print("стр.%2d: низ текста %.0f, свободно %.0f pt%s" %
          (i + 1, ymax, free, "  ←" + tails[0] if free > 90 and i not in (0, 1, len(d) - 1) else ""))
