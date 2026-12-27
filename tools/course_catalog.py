"""Publish a course index independently of the original reading and dictionary catalogs."""
import json
import re
import ngsl_course
from xml.etree import ElementTree

from import_hf_readers import body_ref, require, safe_path
from learning_series import localized, clean, SCENES, AUDIENCES, BANDS, SOURCE

CATALOG = 'catalogs/courses.json'
SPEAKING = 'courses/everyday-speaking/'
SUPPORT = ngsl_course.SUPPORT | {'tools/course_catalog.py', 'tools/check_speaking_vocabulary.py',
           'tests/test_course_catalog.py', SPEAKING + 'about.json'}


def ordered_units(sections):
    require(isinstance(sections, list) and sections, 'Missing course sections')
    result = []
    for section in sections:
        require(isinstance(section, dict) and localized(section.get('title')) and localized(section.get('goal'))
                and isinstance(section.get('units'), list) and section['units']
                and all(type(n) is int for n in section['units']), 'Invalid course section')
        result.extend(section['units'])
    require(result == list(range(1, len(result) + 1)), 'Course units must be consecutive and in order')
    return result


def appears_in(expression, lines):
    return any(re.search(r'\b' + re.escape(expression) + r'\b', line['en'], re.I) for line in lines)


def validate_unit(unit, number):
    lessons = unit.get('lessons')
    require(unit.get('unit') == number and localized(unit.get('title')) and
            isinstance(lessons, list) and len(lessons) == 6, f'Invalid speaking unit {number}')
    for i, lesson in enumerate(lessons, 1):
        context = f'unit {number} lesson {i}'
        require(lesson.get('number') == (number-1)*6+i and localized(lesson.get('title')),
                'Invalid title or order in ' + context)
        lines, phrase, task = lesson.get('dialogue'), lesson.get('phrase'), lesson.get('task')
        require(isinstance(lines, list) and len(lines) == 8 and isinstance(task, dict)
                and set(task) == {'prompt', 'cue', 'model'}, 'Incomplete conversation in ' + context)
        for row in [*lines, *task.values()]:
            require(localized(row) and row['en'].isascii() and row['en'][0].isupper()
                    and row['en'][-1] in '.!?' and len(row['en'].split()) <= 26,
                    'Invalid line or translation in ' + context + ': ' + str(row))
        words = lesson.get('words')
        require(isinstance(words, list) and len(words) == 2 and all(
            localized(w) and re.fullmatch(r"[a-z]+", w['en']) and appears_in(w['en'], lines) for w in words)
            and words[0]['en'] != words[1]['en'], 'Expected two words from the dialogue in ' + context)
        require(localized(phrase) and clean(phrase['en'], 64) and phrase['en'].isascii()
                and ' ' in phrase['en'] and appears_in(phrase['en'], lines[1::2]),
            'Target phrase must occur in a learner line in ' + context)
        require(task['prompt']['en'] not in {line['en'] for line in lines[::2]}
                and task['model']['en'] not in {line['en'] for line in lines[1::2]},
                'Transfer task must differ from the script in ' + context)


def speaking_course(root):
    about = json.loads(safe_path(root, SPEAKING + 'about.json').read_text())
    require(about['slug'] == 'everyday-speaking' and type(about.get('revision')) is int and about['revision'] > 0
            and localized(about['title_i18n']) and
            localized(about['description_i18n']) and set(about['scenes']) <= set(SCENES)
            and about['audiences'] == ['adults'] and about['difficulty'] in BANDS, 'Invalid speaking course')
    path = SPEAKING + 'cover.svg'
    cover = safe_path(root, path).read_bytes()
    require(ElementTree.fromstring(cover).tag == '{http://www.w3.org/2000/svg}svg', 'Missing speaking cover')
    files, units, titles, prompts, conversations = {path}, [], [], set(), set()
    for i in ordered_units(about.get('sections')):
        source = f'{SPEAKING}unit-{i:02}.json'
        data = safe_path(root, source).read_bytes()
        unit = json.loads(data)
        validate_unit(unit, i)
        files.add(source)
        focus = [[*(word['en'] for word in lesson['words']), lesson['phrase']['en']] for lesson in unit['lessons']]
        units.append({'unit': i, 'title': unit['title'], 'focus': focus, 'body': body_ref(source, data)})
        for lesson in unit['lessons']:
            titles.append(lesson['title'])
            prompts.add(lesson['task']['prompt']['en'].lower())
            conversations.add(tuple(line['en'].lower() for line in lesson['dialogue']))
    require(len(prompts) == len(conversations) == len(titles)
            and all(len({t[lang] for t in titles}) == len(titles) for lang in titles[0]),
            'Duplicate scenario, title or transfer prompt')
    return {
        'id': 'course:' + about['slug'], **about, 'mode': 'speaking', 'stages': {'adults': 2},
        'lesson_count': len(titles), 'titles': titles, 'units': units, 'cover': body_ref(path, cover),
    }, files


