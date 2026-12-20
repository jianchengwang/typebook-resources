"""Build reading, typing and dialogue courses from editorial sources."""
import json
import re
from xml.etree import ElementTree

from import_hf_readers import body_ref, json_bytes, require, safe_path

SERIES = 'typebook-learning-series-v1'
SOURCE = 'tools/reading_series.json'
SUPPORT = {SOURCE, 'tools/learning_series.py', 'tests/test_learning_series.py', 'docs/learning-series.md'}
AUDIENCES = ('children', 'teens', 'college', 'adults')
SCENES = ('stories', 'family', 'daily', 'conversation', 'school', 'campus', 'travel', 'writing', 'work')
BANDS = {'graded': 'easy', 'beginner': 'easy', 'intermediate': 'medium', 'advanced': 'hard'}
KINDS = ('word', 'chunk', 'sentence')
LANGUAGES = ('en', 'zh-CN', 'ja')


def clean(value, limit=256):
    return (isinstance(value, str) and 0 < len(value) <= limit and value.strip() == value
            and value.isprintable())


def localized(value):
    return isinstance(value, dict) and set(value) == set(LANGUAGES) and all(clean(x) for x in value.values())


def phrase_in_line(phrase, line):
    """Allow a sentence-opening capital to drop, but preserve names and the pronoun I."""
    if re.search(r"\bi\b", phrase):
        return False
    for match in re.finditer(r'\b' + re.escape(phrase) + r'\b', line, re.I):
        original = match.group()
        if phrase == original:
            return True
        initial = match.start() == 0 or line[:match.start()].endswith(('. ', '? ', '! '))
        if initial and phrase == original[0].lower() + original[1:]:
            return True
    return False


def entries(drills, title, lesson, text):
    require(isinstance(drills, list) and len(drills) == 3, 'Expected a word, chunk and sentence')
    for row in drills:
        require(isinstance(row, dict) and set(row) == {'name', 'zh-CN', 'ja'}
                and all(clean(x) for x in row.values()), 'Invalid translations: ' + str(lesson))
    word, chunk, sentence = [d['name'] for d in drills]
    require(re.fullmatch("[a-z]+(?:['-][a-z]+)*", word) and ' ' in chunk and chunk.isascii()
            and re.search(r'\b' + re.escape(word) + r'\b', chunk, re.I)
            and phrase_in_line(chunk, sentence)
            and len(chunk) < len(sentence) - 1, 'Broken exercise progression: ' + str(drills))
    require(sentence in text and re.match('[A-Z]', sentence) and sentence[-1] in '.?!'
            and 3 <= len(sentence.split()) <= 18, 'Practice sentence absent or unsuitable: ' + sentence)
    return [{
        'name': d['name'], 'trans': [d['zh-CN']], 'trans_ja': d['ja'],
        **({'example': sentence} if kind != 'sentence' else {}),
        'study': {'lesson': lesson, 'kind': kind, 'title_i18n': title},
    } for d, kind in zip(drills, KINDS)]


def dialogue_entries(lessons, slug):
    require(isinstance(lessons, list) and lessons and len(lessons) % 6 == 0, 'Expected complete dialogue units: ' + slug)
    result = []
    turns = ('phrase', 'lead', 'reply')
    for number, lesson in enumerate(lessons, 1):
        context = f'{slug} lesson {number}'
        title = lesson.get('title')
        pairs = lesson.get('pairs')
        require(lesson.get('lesson') == number and localized(title)
                and isinstance(pairs, list) and len(pairs) == 2, 'Invalid dialogue lesson: ' + context)
        for pair in pairs:
            require(isinstance(pair, dict) and set(pair) == set(turns)
                    and all(localized(x) and x['en'].isascii() for x in pair.values()),
                    'Missing dialogue text or translation: ' + context)
            phrase, lead, reply = [pair[key]['en'] for key in turns]
            require(' ' in phrase and phrase_in_line(phrase, lead)
                    and len(phrase) < len(lead) - 1, 'Missing phrase in dialogue: ' + context)
            require(all(s[0].isupper() and s[-1] in '.?!' and 2 <= len(s.split()) <= 18 for s in (lead, reply)),
                    'Invalid dialogue line: ' + context)
            for turn in turns:
                item = pair[turn]
                result.append({
                    'name': item['en'], 'trans': [item['zh-CN']], 'trans_ja': item['ja'],
                    **({'example': lead} if turn != 'lead' else {}),
                    'study': {'lesson': number, 'kind': 'chunk' if turn == 'phrase' else 'sentence',
                              'turn': turn, 'title_i18n': title},
                })
    require(len({row['name'].casefold() for row in result}) == len(result), 'Repeated exercise in ' + slug)
    return result


