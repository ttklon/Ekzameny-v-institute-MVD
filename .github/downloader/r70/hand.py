#!/usr/bin/env python3
"""Строки, написанные руками (корневой README, строка 3 и две оговорки реестра), — пересчёт по manifest_r70.json. Запуск: python3 hand.py (после place.py и до place.py docs)."""
import json, os, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
man = json.load(open(os.path.join(HERE, 'manifest_r70.json'), encoding='utf-8'))
c = collections.Counter(m['cat'] for m in man)
lec = sum(1 for m in man if m['cat'] == 'old' and m.get('kind') == 'лекция'); oth = sum(1 for m in man if m['cat'] == 'old' and 'Лекции ОрЮИ' in m['rel']) - lec
new = sum(1 for m in man if m['cat'] in ('sci', 'lit'))
ed = c['old'] - lec - oth
cov = open(os.path.join(ROOT, 'Деятельность Госавтоинспекции/2. Источники/Обеспеченность вопросов источниками.md'), encoding='utf-8').read()
def num(label):
    m = re.search(r'\| %s \| (\d+) \|' % re.escape(label), cov); return int(m.group(1)) if m else None
only = num('Только нормативные акты и судебная практика (учебных и научных материалов программа не нашла)')
tail = ('30.11.2026 сделан новый сбор литературы и актов другими способами, по правилу пользователя «литература не старше 2020 года, акты только действующие»: '
        '%d изданий 2020–2022 годов, %d лекции ОрЮИ МВД России 2022 года, %d статей 2020–2022 годов (всё это лежит отдельно, в папке `4. Научные материалы (с 2023 года)/Издания 2020–2022 годов (сверить с действующими актами)`: '
        'по этим материалам учат строение темы, а нормы берут только из действующих актов), %d статей и %d издание 2023 года и новее, %d действующих актов. '
        'Издания 2014–2019 годов, статьи 2018–2019 годов и четыре акта, утратившие силу (приказы МВД России № 685, № 608, № 1156, № 58), положенные 30.11.2026, в тот же день убраны.' % (ed, lec, c['oart'], c['art'], new, c['npa']))
assert only is not None
tail += ' Учебный или научный материал привязан к %d вопросам из 849 (до нового сбора — к 430); только акты и судебная практика — у %d вопросов.' % (849 - only, only)
p = os.path.join(ROOT, 'README.md'); L = open(p, encoding='utf-8').read().split('\n')
i = [k for k, l in enumerate(L) if l.startswith('| `Деятельность Госавтоинспекции` |')][0]
j = L[i].find('30.11.2026 сделан новый сбор'); rest = L[i][j:]; k = rest.find('; к вопросам источники привязаны'); assert k > 0
L[i] = L[i][:j] + tail.rstrip('.') + rest[k:]; open(p, 'w', encoding='utf-8').write('\n'.join(L))
p = os.path.join(ROOT, 'Деятельность Госавтоинспекции/2. Источники/Реестр источников.md'); L = open(p, encoding='utf-8').read().split('\n')
j = L[2].find('30.11.2026 сделан новый сбор'); assert j > 0
L[2] = L[2][:j] + tail + ' Всё это описано в разделе «Новый сбор литературы и актов» ближе к концу файла; числа в разделах этапов 1–5 оставлены прежними.'
for k, l in enumerate(L):
    if l.startswith('- Издания старше 2023 года — не брались по условию этапа.') or l.startswith('- Издания и статьи старше 2023 года — не брались по условию этапа.'):
        L[k] = re.sub(r'\(Взяты позднее, 30\.11\.2026[^)]*\)', '(Позднее, 30.11.2026, взяты издания и статьи 2020–2022 годов; они лежат отдельно — раздел «Новый сбор литературы и актов». Старше 2020 года в базе ничего нет.)', l)
open(p, 'w', encoding='utf-8').write('\n'.join(L))
print(tail)
