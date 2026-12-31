#!/usr/bin/env python3
"""Build one opt-in dictionary from Ceelog's explicitly licensed UTF-8 NDJSON."""
import argparse
import collections
import json
import re
from pathlib import Path
from import_hf_readers import ROOT, apply_plan, json_bytes, require, sha256
from manifest_io import load_manifest, finish_manifest

REVISION = '8c9b050b653108145a94a559c816e0e499ef1627'
REPO = 'https://github.com/Ceelog/DictionaryByGPT4'
SOURCE = REPO + '/blob/' + REVISION + '/gptwords.json'
SOURCE_HASH = '51bc73affec742690d9683f282f8944e7a191e94592ca9c7c2a317e5f92fb5d0'
LICENSE = 'docs/licenses/DictionaryByGPT4-CC-BY-SA-4.0.txt'
LICENSE_HASH = '2003829cf643d61b00a76088dd31bb11b8029546f24c56b39fd492adb9281483'
DOCS = 'docs/ceelog-wordbook.md'
BODY = 'dictionaries/weiwei-gpt-wordbook.json'
ID = 850200
CATALOG = 'catalogs/dictionaries.json'
PROFILE = 'profiles/default.json'
SUMMARY = 'catalogs/summary.json'
TITLES = 'tools/dictionary_titles.json'
TITLE = {'en': "Weiwei’s GPT Wordbook", 'zh-CN': '威威的 GPT 单词本', 'ja': 'ウェイウェイの GPT 単語帳'}
DESC = {
    'zh-CN': 'Ceelog 用 GPT-4 生成的英汉学习笔记，含词义、例句、搭配、词根、记忆技巧和小故事。内容可能有误，非权威辞书或儿童专用词库。可选导入，不更改默认词库。整理版：CC BY-SA 4.0。',
    'en': 'English–Chinese study notes generated with GPT-4 by Ceelog. Meanings, examples, collocations, roots, mnemonics and stories; explanations can be inaccurate. Optional reference, not an authoritative or child-curated dictionary. Adaptation: CC BY-SA 4.0.',
    'ja': 'Ceelog が GPT-4 で作成した英中学習ノート。意味・例文・語源・連語・覚え方・短い物語を収録。誤りを含む場合があります。任意で追加できる参考資料で、権威ある辞書や児童専用の教材ではありません。CC BY-SA 4.0。'
}
# Placeholder replies, then headwords whose notes actually describe a different existing headword.
EXCLUDED = {'Bahmad', 'gy', 'firefighter', 'sensor', 'ozone', 'zoom',
            'AluminumAl', 'PhosphorusP', 'Rusia', 'a.', 'behavious', 'hur', 'reservior'}