def dialogue_dictionary(root, course, number, support, payloads, generated):
    slug, audiences, scenes = course['slug'], course['audiences'], course['scenes']
    require(number == course['number'] and re.fullmatch('[a-z]+(?:-[a-z]+)*', slug), 'Invalid dialogue ID')
    require(audiences and set(audiences) <= set(AUDIENCES) and scenes and set(scenes) <= set(SCENES)
            and course['difficulty'] in BANDS, 'Invalid dialogue guide: ' + slug)
    titles, descriptions = course['title_i18n'], course['description_i18n']
    require(localized(titles) and localized(descriptions), 'Missing locale: ' + slug)
    source = f'tools/dialogues/{slug}.json'
    require(source not in support, 'Duplicate dialogue course: ' + slug)
    support.add(source)
    lessons = json.loads(safe_path(root, source).read_text(encoding='utf-8'))
    words = dialogue_entries(lessons, slug)
    cover_path, dict_path = [f'dictionaries/dialogues/{slug}.{ext}' for ext in ('svg', 'json')]
    cover = safe_path(root, cover_path).read_bytes()
    require(ElementTree.fromstring(cover).tag == '{http://www.w3.org/2000/svg}svg', 'Missing SVG: ' + slug)
    payloads.update({cover_path, dict_path})
    generated[dict_path] = json_bytes(words)
    public_id = 840000 + number
    return {
        'id': f'dict:{public_id}', 'legacy_id': public_id, 'revision': 1, 'license_status': 'typebook-original',
        'source': {'import_id': SERIES, 'path': source}, 'cover': body_ref(cover_path, cover),
        'name': titles['en'], 'title_i18n': titles, 'difficulty': BANDS[course['difficulty']],
        'description': descriptions['en'], 'description_i18n': descriptions, 'word_count': len(words),
        'practice': {'dialogue': True, 'audiences': audiences, 'scenes': scenes, 'difficulty': course['difficulty'],
                     'lesson_count': len(lessons), 'not_cefr_tested': True},
        'body': body_ref(dict_path, generated[dict_path]),
    }


def first_reader_checks(lesson, number, count):
    level = lesson.get('level')
    additional = lesson.get('additional_checks')
    # Start with three six-story levels. Each themed unit then revisits
    # the three reading lengths, two independent stories per level.
    expected = (number - 1) // 6 + 1 if number <= 18 else (number - 1) % 6 // 2 + 1
    require(type(level) is int and 1 <= level <= 3 and level == expected,
            f'Invalid reading level for story {number}')
    low, high = {1: (45, 105), 2: (120, 195), 3: (225, 345)}[level]
    require(low <= count <= high, f'Story {number} outside reading band')
    require(isinstance(additional, list) and len(additional) == 2, f'Missing checks for story {number}')
    return {'additional_checks': additional, 'practice': {'first_reader_level': level, 'not_cefr_tested': True}}


