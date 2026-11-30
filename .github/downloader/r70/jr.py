# -*- coding: utf-8 -*-
"""Обход профильных журналов на cyberleninka.ru по выпускам (не поиском по словам): все статьи выпусков с 2023 года.
Адрес журнала берётся со страницы известной статьи этого журнала. Запуск: python3 jr.py <таблица> <каталог для образцов страниц>"""
import sys, re, html, time, subprocess, os
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
out, dbg = sys.argv[1], sys.argv[2]
os.makedirs(dbg, exist_ok=True)
SEED = [l.rstrip('\n').split('\t') for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'jr_seed.tsv'), encoding='utf-8') if l.strip()]
strip = lambda t: ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', t or '')).split())
def get(u):
    r = subprocess.run(['curl', '-sS', '-L', '--compressed', '--connect-timeout', '15', '--max-time', '60', '-A', UA, '-H', 'Accept-Language: ru-RU,ru;q=0.9', u], capture_output=True)
    time.sleep(1.2)
    return r.stdout.decode('utf-8', 'replace')
seen_j = set(); rows = 0
with open(out, 'w', encoding='utf-8') as f:
    for name, art in SEED:
        slug = art
        if art.startswith('/article/') or art.startswith('http'):
            p = get(art if art.startswith('http') else 'https://cyberleninka.ru' + art)
            m = re.search(r'href="/journal/n/([^"?#]+)', p)
            if not m:
                f.write('\t'.join(('ЖУРНАЛ НЕ НАЙДЕН', name, art, strip(p)[:200])) + '\n'); continue
            slug = m.group(1)
        if slug in seen_j:
            continue
        seen_j.add(slug)
        jp = get('https://cyberleninka.ru/journal/n/' + slug)
        open(os.path.join(dbg, slug[:60] + '.journal.html'), 'w', encoding='utf-8').write(jp[:300000])
        issues = []
        for m in re.finditer(r'href="(/journal/n/%s\?i=(\d+))"[^>]*>(.*?)</a>' % re.escape(slug), jp, re.S):
            issues.append((m.group(1), strip(m.group(3))))
        # год выпуска: в подписи ссылки или в ближайшем заголовке перед ней
        years = {}
        for m in re.finditer(r'href="(/journal/n/%s\?i=\d+)"' % re.escape(slug), jp):
            back = jp[max(0, m.start() - 3000):m.start()]
            ys = re.findall(r'(?<!\d)(20[012]\d)(?!\d)', strip(back))
            years[m.group(1)] = ys[-1] if ys else ''
        f.write('\t'.join(('ЖУРНАЛ', name, slug, 'выпусков: %d' % len(issues))) + '\n')
        done = set(); first = True
        for href, label in issues:
            if href in done:
                continue
            done.add(href)
            y = re.search(r'20[012]\d', label)
            y = y.group(0) if y else years.get(href, '')
            if y and int(y) < 2023:
                continue
            ip = get('https://cyberleninka.ru' + href.replace('&amp;', '&'))
            if first:
                open(os.path.join(dbg, slug[:60] + '.issue.html'), 'w', encoding='utf-8').write(ip[:300000]); first = False
            head = re.search(r'<h1[^>]*>(.*?)</h1>', ip, re.S)
            head = strip(head.group(1)) if head else ''
            sub = re.search(r'<title[^>]*>(.*?)</title>', ip, re.S)
            sub = strip(sub.group(1)) if sub else ''
            got = set()
            for m in re.finditer(r'<a[^>]*href="(/article/n/[^"]+)"[^>]*>(.*?)</a>', ip, re.S):
                if m.group(1) in got:
                    continue
                got.add(m.group(1))
                f.write('\t'.join(('СТАТЬЯ', name, y, label, sub[:120], m.group(1), strip(m.group(2))[:400])) + '\n'); rows += 1
            f.flush()
print('журналов: %d, статей: %d' % (len(seen_j), rows))
