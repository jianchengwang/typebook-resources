#!/usr/bin/env python3
"""Build the original everyday game levels as ordinary official dictionaries."""
import argparse
import csv
import json
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile
from import_hf_readers import ROOT, apply_plan, json_bytes, require, sha256, transaction_directory
from manifest_io import finish_manifest, load_manifest

SOURCE = 'tools/game_dictionaries.json'
ADDITIONS = 'tools/everyday_vocabulary.tsv'
CONTEXT = 'tools/ngsl_core_glosses.tsv'
UNIFIED_PATH = 'dictionaries/everyday-english.json'
UNIFIED_ID = 850199
NGSL_GIT_ATTRIBUTES = 'tools/vocabulary_sources/.gitattributes'
NGSL_RANKS = 'tools/vocabulary_sources/NGSL_12_stats.csv'
NGSL_DEFINITIONS = 'tools/vocabulary_sources/NGSL_12_with_English_definitions.xlsx'
NGSL_ATTRIBUTION = {
    'title': 'New General Service List 1.2',
    'authors': 'Charles Browne, Brent Culligan, and Joseph Phillips',
    'url': 'https://www.newgeneralservicelist.com/new-general-service-list',
    'license': 'CC-BY-SA-4.0',
    'license_url': 'https://creativecommons.org/licenses/by-sa/4.0/',
    'changes': 'TypeBook added topic labels, selected contextual definitions, Chinese and Japanese glosses and original examples; some spellings were normalized.',
}
NGSL_FUNCTION = (
    (201, ('Articles, pronouns and determiners', '冠词、代词与限定词', '冠詞・代名詞・限定詞'),
     'the a an i you he she it we they me him her us them my your his its our their mine yours hers ours theirs myself yourself himself herself itself ourselves themselves this these those that some any each every no both either neither other another all enough much many few such most someone anyone everyone something anything nothing what which who whom whose whatever whoever'),
    (202, ('Prepositions', '介词', '前置詞'),
     'of to in for on with at from by about into over after before through between under against without until within across along toward towards near above outside behind below beside beyond except despite since per upon among during off around as'),
    (203, ('Connecting words', '连接词', '接続表現'),
     'and but or if because when while though although unless whether however yet therefore thus otherwise whereas than nor once so'),
    (204, ('Auxiliaries and negatives', '助动词与否定', '助動詞と否定'),
     'be do have will would can could may might must should shall not'),
)
NGSL_RANGES = [(1,100), (101,300), (301,600), (601,1000), (1001,1500), (1501,2100), (2101,2809)]

CATEGORIES = {
    'people': ('People and social life', '人物与交往', '人と交流'),
    'home': ('Home and daily life', '居家与日常', '家と暮らし'),
    'food': ('Food and drink', '饮食', '食べ物と飲み物'),
    'town': ('Places and transport', '地点与出行', '場所と交通'),
    'work': ('School, work and technology', '学校、工作与科技', '学校・仕事・テクノロジー'),
    'shopping': ('Shopping and services', '购物与服务', '買い物とサービス'),
    'health': ('Body, health and safety', '身体、健康与安全', '体・健康・安全'),
    'outside': ('Weather, nature and leisure', '天气、自然与休闲', '天気・自然・余暇'),
    'basics': ('Actions, descriptions and time', '动作、描述与时间', '動作・描写・時間'),
    'talk': ('Useful expressions', '实用口语', '便利な表現'),
    'grammar': ('Grammar in context', '语法基础', '文法の基本'),
    'ngsl': ('NGSL English reference', 'NGSL 英语释义', 'NGSL 英語定義'),
}
LEGACY_GROUPS = dict(zip(range(850100, 850108), ('work','food','home','basics','food','town','outside','town')))
def title(values):
    return dict(zip(('en', 'zh-CN', 'ja'), values))
