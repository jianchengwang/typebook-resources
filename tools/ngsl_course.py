"""Compile the complete NGSL course from ordered, manually authored lesson rows."""
import csv
import hashlib
import json
import re
from xml.etree import ElementTree

from game_dictionaries import NGSL_ATTRIBUTION, official_ngsl
from import_hf_readers import body_ref, require, safe_path
from learning_series import clean, localized

SLUG = 'ngsl-core'
PREFIX = f'courses/{SLUG}/'
PACK = PREFIX + 'lessons.json'
COVER = PREFIX + 'cover.svg'
REVISION = '2026-12-27-ngsl-core'
SOURCES = ['tools/ngsl/' + name + '.txt' for name in ['001-035', '036-117', '118-199', '200-281', '282-288']]
SUPPLEMENT = 'tools/vocabulary_sources/SUP_lemmatized.csv'
SUPPLEMENT_SHA = 'd4750a7d4b94c696f0a4542fd215c0b0a78e25ca5d9def4e2342fed51847abde'
# The supplementary rows have positions for progress tracking but no frequency ranks.
SIZES = [10] * 280 + [9, 7, 6, 6, 9, 10, 7, 7]
OFFSETS = [sum(SIZES[:i]) for i in range(len(SIZES))]
SUPPORT = {SUPPLEMENT} | set(SOURCES) | {'tools/ngsl_course.py', 'tests/test_ngsl_course.py', 'docs/ngsl-course.md'}
ATTRIBUTION = {
    **NGSL_ATTRIBUTION,
    'supplement': 'https://www.newgeneralservicelist.com/s/SUP_lemmatized.csv',
    'changes': 'TypeBook used the NGSL 1.2 ranked and supplementary lists, normalized case, and wrote new explanations, '
               'contrasts, collocations, examples, translations and short readings. Course data is CC BY-SA 4.0.',
}


def label(en, zh, ja):
    return {'en': en, 'zh-CN': zh, 'ja': ja}


def contains(text, target):
    def normalized(value):
        return ' '.join(value.lower().replace('’', "'").split())
    return bool(re.search(r"(?<![a-z'])" + re.escape(normalized(target)) + r"(?![a-z'])", normalized(text)))


def parse_lessons(text, ranks, start=1):
    """Never silently renumber a published lesson or teach a substring as a complete word."""
    result = []
    current = None
    for line in text.splitlines():
        if not line:
            continue
        if line.startswith('@'):
            fields = line[1:].split('|')
            expected = start + len(result)
            require(len(fields) == 4 and fields[0] == str(expected) and localized(label(*fields[1:])),
                    f'Invalid NGSL lesson header {expected}: {line}')
            current = {'number': expected, 'title': label(*fields[1:]), 'words': [], 'paragraphs': []}
            result.append(current)
            continue
        require(current is not None, 'Word before first lesson')
        words = current['words']
        lesson = current['number']
        if line.startswith('>'):
            paragraph = line[1:]
            require(clean(paragraph, 1400) and '|' not in paragraph and len(re.findall(r'[.?!]', paragraph)) >= 2,
                    f'Incomplete NGSL paragraph at lesson {lesson}')
            current['paragraphs'].append(paragraph)
            continue
        position = OFFSETS[lesson-1] + len(words) + 1
        context = f'NGSL lesson {lesson}, position {position}'
        cells = line.split('|')
        require(len(cells) == 12 and all(clean(cell, 360) for cell in cells) and not current['paragraphs'],
                f'Invalid translation fields or row order at {context}: {line[:50]}')
        word, en, zh, ja, peer, pen, pzh, pja, chunk, sentence, cn, jp = cells
        require(position <= len(ranks) and (word.lower() if position <= 2809 else word) == ranks[position-1] and word.lower() != peer.lower(),
                f'Wrong headword or comparison at {context}: {word}, {peer}')
        require(2 <= len(chunk.split()) <= 7 and contains(chunk, word) and contains(sentence, chunk),
                f'Missing whole word or collocation at {context}: {chunk} / {sentence}')
        require(not sentence[0].islower() and sentence[-1] in '.?!’”"\'' and any(c.isalpha() for c in peer),
                f'Invalid comparison or sentence at {context}')
        words.append(dict(position=position, rank=position if position <= 2809 else None, word='I' if word == 'i' else word, meaning=label(en, zh, ja),
                          peer=peer, contrast=label(pen, pzh, pja), chunk=chunk, sentence=label(sentence, cn, jp)))
    for lesson in result:
        number = lesson['number']
        size = SIZES[number-1]
        require(len(lesson['words']) == size and size > 0 and 1 <= len(lesson['paragraphs']) <= 2,
                f'Incomplete NGSL lesson {number}')
        examples = {row['sentence']['en'] for row in lesson['words']}
        require(len(examples) == size and not any(s in examples for s in lesson['paragraphs']),
                f'Repeated example in NGSL lesson {number}')
        for row in lesson['words']:
            require(any(contains(p, row['word']) for p in lesson['paragraphs']),
                    f'Missing {row["word"]} in NGSL lesson {number} reading')
    return result


