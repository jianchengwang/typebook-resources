#!/usr/bin/env python3
"""Build course materials, companion dictionaries and the official catalog offline."""
import argparse
import json
import re

from import_hf_readers import (ROOT, apply_plan, body_ref, json_bytes, require,
                               resource_files, safe_path, sha256, transaction_directory)
from manifest_io import finish_manifest, load_manifest
import learning_series as courses
import course_catalog
import ngsl_course

SUPPORT = {'tools/rebuild_first_readers.py', 'tests/test_first_readers.py', 'docs/first-readers.md'}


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


def make_plan(root):
    def read(path):
        return json.loads((root / path).read_text(encoding='utf-8'))

    previous = read('catalogs/books.json')
    series, study, generated, paired, support, revision = courses.assemble(root, validate_check)
    originals = courses.align_revisions(series, previous)
    books = series + originals
    previous_dicts = read('catalogs/dictionaries.json')
    dictionaries = courses.align_revisions(study, previous_dicts) + study
    index, sessions = course_catalog.build(root, series, study, generated)
    spoken = next(c for c in index if c['mode'] == 'speaking')
    course_import = f"{spoken['slug']}-v{spoken['revision']}"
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
    for book in series:
        titles['books'][book['id']] = book['title_i18n']
    summary = read('catalogs/summary.json')
    summary.update(courses=len(index), speaking_lessons=sum(c['lesson_count'] for c in index if c['mode'] == 'speaking'),
                   vocabulary_lessons=sum(c['lesson_count'] for c in index if c['mode'] == 'vocabulary'),
                   vocabulary_headwords=sum(c['vocabulary']['count'] for c in index if c['mode'] == 'vocabulary'),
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
    profile['files'] = sorted(set(profile['files']) | paired | sessions)
    profile['payload_bytes'] = sum(len(outputs[p]) if p in outputs else safe_path(root, p).stat().st_size
                                   for p in profile['files'])
    outputs['profiles/default.json'] = json_bytes(profile)

    manifest = load_manifest(root)
    recorded = {f['path']: f for f in manifest['files']}
    actual = {p.relative_to(root).as_posix() for p in resource_files(root)}
    actual |= generated.keys()
    require(not set(recorded) - actual, 'Missing recorded files')
    extra = actual - set(recorded) - SUPPORT - paired - support
    require(not extra, 'Unexpected new files: ' + str(sorted(extra)))
    files = []
    for path in sorted(actual):
        disk = safe_path(root, path)
        require(not disk.is_symlink(), 'Symlinked resource: ' + path)
        data = outputs[path] if path in outputs else disk.read_bytes()
        item = dict(recorded.get(path, {}))
        if path not in paired and path not in outputs and item.get('category') in ('book', 'dictionary'):
            require(sha256(data) == item['sha256'], 'Unrelated payload modified: ' + path)
        item.update(body_ref(path, data))
        if not item.get('content_type'):
            item['content_type'] = {'.txt': 'text/plain', '.svg': 'image/svg+xml', '.json': 'application/json',
                                    '.py': 'text/x-python', '.md': 'text/markdown', '.csv': 'text/csv'}[disk.suffix]
        item.setdefault('category', 'documentation' if path.startswith('docs/') else 'tooling')
        if path == course_catalog.CATALOG:
            item.update(category='catalog')
        if path in sessions and path.startswith(course_catalog.SPEAKING):
            item.update(category='course', source={'kind': 'typebook-original', 'import_id': course_import,
                                                   'provenance': course_catalog.SPEAKING + 'about.json'})
        elif path == ngsl_course.PACK:
            item.update(category='course', source={'kind':'adapted-ngsl', 'import_id':'ngsl-1.2-course',
                                                   'provenance':'docs/ngsl-course.md'})
        elif path == ngsl_course.COVER:
            item.update(category='course', source={'kind':'typebook-original', 'import_id':'ngsl-1.2-course',
                                                   'provenance':'docs/ngsl-course.md'})
        elif path in sessions:
            item.update(category='course', source={'kind': 'typebook-original', 'import_id': courses.SERIES,
                                                   'provenance': courses.SOURCE})
        if path in paired:
            item.update(category='dictionary' if path.startswith('dictionaries/') else 'book',
                        source={'kind': 'typebook-original', 'import_id': courses.SERIES,
                                'provenance': courses.SOURCE})
        files.append(item)
    if (books != previous or dictionaries != previous_dicts or
            recorded.get(course_catalog.CATALOG, {}).get('sha256') != sha256(generated[course_catalog.CATALOG])):
        previous_course = next((c for c in read(course_catalog.CATALOG) if c['slug'] == ngsl_course.SLUG), None)
        current_course = next(c for c in index if c['slug'] == ngsl_course.SLUG)
        manifest['revision'] = ngsl_course.REVISION if current_course != previous_course else revision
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