UNIFIED_TITLE = title(('Everyday English · NGSL', '日常英语主题词库 · NGSL', '日常英語テーマ辞書 · NGSL'))
UNIFIED_DESCRIPTION = title((
    'All 2,809 ranked NGSL 1.2 headwords, plus practical vocabulary and expressions. The themed sets include Chinese and Japanese meanings and work in the word games; other entries use English definitions.',
    '收录 NGSL 1.2 全部 2,809 个有词频排名的词头，另补充日常词和短语。主题词附中日释义、可用于单词游戏；其余词条提供英语释义。',
    'NGSL 1.2の頻度順位付き全2,809語に、日常語や表現を追加。テーマ語彙には中国語・日本語の意味があり、単語ゲームにも対応。その他は英語の定義を掲載。',
))
CATALOG = 'catalogs/dictionaries.json'
PROFILE = 'profiles/default.json'
SUMMARY = 'catalogs/summary.json'
TITLES = 'tools/dictionary_titles.json'
LOCALES = {'en', 'zh-CN', 'ja'}
LEVEL = re.compile(r'[a-z]+(?:-[a-z]+)*')
WORD = re.compile(r"[a-z]+(?:[ '-][a-z]+)*")

def additions(root):
    result = []
    with (root / ADDITIONS).open(encoding='utf-8', newline='') as stream:
        for lineno, cells in enumerate(csv.reader(stream, delimiter='\t', quoting=csv.QUOTE_NONE), 1):
            if not cells or cells[0].startswith('#'):
                continue
            if cells[0] == '@pack':
                require(len(cells) == 7 and cells[1].isdigit(), f'Invalid topic header on line {lineno}')
                result.append(dict(id=int(cells[1]), slug=cells[2], group=cells[3], title=title(cells[4:]), entries=[]))
            else:
                require(result and len(cells) == 5, f'Invalid entry on line {lineno}')
                word, zh, ja, example, english = cells
                result[-1]['entries'].append([word, english, zh, ja, example])
    return result


def label(text, maximum):
    return isinstance(text, str) and 0 < len(text) <= maximum and text.strip() == text and not any(ord(c) < 32 for c in text)


def official_ngsl(root):
    rank_bytes = (root / NGSL_RANKS).read_bytes()
    require(sha256(rank_bytes) == '2098bab8955a120a9766c6282a51d7d578c6cb0a7d946600d2ffb73ba25a0b44', 'NGSL rank source changed')
    definitions_file = root / NGSL_DEFINITIONS
    require(sha256(definitions_file.read_bytes()) == '27f8bb4e0948719ffef01a42de0f9e01089b78a12bd576b480d5f14df5e3341c',
            'NGSL definitions source changed')
    official = {}
    prefix = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    with ZipFile(definitions_file) as archive:
        strings = [''.join(element.itertext()) for element in ET.fromstring(archive.read('xl/sharedStrings.xml'))]
        sheet = ET.fromstring(archive.read('xl/worksheets/sheet1.xml'))
        for row in sheet.find(prefix+'sheetData')[1:]:
            values = {cell.attrib['r'][0]: strings[int(cell.findtext(prefix+'v'))] for cell in row if cell.attrib.get('t') == 's'}
            if 'A' in values and 'B' in values:
                official[values['A'].strip().lower()] = re.sub(r'\s+', ' ', values['B']).strip()
    ranks = [(int(row['SFI Rank']), row['Lemma'].lower()) for row in csv.DictReader(rank_bytes.decode('utf-8-sig').splitlines())]
    ranks.sort()
    require([rank for rank, _ in ranks] == list(range(1,2810)) and len({word for _,word in ranks}) == 2809, 'Invalid NGSL ranks')
    require(len(official) == 2809, 'Invalid NGSL definition inventory')
    # The official rank table lists "email"; the official definitions use "e-mail".
    official['email'] = official['e-mail']
    require(all(word in official and label(official[word], 500) for _,word in ranks), 'Missing NGSL definition')
    return {word: (rank,official[word]) for rank,word in ranks}

def core_glosses(root, ngsl):
    answer = {}
    with (root / CONTEXT).open(encoding='utf-8', newline='') as stream:
        for cells in csv.reader(stream, delimiter='\t', quoting=csv.QUOTE_NONE):
            if not cells or cells[0].startswith('#'):
                continue
            require(len(cells) == 5, 'Invalid core gloss row')
            name, zh, ja, example, en = cells
            lower = name.lower()
            require(lower in ngsl and ngsl[lower][0] <= 100 and lower not in answer and
                    all(label(v, 80) for v in (zh, ja, en)) and label(example, 120) and
                    re.search(r'\b'+re.escape(name)+r'\b', example, re.I), f'Invalid core gloss: {name}')
            answer[lower] = dict(trans=[zh], trans_ja=ja, trans_en=en, example=example)
    return answer

