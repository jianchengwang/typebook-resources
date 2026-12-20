#!/usr/bin/env python3
"""Build First Readers, graded reading collections and companion dictionaries offline."""
import argparse
import json
import re
from xml.etree import ElementTree

from import_hf_readers import (ROOT, apply_plan, body_ref, json_bytes, require,
                               resource_files, safe_path, sha256, transaction_directory)
from manifest_io import finish_manifest, load_manifest
import learning_series as courses
import course_catalog

SERIES = 'typebook-first-readers-v1'
SOURCE = 'tools/first_readers.json'
SUPPORT = {SOURCE, 'tools/rebuild_first_readers.py', 'tests/test_first_readers.py', 'docs/first-readers.md'}
LENGTHS = {1: (15, 35), 2: (40, 65), 3: (75, 115)}


def label(text, maximum=256):
    return (isinstance(text, str) and 0 < len(text) <= maximum
            and text.strip() == text and text.isprintable())


def validate_check(check, text):
    require(isinstance(check, dict) and set(check) == {'question', 'choices', 'answer', 'evidence', 'vocabulary'},
            'Invalid reading check')
    choices = check['choices']
    require(label(check['question'], 160) and check['question'].endswith('?'), 'Invalid question')
    require(isinstance(choices, list) and len(choices) == 3 and all(label(c, 100) for c in choices)
            and len({c.casefold() for c in choices}) == 3, 'Invalid choices')
    require(type(check['answer']) is int and 0 <= check['answer'] < 3, 'Invalid answer')
    require(label(check['evidence']) and check['evidence'] in text, 'Evidence is missing from the chapter')
    word = check['vocabulary']
    require(isinstance(word, dict) and set(word) == {'term', 'meaning'}, 'Invalid vocabulary')
    term = word['term']
    require(label(term, 48) and re.fullmatch(r"[a-z]+(?:[ '-][a-z]+)*", term)
            and re.search(r'\b' + re.escape(term) + r'\b', check['evidence'], re.IGNORECASE),
            'Vocabulary must appear in the quoted line')
    meanings = word['meaning']
    require(isinstance(meanings, dict) and set(meanings) == {'en', 'zh-CN', 'ja'}
            and all(label(v, 140) for v in meanings.values()), 'Missing word meaning')


