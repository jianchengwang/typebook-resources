#!/usr/bin/env python3
"""Build the original everyday game levels as ordinary official dictionaries."""
import argparse
import json
import re
from import_hf_readers import ROOT, apply_plan, json_bytes, require, sha256, transaction_directory
from manifest_io import finish_manifest, load_manifest

SOURCE = 'tools/game_dictionaries.json'
CATALOG = 'catalogs/dictionaries.json'
PROFILE = 'profiles/default.json'
SUMMARY = 'catalogs/summary.json'
TITLES = 'tools/dictionary_titles.json'
LOCALES = {'en', 'zh-CN', 'ja'}
LEVEL = re.compile(r'[a-z]+(?:-[a-z]+)*')
WORD = re.compile(r'[a-z]+')

def label(text, maximum):
    return isinstance(text, str) and 0 < len(text) <= maximum and text.strip() == text and not any(ord(c) < 32 for c in text)

def build(root):
    def read(path):
        return json.loads((root / path).read_text())
    source = read(SOURCE)
    require(source.get('schema_version') == 1 and 1 <= len(source['levels']) <= 16, 'Invalid level series')
    previous = read(CATALOG)
    old_levels = {row['id']: row for row in previous if row.get('game_level', {}).get('series') == 'everyday'}
    other = [row for row in previous if row['id'] not in old_levels]
    used_ids = {row['legacy_id'] for row in other}
    seen_slugs, all_words, rows, output = set(), set(), [], {}
    titles = read(TITLES)
    for source_row in source['levels']:
        number, slug, names, entries = (source_row[k] for k in ('id', 'slug', 'title', 'entries'))
        require(type(number) is int and 850100 <= number <= 850199 and number not in used_ids, f'Invalid id: {number}')
        used_ids.add(number)
        key = f'dict:{number}'
        prior = old_levels.pop(key, None)
        require(isinstance(slug, str) and LEVEL.fullmatch(slug) and slug not in seen_slugs and
                (not prior or prior['game_level']['slug'] == slug), 'Invalid or changed slug: ' + str(slug))
        seen_slugs.add(slug)
        require(set(names) == LOCALES and all(label(v, 90) for v in names.values()), 'Invalid level titles')
        require(8 <= len(entries) <= 16, 'A level needs 8 to 16 words')
        words = []
        for name, en, zh, ja, example in entries:
            require(isinstance(name, str) and WORD.fullmatch(name) and len(name) <= 10 and name not in all_words,
                    f'Invalid or duplicate word: {name}')
            require(all(label(v, 120) for v in (en, zh, ja)), f'Invalid translations: {name}')
            require(label(example, 120) and re.search(r'\b'+re.escape(name)+r'\b', example, re.I), f'Invalid example: {name}')
            all_words.add(name)
            words.append(dict(name=name, trans=[zh], trans_en=en, trans_ja=ja, example=example))
        payload = json_bytes(words)
        path = f'dictionaries/game-levels/{slug}.json'
        body = dict(path=path, sha256=sha256(payload), bytes=len(payload))
        row = dict(id=key, legacy_id=number, name=names['en'], title_i18n=names, word_count=len(words),
                   difficulty='easy', revision=prior['revision'] if prior else 1, license_status='typebook-original',
                   game_level=dict(version=1, series='everyday', slug=slug), body=body)
        if prior and row != prior:
            row['revision'] += 1
        titles['dictionaries'][key] = names
        rows.append(row)
        output[path] = payload
    require(not old_levels, 'A published level cannot be silently removed')
    first_course = next((i for i, row in enumerate(other) if row.get('practice', {}).get('series')), len(other))
    combined = other[:first_course] + rows + other[first_course:]
    summary = read(SUMMARY)
    summary.update(dictionaries=len(combined), dictionary_entries=sum(row['word_count'] for row in combined))
    profile = read(PROFILE)
    profile['dictionaries'] = [row['id'] for row in combined]
    profile['files'] = sorted(set(profile['files']) | set(output))
    output.update({CATALOG: json_bytes(combined), TITLES: json_bytes(titles), SUMMARY: json_bytes(summary)})
    profile['payload_bytes'] = sum(len(output[p]) if p in output else (root / p).stat().st_size for p in profile['files'])
    output[PROFILE] = json_bytes(profile)

    manifest = load_manifest(root)
    inventory = {row['path']: row for row in manifest['files']}
    paths = {row['body']['path'] for row in rows}
    for path in {*output, SOURCE, 'tools/game_dictionaries.py', 'docs/game-dictionaries.md', 'tests/test_dictionary_titles.py'}:
        data = output[path] if path in output else (root / path).read_bytes()
        record = inventory.setdefault(path, dict(path=path))
        record.update(bytes=len(data), sha256=sha256(data))
        if path in paths:
            record.update(category='dictionary', content_type='application/json',
                          source=dict(kind='typebook-original', import_id='everyday-game-levels', provenance=SOURCE))
        else:
            record.setdefault('category', 'documentation' if path.endswith('.md') else 'tooling')
            record.setdefault('content_type', {'.md':'text/markdown','.py':'text/x-python'}.get('.'+path.split('.')[-1], 'application/json'))
    if previous != combined:
        manifest['revision'] = '2026-12-25-everyday-game-dictionaries'
    manifest.update(counts=summary, files=list(inventory.values()))
    finish_manifest(manifest, output)
    return output

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    require(not transaction_directory(ROOT).exists(), 'Unfinished resource import')
    plan = build(ROOT)
    changed = [p for p, data in plan.items() if not (ROOT / p).exists() or data != (ROOT / p).read_bytes()]
    if args.check:
        require(not changed, 'Rebuild differs: ' + str(changed))
    else:
        apply_plan(ROOT, plan, changed)
    print(json.dumps(dict(changed=changed)))