def study(lesson, name, names, group, dictionary_only=False):
    return dict(lesson=lesson, kind='chunk' if ' ' in name else 'word', title_i18n=names,
                topic=dict(slug=group, title_i18n=title(CATEGORIES[group])),
                **({'game': 'skip'} if dictionary_only else {}))

def build(root):
    def read(path):
        return json.loads((root / path).read_text())
    source = read(SOURCE)
    require(source.get('schema_version') == 1 and [row['id'] for row in source['levels']] == list(LEGACY_GROUPS),
            'Original level identities must stay unchanged')
    authored = [*({**row, 'group': LEGACY_GROUPS[row['id']]} for row in source['levels']), *additions(root)]
    previous = read(CATALOG)
    archived = {row['id']: row for row in previous if row.get('game_level', {}).get('series') == 'everyday'}
    unified_key = f'dict:{UNIFIED_ID}'
    old_unified = next((row for row in previous if row['id'] == unified_key), None)
    previous_topics = {row['id']: row for row in (old_unified or {}).get('game_dictionary', {}).get('topics', [])}
    other = [row for row in previous if row['id'] not in archived and row['id'] != unified_key]
    used_ids = {row['legacy_id'] for row in other} | {UNIFIED_ID}
    seen_slugs, all_words, rows, output = set(), set(), [], {}
    topics, unified_words = [], []
    ngsl = official_ngsl(root)
    core = core_glosses(root, ngsl)
    titles = read(TITLES)
    for source_row in authored:
        number, slug, names, group, entries = (source_row[k] for k in ('id', 'slug', 'title', 'group', 'entries'))
        require(type(number) is int and 850100 <= number < UNIFIED_ID and number not in used_ids, f'Invalid topic id: {number}')
        used_ids.add(number)
        prior_topic = previous_topics.pop(number, None)
        require(isinstance(slug, str) and LEVEL.fullmatch(slug) and len(slug) <= 48 and slug not in seen_slugs and
                (not prior_topic or prior_topic['slug'] == slug), 'Invalid or changed slug: ' + str(slug))
        seen_slugs.add(slug)
        require(group in CATEGORIES, f'Unknown group: {group}')
        require(set(names) == LOCALES and all(label(v, 90) for v in names.values()), f'Invalid topic title: {slug}')
        require((len(entries) == 10) if number in LEGACY_GROUPS else (12 <= len(entries) <= 25),
                f'A topic needs 12 to 25 entries (original topics use 10): {slug}')
        clues = [set(), set(), set()]
        words = []
        for name, en, zh, ja, example in entries:
            require(isinstance(name, str) and WORD.fullmatch(name) and len(name) <= 24 and name not in all_words,
                    f'Invalid or duplicate word: {name}')
            require(all(label(v, 80) for v in (en, zh, ja)) and name != en.lower(), f'Invalid translations: {name}')
            for gloss, seen in zip((en, zh, ja), clues):
                require(gloss.casefold() not in seen, f'Duplicate answer in {slug}: {name} / {gloss}')
                seen.add(gloss.casefold())
            require(label(example, 120) and re.search(r'\b'+re.escape(name)+r'\b', example, re.I), f'Invalid example: {name}')
            all_words.add(name)
            words.append(dict(name=name, trans=[zh], trans_en=en, trans_ja=ja, example=example))
        topics.append(dict(id=number, slug=slug, group=group, title_i18n=names, count=len(words)))
        for word in words:
            rank = ngsl.get(word['name'])
            unified_words.append({**word, 'study': study(number-850099, word['name'], names, group),
                                 **({'ngsl_rank': rank[0]} if rank else {})})
        if number in LEGACY_GROUPS:
            key = f'dict:{number}'
            prior = archived.pop(key, None)
            require(prior and prior['game_level']['slug'] == slug, f'Missing previous topic: {number}')
            require((root / prior['body']['path']).read_bytes() == json_bytes(words),
                    f'Original dictionary content must stay byte-identical: {number}')
            # Keep old direct links and their body hashes. Only discovery is superseded.
            rows.append({**prior, 'game_level': {**prior['game_level'], 'legacy': True}})
    require(not archived and not previous_topics, 'A published topic cannot be silently removed')
    require(8 <= len(topics) <= 99, 'Invalid number of topics')
    grammar = {word: (lesson, title(labels)) for lesson, labels, names in NGSL_FUNCTION for word in names.split()}
    for name, (rank, gloss) in ngsl.items():
        if name in all_words:
            continue
        rank_index, (first,last) = next((i,pair) for i,pair in enumerate(NGSL_RANGES) if pair[0] <= rank <= pair[1])
        band_name=f'{first:,}–{last:,}'
        lesson, names = grammar.get(name, (210 + rank_index, title((f'NGSL ranks {band_name}', f'NGSL 排名 {band_name}', f'NGSL 順位 {band_name}'))))
        display = 'I' if name == 'i' else name
        source_word = dict(name=display, trans=[gloss], trans_en=gloss, ngsl_rank=rank,
                           study=study(lesson, display, names, 'grammar' if lesson < 210 else 'ngsl', True))
        if name in core:
            source_word.update(core[name])
        unified_words.append(source_word)
    numbers = [row['ngsl_rank'] for row in unified_words if 'ngsl_rank' in row]
    require(sorted(numbers) == list(range(1,2810)), 'NGSL rank coverage changed')
    # One entry per line keeps the partly repetitive published data diffable.
    payload = ('[\n'+',\n'.join('  '+json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in unified_words)+'\n]\n').encode('utf-8')
    unified = dict(id=unified_key, legacy_id=UNIFIED_ID, name=UNIFIED_TITLE['en'], title_i18n=UNIFIED_TITLE,
                   description=UNIFIED_DESCRIPTION['en'], description_i18n=UNIFIED_DESCRIPTION,
                   word_count=len(unified_words), difficulty='easy', revision=old_unified['revision'] if old_unified else 1,
                   license_status='CC-BY-SA-4.0', attribution=NGSL_ATTRIBUTION, game_dictionary=dict(version=1, series='everyday', topics=topics),
                   body=dict(path=UNIFIED_PATH, sha256=sha256(payload), bytes=len(payload)))
    if old_unified and unified != old_unified:
        unified['revision'] += 1
    titles['dictionaries'][unified_key] = UNIFIED_TITLE
    require(any(row['id'] == 'dict:25' for row in other), 'Older NGSL deep link missing')
    other = [{**row, 'superseded_by': unified_key} if row['id'] == 'dict:25' else row for row in other]
    rows = [{**row, 'superseded_by': unified_key} for row in rows]
    rows.append(unified)
    output[UNIFIED_PATH] = payload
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
    paths = {UNIFIED_PATH}
    for path in {*output, SOURCE, ADDITIONS, CONTEXT, NGSL_GIT_ATTRIBUTES, NGSL_RANKS, NGSL_DEFINITIONS, 'tools/game_dictionaries.py', 'docs/game-dictionaries.md', 'tests/test_dictionary_titles.py'}:
        data = output[path] if path in output else (root / path).read_bytes()
        record = inventory.setdefault(path, dict(path=path))
        record.update(bytes=len(data), sha256=sha256(data))
        if path in paths:
            record.update(category='dictionary', content_type='application/json',
                          source=dict(kind='adapted-ngsl', import_id='ngsl-1.2-everyday-english', provenance='docs/game-dictionaries.md'))
        else:
            record.setdefault('category', 'documentation' if path.endswith('.md') else 'tooling')
            record.setdefault('content_type', {'.gitattributes':'text/plain','.md':'text/markdown','.py':'text/x-python','.csv':'text/csv','.tsv':'text/tab-separated-values','.xlsx':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}.get('.'+path.split('.')[-1], 'application/json'))
    if previous != combined:
        manifest['revision'] = '2026-12-25-everyday-english'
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