def assemble(root, validate_check):
    config = json.loads(safe_path(root, SOURCE).read_text(encoding='utf-8'))
    require(config['schema_version'] == 1 and clean(config['revision']), 'Unknown course format')
    books, dictionaries, generated = [], [], {}
    payloads, support = set(), set(SUPPORT)
    courses = config['books']
    slugs = {c['slug'] for c in courses}
    require(len(slugs) == len(courses) and courses[0]['slug'] == 'first-readers', 'Duplicate or missing series')
    paths = config['paths']
    require(set(paths) == set(AUDIENCES), 'Missing age group')
    for audience, sequence in paths.items():
        expected = {c['slug'] for c in courses if audience in c['audiences']}
        require(set(sequence) == expected and len(expected) == len(sequence) and sequence,
                'Unordered or missing book in ' + audience)
    all_checks, all_bodies = set(), set()

    for number, course in enumerate(courses):
        slug, audiences, scenes = course['slug'], course['audiences'], course['scenes']
        require(number == course['number'] and re.fullmatch('[a-z]+(?:-[a-z]+)*', slug), 'Invalid series ID')
        require(audiences and set(audiences) <= set(AUDIENCES) and scenes and set(scenes) <= set(SCENES)
                and course['difficulty'] in BANDS, 'Invalid study guide: ' + slug)
        require(localized(course['title_i18n']) and localized(course['description_i18n']), 'Missing locale: ' + slug)
        series_id = 830000 + number
        book_id, dict_id = f'book:{series_id}', f'dict:{series_id}'
        folder = 'books/learning-series/' + slug
        source = f'tools/series/{slug}.json'
        support.add(source)
        lessons = json.loads(safe_path(root, source).read_text(encoding='utf-8'))
        require(0 < len(lessons) < 100 and len(lessons) % 6 == 0, 'Incomplete reading units: ' + slug)
        chapters, words = [], []
        for i, lesson in enumerate(lessons, 1):
            path = f'{folder}/chapters/{i:03}.txt'
            require(lesson['number'] == i and type(lesson['number']) is int, 'Unordered lesson: ' + path)
            payloads.add(path)
            title = lesson['title_i18n']
            text = safe_path(root, path).read_bytes().decode('ascii')
            require(localized(title) and text.isascii() and '\r' not in text and text == text.strip() + '\n'
                    and all(line.strip() == line for line in text.splitlines()) and text.count('"') % 2 == 0,
                    'Invalid title or chapter text: ' + path)
            count = len(re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*", text))
            extra = {}
            if slug == 'first-readers':
                extra = first_reader_checks(lesson, i, count)
            else:
                require(120 <= count <= 300, 'Chapter length outside reading band: ' + path)
            checks = [lesson['reading_check'], *extra.get('additional_checks', [])]
            for check in checks:
                validate_check(check, text)
                require(check['question'] not in all_checks, 'Repeated question: ' + path)
                all_checks.add(check['question'])
            require(text not in all_bodies, 'Repeated story: ' + path)
            all_bodies.add(text)
            words.extend(entries(lesson['drills'], title, i, text))
            chapter = series_id * 100 + i
            chapters.append({
                'id': f'chapter:{chapter}', 'legacy_id': chapter, 'book_id': series_id, 'chapter_number': i,
                'title': title['en'], 'title_i18n': title, 'word_count': count, 'revision': 1,
                'body': body_ref(path, text.encode('utf-8')), 'reading_check': checks[0], **extra,
            })
        require(len({row['name'].casefold() for row in words}) == len(words), 'Repeated exercise in ' + slug)
        cover_path = folder + '/cover.svg'
        cover = safe_path(root, cover_path).read_bytes()
        require(ElementTree.fromstring(cover).tag == '{http://www.w3.org/2000/svg}svg', 'Missing SVG: ' + slug)
        payloads.add(cover_path)
        guide = {'series': True, 'lesson_count': len(lessons), 'audiences': audiences,
                 'scenes': scenes, 'difficulty': course['difficulty'],
                 'stages': {a: paths[a].index(slug) + 1 for a in audiences}, 'not_cefr_tested': True}
        shared = {'legacy_id': series_id, 'revision': 1, 'license_status': 'typebook-original',
                  'source': {'import_id': SERIES, 'path': source}, 'cover': body_ref(cover_path, cover)}
        titles = course['title_i18n']
        books.append({
            'id': book_id, **shared, 'title': titles['en'], 'title_i18n': titles, 'author': 'TypeBook',
            'description': course['description_i18n']['en'], 'description_i18n': course['description_i18n'],
            'practice': {**guide, 'paired_id': dict_id},
            'tags': json.dumps(['english-learning', 'learning-series', *audiences, *scenes, 'typing-practice']),
            'word_count': sum(c['word_count'] for c in chapters), 'chapter_count': len(chapters),
            'chapters': chapters,
        })
        dict_path = f'dictionaries/learning-series/{slug}.json'
        payloads.add(dict_path)
        generated[dict_path] = json_bytes(words)
        name = {'en': titles['en'] + ' · Words in Context', 'zh-CN': titles['zh-CN'] + ' · 词句练习',
                'ja': titles['ja'] + '・語句と例文'}
        descriptions = {
            'en': f'{len(chapters)} lessons from {titles["en"]}. Practice a word, a phrase and a complete sentence in each lesson.',
            'zh-CN': f'配合《{titles["zh-CN"]}》的 {len(chapters)} 课练习。每课从单词、词块练到原文短句。',
            'ja': f'『{titles["ja"]}』に沿った全{len(chapters)}課。単語、フレーズ、本文の一文を順に練習します。',
        }
        dictionaries.append({
            'id': dict_id, **shared, 'name': name['en'], 'title_i18n': name, 'difficulty': BANDS[course['difficulty']],
            'description': descriptions['en'], 'description_i18n': descriptions,
            'practice': {**guide, 'paired_id': book_id}, 'word_count': len(words),
            'body': body_ref(dict_path, generated[dict_path]),
        })
    for number, course in enumerate(config['dialogues']):
        dictionaries.append(dialogue_dictionary(root, course, number, support, payloads, generated))
    return books, dictionaries, generated, payloads, support, config['revision']


def align_revisions(rows, existing):
    """Keep public identifiers stable and bump only changed rows, including chapter-only edits."""
    old = {b['id']: b for b in existing if b.get('source', {}).get('import_id') == SERIES}
    require(old.keys() <= {b['id'] for b in rows}, 'Removing a published course is unsupported')
    for row in rows:
        previous = old.get(row['id'])
        if not previous:
            continue
        require(row['source']['path'] == previous['source']['path'], 'Published course ID has changed')
        if 'chapters' in row:
            before = previous['chapters']
            require(len(before) <= len(row['chapters']), 'Published lessons may only be appended')
            for chapter, prior in zip(row['chapters'], before):
                require(chapter['id'] == prior['id'] and chapter['body']['path'] == prior['body']['path'],
                        'Published chapter identity changed')
                chapter['revision'] = prior['revision']
                if chapter != prior:
                    chapter['revision'] += 1
        row['revision'] = previous['revision']
        if row != previous:
            row['revision'] += 1
    return [r for r in existing if r['id'] not in old]