# Curated excerpts for forms whose case distinguishes meanings, or whose first sense is
# not written in a simple quotation. Never normalize word identities to lowercase.
EXCERPTS = {
    'May': '五月', 'may': '表示可能性或概率', 'March': '三月', 'march': '行军',
    'IT': '信息技术', 'it': '它', 'US': '美国', 'us': '我们',
    'blueprint': '详细计划或设计图', 'assistance': '帮助或援助',
    'daylight':'日光', 'appreciable':'相当大的，可感觉到的', 'air':'空气', 'apple':'苹果', 'cat':'猫', 'sun':'太阳', 'book':'书', 'red':'红色', 'school':'学校',
    'teacher':'老师', 'boy':'男孩', 'girl':'女孩', 'tree':'树', 'bus':'公共汽车',
    'north':'北方', 'east':'东方', 'west':'西方', 'south':'南方', 'right':'右方',
    'arm':'手臂', 'at':'在', 'after':'在……之后', 'age':'年龄', 'back':'背部', 'bag':'袋子',
    'bank':'银行', 'car':'汽车', 'black':'黑色', 'form':'形式', 'hand':'手', 'green':'绿色',
    'her':'她的', 'lead':'引导', 'lot':'很多', 'job':'工作', 'now':'现在', 'map':'地图',
    'ten':'十', 'third':'第三', 'them':'他们', 'left':'左边的', 'they':'他们',
    'Monday':'星期一','Tuesday':'星期二','Wednesday':'星期三','Thursday':'星期四','Friday':'星期五',
    'Saturday':'星期六','Sunday':'星期日','January':'一月','February':'二月','April':'四月',
    'June':'六月','July':'七月','August':'八月','September':'九月','October':'十月','November':'十一月','December':'十二月',
    'Africa':'非洲','Asia':'亚洲','Europe':'欧洲','China':'中国','Japan':'日本','Australia':'澳大利亚',
    'UK':'英国','USA':'美国','DIY':'自己动手','DNA':'脱氧核糖核酸','ATM':'自动取款机',
    'up':'向上', 'down':'向下', 'pen':'钢笔', 'walk':'行走或步行',
}
CUE = r'(?:翻译[为成]|译[为作]|意思(?:就)?是|意思[为指]|词义[为是]|含义[为是指]|意(?:思)?为|意味着|对应中文的|通常指|一般指|主要指|指代|表示|指的是|是指|即为|即)'
# Restrict extraction to the opening definition, never examples, etymologies or invented stories.
LATER = re.compile(r'(?:列举例句|例句(?:部分|列举|分析)?[：:\n*]|举例[：:]|词根分析|分析词根|词缀分析|场景例句|Example sentences)', re.I)
QUOTE = re.compile(CUE + r'\s*[“"「‘\']\s*([\u3400-\u9fff][\u3400-\u9fff、，；/]{0,22})\s*[”"」’\']')
REVERSED = re.compile(r'[“"「‘\']([\u3400-\u9fff][\u3400-\u9fff、，；/]{0,22})[”"」’\'](?:的意思|的含义)')
PLAIN = re.compile(r'(?:翻译[为成]|译[为作]|意思(?:就)?是|词义[为是]|含义[为是]|意为|指的是)' + r'\s*([\u3400-\u9fff]{1,16})(?=[。，；;\n]|$)')
BAD = re.compile(r'^(?:一个|一种|某个|人们常|[这那]个词|它的|许多|两个含义|以下|英语中的|英语单词|中文意思|例如|它有)|(?:意思|情况|方面|词义|缩写|姓氏|名字|含义|语境|英语单词|英文单词|翻译为|作为|用来|可以分为|形容词|副词|动词|名词)$')

def short_meaning(word, body):
    if word in EXCERPTS:
        return EXCERPTS[word] if EXCERPTS[word] in body else None
    # For names and initials a quoted etymon (e.g. Abigail → father's joy) is
    # not a good stand-alone clue. Retain the full note, not a guessed gloss.
    if word[0].isupper():
        return None
    section = LATER.split(body, maxsplit=1)[0][:520]
    for pattern in (QUOTE, REVERSED, PLAIN):
        for match in pattern.finditer(section):
            # A definition of a quoted *different* English word is often the root,
            # a homonym, or an example, not a direct gloss of this headword.
            preceding = re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*", section[:match.start()])
            if preceding and preceding[-1].lower() != word.lower():
                continue
            label = match.group(1).strip('，；、')
            if label and not BAD.search(label) and not (pattern is PLAIN and ('的' in label or len(label)>12)):
                return label
    return None

def build_rows(data):
    require(sha256(data) == SOURCE_HASH, 'Unrecognized upstream: review changes before importing a new edition')
    by_name = collections.defaultdict(list)
    for i, line in enumerate(data.splitlines(), 1):
        row = json.loads(line)
        require(set(row) == {'word','content'} and isinstance(row['content'], str) and
                isinstance(row['word'], str) and row['word'].strip() == row['word'] and row['word'], f'Invalid source row {i}')
        name, md = row['word'], row['content'].strip()
        if md and md not in by_name[name]:
            by_name[name].append(md)
    result = []
    for name, variants in by_name.items():
        if name in EXCLUDED:
            continue
        require(variants, 'No valid note: '+name)
        # The only nonidentical duplicate, blueprint, keeps both notes, not just the first.
        note = '\n\n---\n\n'.join(variants)
        gloss = short_meaning(name, note)
        result.append(dict(name=name, trans=[gloss] if gloss else [], notes_markdown=note))
    require(len(by_name) == 8027 and len(result) == len(by_name)-len(EXCLUDED), 'Entry count mismatch')
    return result

