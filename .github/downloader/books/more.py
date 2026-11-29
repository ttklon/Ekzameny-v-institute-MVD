# -*- coding: utf-8 -*-
"""Добор статей 2023 года и новее под вопросы, для которых привязка (byq.py) не нашла ни одного материала.
Дисциплины: «Деятельность Госавтоинспекции» (g), «Обеспечение собственной безопасности органов внутренних дел» (s).
Команды:
  queries  — запросы к cyberleninka.ru по каждому вопросу без материалов (cyber_q2_<d><n>.txt) и задания на поиск (shards/r50_*);
  select   — отбор статей по результатам поиска (cyber2_<d><n>.tsv): название и аннотация сравниваются с вопросом, не более двух статей на вопрос;
             пишет cyber_<d>_selected2.json и задания на загрузку (shards/r51_*);
  place    — проверка и раскладка загруженных файлов (.work/art2) в «Статьи», дополнение manifest_sci.json.
После place: python3 sci_place.py registry; python3 byq.py g s."""
import os, re, sys, json, math, hashlib, collections
HERE = os.path.dirname(os.path.abspath(__file__)); DL = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(DL))
sys.path.insert(0, HERE)
import byq
NSH = {'g': 3, 's': 3}           # на сколько заданий делится поиск
PER_Q = 2                        # статей на один вопрос
T_SEL = 0.42                     # порог сходства названия и аннотации с вопросом
GEN = [(r'подразделени\w+ собственной безопасности', 'органов внутренних дел'), (r'сотрудник\w* подразделени\w+ собственной безопасности', 'сотрудников органов внутренних дел')]
LEAD = re.compile(r'^(судебная практика|практика судов|позиции? (конституционного|верховного) суда( российской федерации)?|разъяснения пленума верховного суда( российской федерации)?)\s+(по (делам|искам|спорам|жалобам|вопросам)\s+)?(о|об|по)?\s*', re.I)
def uncovered(d):
    qs, parts = byq.questions(d); have = {x['q'] for x in json.load(open(os.path.join(HERE, 'byq_%s.json' % d), encoding='utf-8'))}
    return [q for q in qs if q['n'] not in have], qs
def query(text):
    """Поисковый запрос из вопроса: тема до двоеточия, без скобок и вводных слов, не длиннее 12 слов."""
    t = byq.head(text); t = re.sub(r'[«»"]', '', t); t = re.sub(r'\s+', ' ', t).strip(' .')
    t = LEAD.sub('', t)
    w = t.split()
    if len(w) > 12:
        cut = ' '.join(w[:12]); m = max(cut.rfind(','), cut.rfind('.'))
        t = cut[:m] if m > 40 else cut
    t = t.strip(' ,.;—–-')
    while re.search(r'\s(и|в|во|на|с|со|по|или|а|к|о|об|от|для|при|их|его|как|за|у|из)$', t, re.I): t = t.rsplit(' ', 1)[0].strip(' ,.;—–-')
    return t
def queries():
    for d in 'gs':
        unc, qs = uncovered(d); rows = []
        for q in unc:
            a = query(q['text']); v = [a]
            if d == 's':
                b = a
                for pat, rep in GEN[::-1]: b = re.sub(pat, rep, b, flags=re.I)
                if b != a: v.append(b)
            if d == 'g' and not re.search(r'дорожн|транспорт|водител|госавтоинспекц|автомобил|пешеход', a, re.I): v = [a + ' Госавтоинспекция дорожное движение']
            if d == 's' and not re.search(r'сотрудник|внутренних дел|полици|собственной безопасности|мвд|должностн|служб|коррупц', a, re.I): v = [a + ' сотрудники органов внутренних дел']
            for x in v: rows.append('%d\t%s' % (q['n'], x))
        n = NSH[d]; per = (len(rows) + n - 1) // n
        for i in range(n):
            lf = 'cyber_q2_%s%d.txt' % (d, i + 1); open(os.path.join(HERE, lf), 'w', encoding='utf-8').write('\n'.join(rows[i * per:(i + 1) * per]) + '\n')
            open(os.path.join(DL, 'shards', 'r50_cyb_%s%d.tsv' % (d, i + 1)), 'w', encoding='utf-8').write('cybersearch\t.github/downloader/books/%s#15\t.github/downloader/books/cyber2_%s%d.tsv\n' % (lf, d, i + 1))
        print(d, 'вопросов без материалов', len(unc), 'из', len(qs), '; запросов', len(rows), '; заданий', n)
if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'queries': queries()
    elif cmd == 'select': select()
    elif cmd == 'place': place()
    else: print(__doc__)