def chapter_pack(root, row):
    """The course downloader needs a single verified request, even on long books."""
    chapters = []
    for ch in row['chapters']:
        data = safe_path(root, ch['body']['path']).read_bytes()
        require(body_ref(ch['body']['path'], data) == ch['body'], 'Chapter mismatch in ' + row['id'])
        chapters.append({
            'content': data.decode(), 'study_lesson': ch['chapter_number'],
            **{k: ch[k] for k in ('title', 'title_i18n', 'reading_check', 'additional_checks') if k in ch},
            **({'first_reader_level': ch['practice']['first_reader_level']} if 'practice' in ch else {}),
        })
    return (json.dumps(chapters, ensure_ascii=False, separators=(',', ':')) + '\n').encode()


def study_materials(root, slug, book, dictionary, titles, sections, generated, files):
    order = ordered_units(sections)
    require(len(order) * 6 == len(titles), 'Missing lessons in ' + slug)
    require(all(len({t[lang] for t in titles}) == len(titles) for lang in titles[0]),
            'Repeated lesson title in ' + slug)
    for section in sections:
        task = section.get('task')
        require(isinstance(task, dict) and set(task) == {'prompt', 'model'}
                and all(localized(v) and v['en'].isascii() for v in task.values())
                and task['model']['en'][-1] in '.?!', 'Missing stage challenge in ' + slug)
    ref = dictionary['body']
    data = generated.get(ref['path'])
    if data is None:
        data = safe_path(root, ref['path']).read_bytes()
    require(body_ref(ref['path'], data) == ref, 'Dictionary mismatch in ' + slug)
    words = json.loads(data)
    size = 3 if book else 6
    require(len(words) == size * len(titles) == dictionary['word_count'], 'Unmatched entries in ' + slug)
    focus = []
    for n, title in enumerate(titles):
        rows = words[n*size:(n+1)*size]
        require(all(v['study']['lesson'] == n+1 and v['study']['title_i18n'] == title for v in rows),
                'Wrong exercise order in ' + slug)
        focus.append([rows[0]['name'], rows[1 if book else 3]['name']])
    info = {'dictionary': ref, 'title_i18n': dictionary['title_i18n'], 'focus': focus}
    if book:
        path = f'courses/readings/{slug}.json'
        generated[path] = chapter_pack(root, book)
        files.add(path)
        info['chapters'] = body_ref(path, generated[path])
        info['lengths'] = [ch['word_count'] for ch in book['chapters']]
        if slug == 'first-readers':
            info['levels'] = [ch['practice']['first_reader_level'] for ch in book['chapters']]
    return info


def build(root, books, dictionaries, generated=None):
    if generated is None:
        generated = {}
    config = json.loads(safe_path(root, SOURCE).read_text())
    curriculum = {c['slug']: c['sections'] for c in config['books'] + config['dialogues']}
    spoken, files = speaking_course(root)
    vocabulary, packs = ngsl_course.build(root, generated)
    files |= packs
    result = [spoken, vocabulary]
    lookup = {row['id']: row for row in dictionaries}
    for row in [*books, *(d for d in dictionaries if d['practice'].get('dialogue'))]:
        guide = row['practice']
        slug = row['source']['path'].split('/')[-1].split('.')[0]
        if guide.get('series'):
            companion = lookup.get(guide['paired_id'])
            require(companion and companion['practice']['paired_id'] == row['id']
                    and companion['word_count'] == 3 * len(row['chapters']), 'Invalid course pair ' + slug)
            links = {'book_id': row['id'], 'dictionary_id': companion['id']}
            titles = [ch['title_i18n'] for ch in row['chapters']]
            mode = 'paired'
        else:
            links = {'dictionary_id': row['id']}
            titles = [lesson['title'] for lesson in json.loads(safe_path(root, row['source']['path']).read_text())]
            mode = 'dialogue'
        sections = curriculum[slug]
        materials = study_materials(root, slug, row if mode == 'paired' else None, lookup[links['dictionary_id']],
                                    titles, sections, generated, files)
        stages = {a: step + (2 if a == 'adults' else 0) for a, step in guide.get('stages', {}).items()}
        result.append({
            'id': 'course:' + slug, 'slug': slug, 'mode': mode, **links,
            'title_i18n': row['title_i18n'], 'description_i18n': row['description_i18n'],
            'audiences': guide['audiences'], 'scenes': guide['scenes'], 'difficulty': guide['difficulty'],
            'stages': stages, 'lesson_count': len(titles), 'titles': titles, 'cover': row['cover'],
            'sections': sections, 'materials': materials,
            'revision': row['revision'], 'license_status': row['license_status'],
        })
    require(len({c['id'] for c in result}) == len(result), 'Duplicate course slug')
    require({c['dictionary_id'] for c in result if 'dictionary_id' in c} == set(lookup), 'Unlisted dictionary')
    for age in AUDIENCES:
        steps = [c['stages'][age] for c in result if age in c['stages']]
        require(sorted(steps) == list(range(1, len(steps)+1)), 'Gap in course path for ' + age)
    return result, files
