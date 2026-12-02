"""Чтение текстов актов и судебной практики из папки «2. Источники» при подготовке и сверке ответов.

Тексты PDF извлекаются один раз в /tmp/<код> (gai -> /tmp/g, sb -> /tmp/s); после перезапуска песочницы
кэш создаётся заново: python .github/answers/tools/gsrc.py mk [gai|sb]

Примеры:
  python .github/answers/tools/gsrc.py "196-ФЗ" art 25 6000        # статья 25 (не более 6000 знаков)
  python .github/answers/tools/gsrc.py "196-ФЗ" art 23.1           # статья с индексом (в тексте «Статья 231.»)
  python .github/answers/tools/gsrc.py "№ 711" p 11 4000           # пункт 11 (берётся последнее вхождение)
  python .github/answers/tools/gsrc.py "№ 1090 О Правилах" grep "2\\.3\\.1\\. " 900
  python .github/answers/tools/gsrc.py refs .github/answers/gai/q011-020_часть1.txt 11   # ссылки ответа 11

Особенности извлечённых текстов: надстрочные индексы сливаются с номером (п. 2¹ -> «21.», ст. 23¹ -> «Статья 231.»);
пометки «(В редакции …)» убираются, пометки «(Дополнение …)» остаются — по ним видно, что норма ещё не вступила в силу.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DISC = {"gai": ("Деятельность Госавтоинспекции", "/tmp/g"),
        "sb": ("Обеспечение собственной безопасности органов внутренних дел", "/tmp/s")}
CODE = os.environ.get("GSRC", "gai")


def mk(code="gai"):
    import pymupdf
    name, out = DISC[code]
    os.makedirs(out, exist_ok=True)
    n = 0
    for pat in ("1. Нормативные правовые акты/*/*.pdf", "2. Судебная практика/*/*.pdf"):
        for f in glob.glob(os.path.join(ROOT, name, "2. Источники", pat)):
            dst = os.path.join(out, os.path.basename(f)[:-4] + ".txt")
            if os.path.exists(dst):
                continue
            try:
                doc = pymupdf.open(f)
                open(dst, "w", encoding="utf-8").write("\n".join(p.get_text() for p in doc))
                n += 1
            except Exception as e:  # noqa
                print("ERR", f, e)
    print("извлечено:", n, "всего:", len(glob.glob(out + "/*.txt")))


def find(key, code=None):
    out = DISC[code or CODE][1]
    fs = [f for f in glob.glob(out + "/*.txt") if key in os.path.basename(f)]
    assert len(fs) == 1, (key, [os.path.basename(f)[:90] for f in fs][:8])
    return fs[0]


_cache = {}


def load(key, code=None, keep=False):
    k = (key, code or CODE, keep)
    if k in _cache:
        return _cache[k]
    t = open(find(key, code), encoding="utf-8").read()
    t = re.sub(r"Стр\. ?\d+ из \d+", " ", t)
    t = re.sub(r"\s+", " ", t)
    if not keep:
        t = re.sub(r" Действи[ея] [^.()]{0,120}может быть изменено или исключено в отношении участников "
                   r"экспериментального правового режима в сфере цифровых инноваций[^\"]{0,260}\"Об экспериментальных "
                   r"правовых режимах в сфере цифровых инноваций в Российской Федерации\"\.?", "", t)
        t = re.sub(r"\((?:Пункт|Подпункт|Абзац|Часть|Статья|Наименование|Раздел|Глава|Примечани[ея])?[^()]{0,40}?"
                   r"[Вв] редакции [^()]{0,600}?\)", "", t)
        t = re.sub(r"\s+", " ", t)
    _cache[k] = t
    return t


def _num(n):
    n = str(n)
    return [re.escape(n), re.escape(n.replace(".", "")), re.escape(n.replace(".", "-"))]


def art(key, n, lim=6000, code=None):
    """Текст статьи N закона или кодекса (последнее вхождение заголовка)."""
    t = load(key, code)
    ms = []
    for v in _num(n):
        ms = [m.start() for m in re.finditer(r"Статья %s\.? (?=[А-ЯA-Z(\d«\"])" % v, t)]
        if ms:
            break
    if not ms:
        return "НЕТ статьи %s в %s" % (n, key)
    i = ms[-1] if len(ms) > 1 and len(t[ms[0]:ms[1]]) < 400 else ms[0]
    m = re.search(r" Статья \d+[\d.\-]*\.? (?=[А-ЯA-Z(«\"])", t[i + 10:])
    j = i + 10 + m.start() if m else len(t)
    return t[i:j][:lim]


def pt(key, n, lim=4000, code=None, which=-1):
    """Текст пункта N акта с нумерованными пунктами (по умолчанию последнее вхождение)."""
    t = load(key, code)
    ms = []
    for v in _num(n):
        ms = [m.start() for m in re.finditer(r"(?<![\d№]) %s\. (?=[А-ЯA-Z(«\"])" % v, t)]
        if ms:
            break
    if not ms:
        return "НЕТ пункта %s в %s" % (n, key)
    i = ms[which]
    m = re.search(r" \d+(?:\.\d+)*\. (?=[А-Я(«\"])", t[i + 5:])
    j = i + 5 + m.start() if m else len(t)
    return t[i:j][:lim]


def show(t, pat, n=800, all=False, before=0):
    ms = list(re.finditer(pat, t))
    if not ms:
        print("НЕТ:", pat)
        return
    for m in (ms if all else ms[:1]):
        print(t[max(0, m.start() - before):m.start() + n])
        print("-")


def answers(path):
    s = open(path, encoding="utf-8").read()
    res = {}
    for q in re.split(r"(?m)^# Вопрос ", s)[1:]:
        res[int(q.split(".")[0])] = q
    return res


def refs(path, num):
    """Строки ответа со ссылками: чтобы сверять каждую ссылку с текстом акта."""
    q = answers(path)[int(num)]
    for i, line in enumerate(q.split("\n")):
        if "//" in line:
            print("%3d| %s" % (i, line))


def stats(path):
    for n, q in sorted(answers(path).items()):
        print(n, "слов", len(q.split()), "подразделов", len(re.findall(r"(?m)^## ", q)),
              "пунктов", len(re.findall(r"(?m)^\s*- ", q)), "опр.", len(re.findall(r"(?m)^> ", q)),
              "итог", q.count("!! "), "ссылок", len(re.findall(r"//[^/]+//", q)))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "mk":
        mk(a[1] if len(a) > 1 else "gai")
    elif a[0] == "refs":
        refs(a[1], a[2])
    elif a[0] == "stats":
        for p in a[1:]:
            stats(p)
    elif a[1] == "art":
        for n in a[2].split(","):
            print(art(a[0], n, int(a[3]) if len(a) > 3 else 6000))
            print("=====")
    elif a[1] == "p":
        for n in a[2].split(","):
            print(pt(a[0], n, int(a[3]) if len(a) > 3 else 4000))
            print("=====")
    elif a[1] == "grep":
        show(load(a[0]), a[2], int(a[3]) if len(a) > 3 else 800, all=True, before=int(a[4]) if len(a) > 4 else 0)
    elif a[1] == "head":
        print(load(a[0])[:int(a[2]) if len(a) > 2 else 1500])


def conv(key, n, k=800, w=None, mx=2):
    """Статья международного договора: вхождения «Статья N», за которыми идёт текст, а не оглавление."""
    t = load(key)
    out = []
    for m in re.finditer(r'(?i:Статья) %s(?![\d.-])' % re.escape(str(n)), t):
        nxt = t[m.end():m.end() + 45]
        if re.search(r'(?i)статья|^\s*,|^\s*\d+\.\d', nxt):
            continue
        x = t[m.start():m.start() + 30000]
        if w:
            i = x.find(w)
            x = x[max(0, i):]
        out.append(x[:k])
    for x in out[:mx]:
        print(x)
        print('·')
    if not out:
        print('НЕТ ст.', n, 'в', key)


def qmap(a, b, base='Деятельность Госавтоинспекции/2. Источники'):
    """Печатает акты и учебные материалы, сопоставленные вопросам a..b в картах соответствия."""
    import io as _io, re as _re, os as _os
    for fn, tag in (('Нормативные правовые акты по вопросам.md', 'НПА'), ('2. Судебная практика/Судебная практика по вопросам.md', 'СП'), ('Учебные и научные материалы по вопросам.md', 'УЧ')):
        p = _os.path.join(base, fn)
        if not _os.path.exists(p):
            print('нет файла', fn); continue
        s = _io.open(p, encoding='utf-8').read()
        for n in range(a, b + 1):
            m = _re.search(r'\n\*\*%d\. ' % n, s)
            if not m:
                print(tag, n, '— нет'); continue
            e = s.find('\n**', m.end()); blk = s[m.end():e if e > 0 else m.end() + 3000]
            items = [x.strip()[2:] for x in blk.split('\n') if x.strip().startswith('- ')]
            print('%s %d: %s' % (tag, n, ' ¦ '.join(i[:110] for i in items)))


def spt(key, n, mx=9000):
    """Пункт n акта со сквозной нумерацией пунктов (Стратегия № 841 и подобные): от ' n. А' до ' n+1. А'."""
    S = load(key)
    ms = [m.start() for m in re.finditer(r' %d\. [А-ЯЁ]' % n, S)]
    ms2 = [m.start() for m in re.finditer(r' %d\. [А-ЯЁ]' % (n + 1), S)]
    for a in ms:
        b = [x for x in ms2 if x > a]
        if b and b[0] - a < mx:
            return S[a:b[0]].strip()
    return S[ms[-1]:ms[-1] + 1500].strip() if ms else '??'
