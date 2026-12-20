"""Check authored practice words against locally supplied NGSL 1.2 research CSVs.

See docs/learning-series.md for sources and attribution. No downloads and no runtime dependency.
"""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

FILES = {
    'NGSL_12_stats.csv': '2098bab8955a120a9766c6282a51d7d578c6cb0a7d946600d2ffb73ba25a0b44',
    'NGSL_12_lemmatized_for_research.csv': 'd814f2a0a3c61479a2c5ad037661719a0cc6e7dbcde31f181b54f12d0f1e11a4',
    'NGSL-Spoken_12_stats.csv': '07708940c50a07cac4f507fd1e87bdd50081d7b87713a66a99beb3c8c4d11ac8',
    'NGSL-Spoken_12_lemmatized_for_research.csv': '1fcf504b7d37fd29dd8d9d1b317b668ef2bdc76010d39c3ecc36d4b574e43877',
}


def rows(folder, name):
    data = (folder / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != FILES[name]:
        raise ValueError(f'{name} differs from the referenced research file')
    for fields in csv.reader(data.decode('utf-8-sig').splitlines()):
        if fields and fields[0] and not fields[0].startswith('#'):
            yield [value.lower().strip() for value in fields if value.strip()]


def word_forms(folder, series, limit=None):
    stats = rows(folder, series + '_12_stats.csv')
    next(stats)
    # The spoken file isn't sorted by rank and includes a headword with no numeric rank.
    heads = {r[0] for r in stats if limit is None or r[1].isdigit() and int(r[1]) <= limit}
    forms = set(heads)
    for row in rows(folder, series + '_12_lemmatized_for_research.csv'):
        if row[0] in heads:
            forms.update(row)
    return forms


def report(folder, targets):
    words = Counter(w.lower() for w in targets)
    general = word_forms(folder, 'NGSL')
    spoken = word_forms(folder, 'NGSL-Spoken')
    print(f'{sum(words.values())} word slots, {len(words)} distinct written forms')
    for label, reference in [('NGSL', general), ('NGSL first 1000', word_forms(folder, 'NGSL', 1000)),
                             ('NGSL-S', spoken), ('Either', general | spoken)]:
        hits = words.keys() & reference
        count = sum(words[word] for word in hits)
        print(f'{label}: {count} slots ({count/sum(words.values()):.1%}), {len(hits)} different forms')
    print('Outside both:', ', '.join(sorted(words.keys() - general - spoken)) or 'none')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Directory with the four original reference files')
    parser.add_argument('--study', action='store_true', help='Also check readings and individual words in dialogue phrases')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    units = [json.loads(path.read_text()) for path in sorted((root / 'courses/everyday-speaking').glob('unit-*.json'))]
    print('Speaking course: two highlighted words per lesson')
    report(args.folder, (word['en'] for unit in units for lesson in unit['lessons'] for word in lesson['words']))
    if args.study:
        texts = {path.stem: json.loads(path.read_text()) for path in sorted((root / 'tools/series').glob('*.json'))}
        print('Reading courses: one highlighted word per lesson')
        report(args.folder, (lesson['drills'][0]['name'] for lessons in texts.values() for lesson in lessons))
        print('Reading courses: added lessons only')
        report(args.folder, (lesson['drills'][0]['name'] for slug, lessons in texts.items()
                             for lesson in lessons[18 if slug == 'first-readers' else 12:]))
        dialogues = [json.loads(path.read_text()) for path in sorted((root / 'tools/dialogues').glob('*.json'))]
        print('Dialogue courses: word tokens in the two focus phrases only')
        report(args.folder, (token for lessons in dialogues for lesson in lessons for pair in lesson['pairs']
                             for token in re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*", pair['phrase']['en'])))