def read_series(root, config):
    require(config['schema_version'] == 1 and config['books'], 'Empty or unknown First Readers edition')
    books, files = [], set()

    def payload(path):
        file = safe_path(root, path)
        require(not file.is_symlink() and path not in files, 'Invalid or repeated file: ' + path)
        files.add(path)
        return file.read_bytes()

    for source in config['books']:
        number, slug, level = source['number'], source['slug'], source['level']
        require(type(number) is int and 1 <= number <= 9999, 'Invalid book number')
        require(re.fullmatch(r'[a-z]+(?:-[a-z]+)*', slug), 'Invalid book slug')
        require(type(level) is int and level in LENGTHS, 'Invalid level')
        for field in ('title_i18n', 'description_i18n'):
            translations = source[field]
            require(set(translations) == {'en', 'zh-CN', 'ja'} and all(label(v) for v in translations.values()),
                    'Missing or invalid translations: ' + slug)
        folder = 'books/first-readers/' + slug
        cover_path = folder + '/cover.svg'
        cover = payload(cover_path)
        require(ElementTree.fromstring(cover).tag == '{http://www.w3.org/2000/svg}svg', 'Missing SVG')
        book_id = 820000 + number
        chapters = []
        require(len(source['chapters']) == 3, 'Expected three chapters: ' + slug)
        for i, row in enumerate(source['chapters'], 1):
            path = f'{folder}/chapters/{i:03}.txt'
            data = payload(path)
            text = data.decode('utf-8')
            require(text.isascii() and '\r' not in text and text.strip() + '\n' == text
                    and all(line == line.strip() for line in text.splitlines()), 'Check text: ' + path)
            count = len(re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*", text))
            low, high = LENGTHS[level]
            require(low <= count <= high, 'Word count outside reading band: ' + path)
            require(label(row['title']), 'Missing chapter title: ' + path)
            validate_check(row['reading_check'], text)
            chapter_id = book_id * 100 + i
            chapters.append({
                'id': f'chapter:{chapter_id}', 'legacy_id': chapter_id, 'book_id': book_id,
                'chapter_number': i, 'title': row['title'], 'word_count': count, 'revision': 1,
                'body': body_ref(path, data), 'reading_check': row['reading_check'],
            })
        books.append({
            'id': f'book:{book_id}', 'legacy_id': book_id, 'title': source['title_i18n']['en'],
            'title_i18n': source['title_i18n'], 'author': 'TypeBook',
            'description': source['description_i18n']['en'], 'description_i18n': source['description_i18n'],
            'tags': '["english-learning", "childrens-stories", "first-readers", "typing-practice"]',
            'practice': {'first_reader_level': level, 'not_cefr_tested': True},
            'word_count': sum(c['word_count'] for c in chapters), 'chapter_count': len(chapters),
            'revision': 1, 'license_status': 'typebook-original',
            'source': {'import_id': SERIES, 'path': SOURCE}, 'cover': body_ref(cover_path, cover),
            'chapters': chapters,
        })
    require(len({b['id'] for b in books}) == len(books), 'Duplicate First Reader ID')
    return books, files


def make_plan(root):
    def read(path):
        return json.loads((root / path).read_text(encoding='utf-8'))

    config = read(SOURCE)
    readers, payloads = read_series(root, config)
    previous = read('catalogs/books.json')
    existing = {b['id']: b for b in previous if b.get('source', {}).get('import_id') == SERIES}
    require(existing.keys() <= {b['id'] for b in readers}, 'Removing a published reader is unsupported')
    for book in readers:
        old = existing.get(book['id'])
        if old:
            require(old['cover']['path'] == book['cover']['path'], 'A book ID cannot change source')
            for chapter, before in zip(book['chapters'], old['chapters']):
                chapter['revision'] = before['revision']
                if chapter != before:
                    chapter['revision'] += 1
            book['revision'] = old['revision']
            if book != old:
                book['revision'] += 1

    series, study, generated, paired, support, revision = courses.assemble(root, readers, validate_check)
    # Preserve existing catalog order and keep the compatibility anthology last.
    originals = courses.align_revisions(series, [b for b in previous if b['id'] not in existing])
    books = readers + series + originals
    previous_dicts = read('catalogs/dictionaries.json')
    dictionaries = courses.align_revisions(study, previous_dicts) + study
    index, sessions = course_catalog.build(root, series, study)
    generated[course_catalog.CATALOG] = json_bytes(index)
    support |= course_catalog.SUPPORT | {course_catalog.CATALOG} | sessions
    dict_titles = read('tools/dictionary_titles.json')
    for dictionary in study:
        dict_titles['dictionaries'][dictionary['id']] = dictionary['title_i18n']
    all_books = books + read('catalogs/standalone-readers.json')
    chapters = [c for b in all_books for c in b['chapters']]
    for rows in (all_books, chapters, dictionaries):
        require(len({row['id'] for row in rows}) == len(rows), 'Public or archive ID collision')
    titles = read('tools/book_titles.json')
    for book in readers + series:
        titles['books'][book['id']] = book['title_i18n']
    summary = read('catalogs/summary.json')
    summary.update(courses=len(index), speaking_lessons=sum(c['lesson_count'] for c in index if c['mode'] == 'speaking'),
                   books=len(books), dictionaries=len(dictionaries),
                   dictionary_entries=sum(d['word_count'] for d in dictionaries),
                   chapters=sum(b['chapter_count'] for b in books),
                   stored_chapter_payloads=len({c['body']['path'] for c in chapters}))
    outputs = {'catalogs/books.json': json_bytes(books), 'catalogs/summary.json': json_bytes(summary),
               'tools/book_titles.json': json_bytes(titles),
               'tools/dictionary_titles.json': json_bytes(dict_titles),
               'catalogs/dictionaries.json': json_bytes(dictionaries), **generated}
    profile = read('profiles/default.json')
    profile['books'] = [b['id'] for b in books]
    profile['dictionaries'] = [d['id'] for d in dictionaries]
    profile['courses'] = [c['id'] for c in index]
    profile['files'] = sorted(set(profile['files']) | payloads | paired | sessions)
    profile['payload_bytes'] = sum(len(outputs[p]) if p in outputs else safe_path(root, p).stat().st_size
                                   for p in profile['files'])
    outputs['profiles/default.json'] = json_bytes(profile)

    manifest = load_manifest(root)
    recorded = {f['path']: f for f in manifest['files']}
    actual = {p.relative_to(root).as_posix() for p in resource_files(root)}
    actual |= generated.keys()
    require(not set(recorded) - actual, 'Missing recorded files')
    extra = actual - set(recorded) - payloads - SUPPORT - paired - support
    require(not extra, 'Unexpected new files: ' + str(sorted(extra)))
    files = []
    for path in sorted(actual):
        disk = safe_path(root, path)
        require(not disk.is_symlink(), 'Symlinked resource: ' + path)
        data = outputs[path] if path in outputs else disk.read_bytes()
        item = dict(recorded.get(path, {}))
        if path not in payloads | paired and path not in outputs and item.get('category') in ('book', 'dictionary'):
            require(sha256(data) == item['sha256'], 'Unrelated payload modified: ' + path)
        item.update(body_ref(path, data))
        if not item.get('content_type'):
            item['content_type'] = {'.txt': 'text/plain', '.svg': 'image/svg+xml', '.json': 'application/json',
                                    '.py': 'text/x-python', '.md': 'text/markdown'}[disk.suffix]
        item.setdefault('category', 'documentation' if path.startswith('docs/') else 'tooling')
        if path == course_catalog.CATALOG:
            item.update(category='catalog')
        if path in sessions:
            item.update(category='course', source={'kind': 'typebook-original', 'import_id': 'everyday-speaking-v1',
                                                   'provenance': course_catalog.SPEAKING + 'about.json'})
        if path in payloads:
            item.update(category='book', source={'kind': 'typebook-original', 'import_id': SERIES, 'provenance': SOURCE})
        if path in paired:
            item.update(category='dictionary' if path.startswith('dictionaries/') else 'book',
                        source={'kind': 'typebook-original', 'import_id': courses.SERIES,
                                'provenance': courses.SOURCE})
        files.append(item)
    if (books != previous or dictionaries != previous_dicts or
            recorded.get(course_catalog.CATALOG, {}).get('sha256') != sha256(generated[course_catalog.CATALOG])):
        manifest['revision'] = revision
    manifest['catalogs']['courses'] = {'path': course_catalog.CATALOG}
    manifest.update(counts=summary, files=files)
    finish_manifest(manifest, outputs)
    return outputs


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    require(not transaction_directory(ROOT).exists(), 'Unfinished import. Use import_hf_readers.py --recover.')
    plan = make_plan(ROOT)
    changed = [p for p, data in plan.items() if not (ROOT / p).exists() or (ROOT / p).read_bytes() != data]
    if args.check:
        require(not changed, 'Rebuild differs: ' + str(changed))
    if args.write:
        apply_plan(ROOT, plan, changed)
    print(json.dumps({'changed': changed, 'counts': json.loads(plan['catalogs/summary.json'])}))
