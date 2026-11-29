# -*- coding: utf-8 -*-
"""Извлекает текст учебных, научных и эмпирических материалов (PDF) в /tmp/lit и ищет по ним.
Запуск: python glit.py mk            — извлечь тексты
        python glit.py find "<regex>" [минимум совпадений]   — список изданий с числом совпадений
        python glit.py show "<часть имени>" "<regex>" [знаков] [макс. фрагментов]
"""
import glob, hashlib, io, os, re, sys

BASE = 'Деятельность Госавтоинспекции/2. Источники'
OUT = '/tmp/lit'
DIRS = ('3. Учебная литература', '4. Научные материалы (с 2023 года)', '5. Эмпирические материалы (с 2023 года)', '0. Загружено пользователем')


def mk():
    import pymupdf
    os.makedirs(OUT, exist_ok=True)
    idx = []
    files = [f for d in DIRS for f in glob.glob(os.path.join(BASE, d, '**', '*.pdf'), recursive=True)]
    for f in files:
        key = os.path.relpath(f, BASE)
        h = hashlib.md5(key.encode('utf-8')).hexdigest()[:12]
        try:
            d = pymupdf.open(f)
            t = re.sub(r'\s+', ' ', ' '.join(pg.get_text() for pg in d))
        except Exception as e:
            t = ''
        io.open(os.path.join(OUT, h + '.txt'), 'w', encoding='utf-8').write(t)
        idx.append('%s\t%d\t%s' % (h, len(t), key))
    io.open(os.path.join(OUT, 'index.tsv'), 'w', encoding='utf-8').write('\n'.join(idx))
    print(len(idx), 'файлов')


def index():
    return [l.split('\t') for l in io.open(os.path.join(OUT, 'index.tsv'), encoding='utf-8').read().split('\n') if l]


def text(h):
    return io.open(os.path.join(OUT, h + '.txt'), encoding='utf-8').read()


def find(rx, mn=1):
    r = []
    for h, n, key in index():
        c = len(re.findall(rx, text(h)))
        if c >= mn:
            r.append((c, int(n), key))
    for c, n, key in sorted(r, reverse=True)[:40]:
        print(c, n, key[:170])


def show(part, rx, k=600, mx=5):
    for h, n, key in index():
        if part in key:
            t = text(h)
            print('==', key[:150], n)
            for i, m in enumerate(re.finditer(rx, t)):
                if i >= mx:
                    break
                print('[@%d] %s' % (m.start(), t[max(0, m.start() - k // 3):m.start() + k]))
                print('·')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'mk':
        mk()
    elif a[0] == 'find':
        find(a[1], int(a[2]) if len(a) > 2 else 1)
    elif a[0] == 'show':
        show(a[1], a[2], int(a[3]) if len(a) > 3 else 600, int(a[4]) if len(a) > 4 else 5)
