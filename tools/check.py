#!/usr/bin/env python3
"""Sanity check of data.json before publishing. Exit code 1 on any problem."""
import json, sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data.json'
EXPECTED = {'Социология': 125, 'Философия': 250, 'Казахский язык': 175, 'Психология': 100,
            'Английский язык': 150, 'ИКТ': 100, 'Политология': 101,
            'Программирование No Code / Low Code': 141}

d = json.loads(DATA.read_text(encoding='utf-8'))
bad = []
for subj, n in EXPECTED.items():
    if subj not in d:
        bad.append(f'нет предмета {subj}')
        continue
    total = sum(len(t['questions']) for t in d[subj])
    if total != n:
        bad.append(f'{subj}: вопросов {total}, ожидалось {n}')
for subj, topics in d.items():
    for t in topics:
        for k, q in enumerate(t['questions'], 1):
            where = f'{subj} / {t["name"][:30]} №{k}'
            if not q.get('q') or len(q.get('options', [])) < 2:
                bad.append(f'{where}: пустой вопрос или мало вариантов')
            elif not (0 <= q['correct'] < len(q['options'])):
                bad.append(f'{where}: correct вне вариантов')
            elif any(not o for o in q['options']):
                bad.append(f'{where}: пустой вариант')
print({k: sum(len(t['questions']) for t in v) for k, v in d.items()})
if bad:
    print('ПРОБЛЕМЫ:')
    for b in bad:
        print('  ' + b)
    sys.exit(1)
print('OK')