# The last two stages cover the remaining ranks and the unranked calendar and number words.
STAGES = [
    label('Build a sentence', '搭起句子骨架', '文の骨組みをつかむ'),
    label('Describe everyday life', '描述日常生活', '暮らしを表現する'),
    label('Explain a choice', '解释选择和原因', '選択と理由を伝える'),
    label('Work and travel', '工作与出行', '仕事と移動'),
    label('People and places', '人物与地点', '人と場所'),
    label('Compare ideas', '比较不同观点', '考えを比べる'),
    label('Read a short report', '读懂简短报道', '短い記事を読む'),
    label('Notice shades of meaning', '体会细微词义', '意味の違いに気づく'),
    label('Read independently', '独立阅读与复习', '一人で読み、復習する'),
]


def sections():
    rows = []
    for i, goal in enumerate(STAGES):
        first = i * 5 + 1
        end = 46 if i == len(STAGES)-1 else first + 4
        span = f'{(first-1)*60+1}–{min(end*60, 2809)}'
        rows.append(dict(units=list(range(first, end+1)), goal=goal,
                         title=label('Ranks ' + span, '词频 ' + span, '頻度順位 ' + span)))
    rows.append(dict(units=[47, 48], goal=label('Finish the list and practice dates and numbers',
                     '完成主表，练习日期与数字', '本編の仕上げと日付・数の練習'),
                     title=label('Ranks 2,761–2,809 + supplement', '词频 2,761–2,809 和补充词',
                                 '頻度順位 2,761–2,809 と補足語')))
    return rows


def build(root, generated):
    ranks = list(official_ngsl(root))
    supplement = safe_path(root, SUPPLEMENT).read_bytes()
    require(hashlib.sha256(supplement).hexdigest() == SUPPLEMENT_SHA, 'Changed NGSL supplement')
    ranks.extend(row[0] for row in csv.reader(supplement.decode().splitlines()))
    require(len(ranks) == 2861, 'NGSL core and supplement must cover 2,809 + 52 entries')
    lessons = []
    for path in SOURCES:
        first, last = map(int, path.split('/')[-1].split('.')[0].split('-'))
        group = parse_lessons(safe_path(root, path).read_text(encoding='utf-8'), ranks, first)
        require(first == len(lessons)+1 and len(group) == last-first+1, 'Incomplete source ' + path)
        lessons.extend(group)
    require(len(lessons) == 288 and [w['word'] for l in lessons for w in l['words']] ==
            ['I' if word == 'i' else word for word in ranks],
            'NGSL headwords and supplementary terms must match both source lists')
    require(len({w['sentence']['en'].lower() for l in lessons for w in l['words']}) == len(ranks),
            'Repeated NGSL example across lessons')
    require(len({w['chunk'].lower() for l in lessons for w in l['words']}) == len(ranks),
            'Repeated NGSL collocation across lessons')
    require(len({tuple(l['paragraphs']) for l in lessons}) == len(lessons), 'Duplicate NGSL passage')
    cover = safe_path(root, COVER).read_bytes()
    require(ElementTree.fromstring(cover).tag == '{http://www.w3.org/2000/svg}svg', 'Missing NGSL cover')
    pack = {'attribution': ATTRIBUTION, 'lessons': lessons}
    generated[PACK] = (json.dumps(pack, ensure_ascii=False, separators=(',', ':')) + '\n').encode()
    return {
        'id': 'course:' + SLUG, 'slug': SLUG, 'mode': 'vocabulary',
        'title_i18n': label('NGSL · Words in Context', 'NGSL 高频词系统课', 'NGSL 頻出語を文脈で学ぶ'),
        'description_i18n': label(
            'Study all 2,809 NGSL 1.2 words in frequency order and 52 extra words for dates and numbers. Compare related words, learn phrases and examples, then read a story using every word in the lesson.',
            '按词频学完 NGSL 1.2 全部 2,809 个词头，另有 52 个星期、月份和数字补充词。每课约 10 词，辨析用法，学习词块和例句，再读一篇用到本课所有词的短文。',
            'NGSL 1.2 の全 2,809 語を頻度順に学び、日付と数の補足 52 語も練習します。1 課約 10 語ずつ、関連語との違い、フレーズ、例文を学び、全ての学習語を短文で読み直します。'),
        'audiences': ['adults'], 'scenes': ['vocabulary', 'daily', 'work'], 'difficulty': 'beginner',
        'stages': {'adults': 1}, 'sections': sections(), 'lesson_count': len(lessons),
        'titles': [lesson['title'] for lesson in lessons], 'cover': body_ref(COVER, cover),
        'vocabulary': {
            'count': len(ranks), 'ranked': 2809, 'attribution': ATTRIBUTION, 'body': body_ref(PACK, generated[PACK]),
            'focus': [[word['word'] for word in lesson['words']] for lesson in lessons],
            'preview': lessons[0],
        },
        'revision': 1, 'license_status': 'CC-BY-SA-4.0',
    }, {COVER, PACK}