def build(root, source):
    rows = build_rows(source.read_bytes())
    require(sha256((root/LICENSE).read_bytes()) == LICENSE_HASH, 'Full upstream license is missing or changed')
    payload = ('[\n'+',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows)+'\n]\n').encode()
    require(len(payload) < 20*1024*1024, 'Keep downloadable via existing jsDelivr limit')
    def read(path): return json.loads((root/path).read_bytes())
    items = read(CATALOG)
    existing = next((r for r in items if r['legacy_id']==ID),None)
    require(not existing or existing['body']['path']==BODY, 'Dictionary ID already used')
    new = dict(id=f'dict:{ID}', legacy_id=ID, name=TITLE['zh-CN'], title_i18n=TITLE,
               description=DESC['zh-CN'], description_i18n=DESC, word_count=len(rows), difficulty=None, revision=1,
               entry_notes=True, license_status='CC-BY-SA-4.0',
               attribution=dict(title=TITLE['zh-CN'], authors='Ceelog', url=REPO+'/tree/'+REVISION, revision=REVISION,
                                license='CC-BY-SA-4.0', license_url='https://creativecommons.org/licenses/by-sa/4.0/',
                                changes='Converted to TypeBook JSON, preserved spelling and distinct notes, deduplicated entries, removed unusable records, extracted concise glosses where available.'),
               body=dict(path=BODY, sha256=sha256(payload), bytes=len(payload)))
    items = [r for r in items if r['legacy_id'] != ID]
    # Ordinary references precede the game/lesson blocks rebuilt by older tools.
    first_managed = next((i for i,r in enumerate(items) if r.get('game_level') or r.get('game_dictionary') or r.get('practice')), len(items))
    items.insert(first_managed,new)
    titles = read(TITLES)
    titles['dictionaries'][new['id']] = TITLE
    summary = read(SUMMARY)
    summary.update(dictionaries=len(items), dictionary_entries=sum(r['word_count'] for r in items))
    plan = {CATALOG:json_bytes(items), TITLES:json_bytes(titles), SUMMARY:json_bytes(summary), BODY:payload}
    profile = read(PROFILE)
    profile['files'] = sorted(set(profile['files']) | {BODY,LICENSE,DOCS})
    profile['dictionaries'] = [r['id'] for r in items]
    profile['payload_bytes'] = sum(len(plan[p]) if p in plan else (root/p).stat().st_size for p in profile['files'])
    plan[PROFILE] = json_bytes(profile)
    manifest = load_manifest(root)
    inv = {r['path']:r for r in manifest['files']}
    for p in [*plan, DOCS, LICENSE, 'tools/ceelog_wordbook.py', 'tests/test_ceelog_wordbook.py', 'tests/test_dictionary_titles.py']:
        data = plan.get(p)
        if data is None: data = (root/p).read_bytes()
        record=inv.setdefault(p,{'path':p})
        record.update(bytes=len(data),sha256=sha256(data))
        record.setdefault('category', 'dictionary' if p==BODY else 'documentation' if p.startswith('docs/') else 'tooling')
        record.setdefault('content_type',{'.md':'text/markdown','.txt':'text/plain','.py':'text/x-python','.json':'application/json'}[Path(p).suffix])
        if p==BODY:record['source']=dict(kind='adapted-open-dictionary',repository=REPO,revision=REVISION,provenance=DOCS,license='CC-BY-SA-4.0')
    if existing!=new:
        manifest['revision'] = '2026-12-31-ceelog-wordbook'
    manifest.update(counts=summary,files=list(inv.values()))
    finish_manifest(manifest,plan)
    return plan

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('source',type=Path)
    group=ap.add_mutually_exclusive_group(required=True)
    group.add_argument('--check',action='store_true'); group.add_argument('--write',action='store_true')
    args=ap.parse_args(); plan=build(ROOT,args.source)
    changed=[p for p,blob in plan.items() if not (ROOT/p).is_file() or blob!=(ROOT/p).read_bytes()]
    if args.check: require(not changed,'Rebuild differs: '+str(changed))
    else: apply_plan(ROOT,plan,changed)
    print(json.dumps({'changed':changed}))
