#!/usr/bin/env python3
"""Apply the teacher's ICT answer key to data.json.

Usage:
  python3 tools/ikt_key.py --docx "key.docx"          # Word key (the table we sent to the teacher)
  python3 tools/ikt_key.py "В1 13 D" "В2 19 E"         # single answers, any number
  python3 tools/ikt_key.py --text answers.txt          # same lines, one per line
  add --dry-run to only show what would change.

Letters are the TEACHER's letters (as on the teacher's sheet / in the Word key).
Answers the teacher confirmed or changed lose the "Спорно" mark.
"""
import json, re, sys, argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data.json'
SUBJECT = 'ИКТ'
LETTERS = 'ABCDEF'
CYR = str.maketrans('АВСДЕавсде', 'ABCDEabcde')

# Teacher letter -> option index on the site, where the site differs from the teacher sheet.
# V1 Q10: on the teacher sheet C was "Спецификой подключения По занимаемой территории"
# (two options merged); the site splits it, so C -> "По занимаемой территории", D -> "Составом компьютеров".
SPECIAL = {(1, 10): {'A': 0, 'B': 1, 'C': 3, 'D': 4}}


def site_index(v, n, letter, q):
    if (v, n) in SPECIAL:
        m = SPECIAL[(v, n)]
        if letter not in m:
            raise ValueError(f'В{v} №{n}: у учителя нет буквы {letter}')
        return m[letter]
    i = LETTERS.index(letter)
    if i >= len(q['options']):
        raise ValueError(f'В{v} №{n}: буквы {letter} нет, вариантов {len(q["options"])}')
    return i


LINE = re.compile(r'(?:[ВвBb]\s*|вариант\s*)?([12])\s*[-/.,:№\s]+\s*(\d{1,2})\s*[-—:.,)\s]+\s*([A-FА-Еa-fа-е])\b', re.I)


def parse_lines(lines):
    out = []
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        m = LINE.search(s)
        if not m:
            print(f'  не понял строку: {s!r}')
            continue
        v, n, L = int(m.group(1)), int(m.group(2)), m.group(3).translate(CYR).upper()
        out.append((v, n, L))
    return out


def parse_docx(path):
    from docx import Document  # pip install python-docx
    doc = Document(path)
    out = []
    for tbl in doc.tables:
        for row in tbl.rows:
            cells = [c.text.strip() for c in row.cells]
            # layout: [n, letter, text, ?, gap, n, letter, text, ?]
            for off, v in ((0, 1), (5, 2)):
                if len(cells) > off + 1 and cells[off].isdigit() and cells[off + 1]:
                    L = cells[off + 1].translate(CYR).upper()[:1]
                    if L in LETTERS:
                        out.append((v, int(cells[off]), L))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('answers', nargs='*')
    ap.add_argument('--docx')
    ap.add_argument('--text')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    items = []
    if a.docx:
        items += parse_docx(a.docx)
    if a.text:
        items += parse_lines(Path(a.text).read_text(encoding='utf-8').splitlines())
    items += parse_lines(a.answers)
    if not items:
        sys.exit('Нет ответов. Пример: python3 tools/ikt_key.py "В1 13 D"')

    data = json.loads(DATA.read_text(encoding='utf-8'))
    topics = data[SUBJECT]
    changed, confirmed, errors = [], [], []
    for v, n, L in items:
        try:
            q = topics[v - 1]['questions'][n - 1]
            i = site_index(v, n, L, q)
        except (IndexError, ValueError) as e:
            errors.append(str(e) if isinstance(e, ValueError) else f'В{v} №{n}: нет такого вопроса')
            continue
        was_doubt = 'Спорно' in q.get('ex', '')
        if i != q['correct']:
            changed.append((v, n, LETTERS[q['correct']], L, q['options'][q['correct']], q['options'][i]))
            q['correct'] = i
            q['ex'] = 'Ответ по ключу учителя.'
        elif was_doubt:
            confirmed.append((v, n, L, q['options'][i]))
            q['ex'] = 'Подтверждено учителем. ' + q['ex'].replace('Спорно: ', '').replace('Спорно, но ', '')

    print(f'Получено ответов: {len(items)}')
    print(f'Изменено: {len(changed)}')
    for v, n, old, new, ot, nt in changed:
        print(f'  В{v} №{n}: было {old} ({ot[:50]}) -> стало {new} ({nt[:50]})')
    print(f'Подтверждено спорных: {len(confirmed)}')
    for v, n, L, t in confirmed:
        print(f'  В{v} №{n}: {L} ({t[:50]})')
    if errors:
        print('Ошибки:')
        for e in errors:
            print('  ' + e)
    left = [(t['name'], k + 1) for t in topics for k, q in enumerate(t['questions']) if 'Спорно' in q.get('ex', '')]
    print(f'Осталось спорных: {len(left)} {left}')

    if a.dry_run:
        print('dry-run: data.json не изменён')
        return
    DATA.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    print('data.json обновлён')


if __name__ == '__main__':
    main()
