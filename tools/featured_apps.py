"""Render the localized source tree for each featured TypeBook app."""
import argparse
import app_package
import json
import re
from html.parser import HTMLParser
import xml.etree.ElementTree as ET
from import_hf_readers import ROOT, body_ref, require, safe_path

CATALOG = 'catalogs/apps.json'
FEATURED = 'apps/featured.json'
LOCALES = ('en', 'zh-CN', 'ja')
SLUG = re.compile(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*')
LABEL = re.compile(r'⟦([^⟦⟧\n]+)⟧')
FIELD = re.compile(r'[A-Za-z][\w-]{0,95}', re.ASCII)
ACTIONS = {'update', 'speak', 'type', 'ask', 'image', 'save', 'works', 'keep', 'publish-book', 'listen-practice',
           'checkpoint', 'restore', 'reset'}
TAGS = set('''html head meta body title style main header section article aside footer nav div
    h1 h2 h3 h4 span b strong i small output p em sub sup br mark time blockquote dl dd dt
    ul li ol button label input select option textarea details summary img script
    svg g rect circle ellipse path line polygon polyline defs lineargradient stop clippath'''.split())


SURFACES = {
    'reading@1': {'catalog': 'nav', 'text': 'article', 'title': None, 'collection': None,
                  'previous': 'button', 'next': 'button', 'builtin': 'button',
                  'paragraph': None, 'back-paragraph':'button', 'forward-paragraph':'button'},
    'typing@1': {'text': ('article','section','div','pre','p'), 'input': 'textarea', 'title': None, 'progress': None, 'accuracy': None,
                 'feedback': None, 'restart': 'button', 'builtin': 'button',
                 'key': None, 'history': None, 'upcoming': None, 'errors': None, 'retry': 'button'},
}


def surface_example(value):
    return (isinstance(value, dict) and set(value) == {'title', 'chapters'} and
            isinstance(value['title'], str) and 0 < len(value['title'].strip()) <= 200 and
            isinstance(value['chapters'], list) and 0 < len(value['chapters']) <= 100 and
            all(isinstance(c, dict) and set(c) == {'title', 'text'} and all(
                isinstance(c[k], str) and c[k].strip() for k in ('title', 'text')) for c in value['chapters']))


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.tags = [], []
        self.title = self.script = ''
        self.language = self.state = None
        self.assets = set()
        self.surface, self.slots = None, set()
        self.controls, self.bindings, self.inputs = [], set(), set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        require(tag in TAGS and len(values) == len(attrs) and
                all(not k.startswith('on') and k not in {'src', 'srcset', 'href', 'xlink:href', 'http-equiv',
                    'formaction', 'autofocus', 'srcdoc'} for k in values), 'Unsupported app markup: ' + tag)
        if tag == 'html':
            self.language = values.get('lang')
        if tag == 'script':
            require(values == {'type': 'text/typebook'}, 'Expected isolated rules')
        if tag == 'main':
            require(values.get('data-tb') == 'app', 'Missing application')
            require(values.get('data-state-file') == 'data.json' and 'data-state' not in values,
                    'Expected the workspace data file')
        if 'data-presentation' in values:
            require(tag == 'main' and 'data-surface' not in values and values['data-presentation'] == 'game@1',
                    'Unknown or incompatible presentation')
        if 'data-surface' in values:
            self.surface = values['data-surface']
            require(tag == 'main' and self.surface in SURFACES, 'Unknown route surface')
        slot = values.get('data-slot')
        if slot is not None:
            require(self.surface in SURFACES and slot in SURFACES[self.surface] and 'main' in self.stack
                    and slot not in self.slots and (SURFACES[self.surface][slot] is None or
                    tag in ((SURFACES[self.surface][slot],) if isinstance(SURFACES[self.surface][slot],str)
                            else SURFACES[self.surface][slot])),
                    'Invalid or duplicate mounting point')
            self.slots.add(slot)
        if self.surface and tag != 'main':
            require(not any(k in values for k in {'data-tb','data-action','data-bind','data-then'}),
                    'Unexpected action in scriptless route app')
        if 'data-asset' in values:
            require(tag == 'img' and values['data-asset'] == 'cover.png' and 'data-bind' not in values,
                    'Invalid file binding')
            self.assets.add(values['data-asset'])
        if self.surface and tag in ('button', 'textarea', 'select', 'input'):
            require((tag == 'button' and slot in ('previous','next','restart','builtin','back-paragraph','forward-paragraph','retry')) or
                    (tag == 'textarea' and slot == 'input' and 'disabled' not in values and 'readonly' not in values
                     and (values.get('aria-label') or values.get('aria-labelledby'))),
                    'Expected a local route control')
        elif tag == 'button':
            require(values.get('data-tb') in ACTIONS, 'Unknown action')
            self.controls.append(values)
        # The host supplies voices. Do not store the user's device inventory in app state.
        picker = tag == 'select' and values.get('data-tb') == 'voice'
        if picker:
            require(not self.surface and 'data-bind' not in values, 'Voice selection belongs to the host')
        if not self.surface and not picker and tag in {'textarea','select','input','img'} and 'data-asset' not in values:
            require(FIELD.fullmatch(values.get('data-bind','')), 'Unbound field')
        if not self.surface and not picker and tag in {'input','select','textarea'}:
            self.inputs.add(values['data-bind'])
        if 'data-bind' in values:
            self.bindings.add(values['data-bind'])
        self.tags.append(tag)
        if tag not in ('meta','input','br','img'):
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in ('meta','input','br','img'):
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        require(self.stack and self.stack.pop() == tag, 'Mismatched closing tag for ' + tag)

    def handle_data(self, data):
        if self.stack and self.stack[-1] == 'title':
            self.title += data
        if self.stack and self.stack[-1] == 'script':
            self.script += data

    def verify(self, locale, offline=False):
        require(not self.stack and self.language == locale and self.state and
                0 < len(self.title.strip()) <= 80 and self.title.strip() == self.title and
                all(self.tags.count(tag) == 1 for tag in ('html','head','title','body','main')),
                'Incomplete app')
        require(self.assets == {'cover.png'}, 'Missing app illustration')
        if self.surface:
            moves = {'back-paragraph','forward-paragraph'}
            require(not self.slots & moves or moves <= self.slots, 'Incomplete paragraph navigation')
            keys = {'catalog', 'text'} if self.surface == 'reading@1' else {'text', 'input'}
            require(keys <= self.slots and 'script' not in self.tags, 'Incomplete route surface')
            return
        require(self.tags.count('script') == 1, 'Incomplete app')
        require(0 < len(self.script) <= 32000 and 'TypeBook.storage' in self.script, 'Incomplete rules')
        used = {c['data-tb'] for c in self.controls}
        if offline:
            require({'update','speak','type'} <= used and not used & {'ask','image','publish-book','listen-practice'},
                    'Offline practice apps must not invoke model generation or publication')
        elif 'listen-practice' in used:
            require(used == {'update', 'speak', 'type', 'listen-practice'} and
                    {c.get('data-action') for c in self.controls if c['data-tb']=='listen-practice'} == {'create', 'mine'}
                    and 'TypeBook.result' in self.script, 'Invalid listening practice workflow')
        else:
            require(any(c.get('data-then') for c in self.controls), 'Missing model workflow')
            require({'keep','works','ask','speak','type'} <= used,
                    'Featured apps must support saving, generation and English practice')
        for c in self.controls:
            kind = c['data-tb']
            if kind in ('ask','image'):
                require(0 < len(c.get('data-text','')) <= 2000, 'Invalid model instruction')
            if 'data-then' in c:
                require(kind == 'ask' and FIELD.fullmatch(c['data-then']) and 'data-result' not in c,
                        'Unexpected model callback')
            if 'data-result' in c:
                require(c['data-result'] in self.bindings, 'Unknown result field')
            if 'data-fields' in c:
                keys = c['data-fields'].split(',')
                require(0 < len(keys) <= 8 and len(set(keys))==len(keys)
                        and all(FIELD.fullmatch(k) and k in (set(self.state) | self.inputs) for k in keys)
                        and 'data-from' not in c and kind in ('ask','image'), 'Invalid model fields')
            if kind=='update':
                require(bool(c.get('data-action')) != bool(c.get('data-set') or c.get('data-add')),
                        'Unbound update button')


def read_page(root, relative, locale, actions=None, surface=None, offline=False):
    path = safe_path(root, relative)
    require(path.is_file() and not path.is_symlink() and not path.parent.is_symlink()
            and path.stat().st_size <= 100000, 'Invalid app source ' + relative)
    data = path.read_bytes()
    html = data.decode('utf-8')
    require(html.startswith('<!doctype html>') and html.endswith('</html>') and '\r' not in html and
            not re.search(r'https?://|@import|javascript:|⟦|⟧|@lang@', html, re.I), 'Invalid document ' + relative)
    page = Page()
    page.feed(html)
    page.close()
    initial = path.with_name(locale + '.data.json')
    require(initial.is_file() and not initial.is_symlink() and initial.stat().st_size <= 32768, 'Missing app data')
    page.state = json.loads(initial.read_bytes())
    require(isinstance(page.state, dict), 'Invalid app data')
    require(page.surface == surface, 'Route surface declaration differs from catalogue')
    page.verify(locale,offline)
    if actions is not None:
        actions.update(c['data-tb'] for c in page.controls if c['data-tb'] != 'update')
    return {'type':'html', 'title':page.title, 'html':html}, body_ref(relative, data)


def read_cover(root, slug):
    relative = f'apps/{slug}/cover.svg'
    path = safe_path(root, relative)
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 24000,
            'Invalid cover ' + relative)
    data = path.read_bytes()
    require(b'<!' not in data and b'<?' not in data, 'Unsupported XML in ' + relative)
    svg = ET.fromstring(data)
    ns = '{http://www.w3.org/2000/svg}'
    shapes = {ns + tag for tag in ('g', 'rect', 'path', 'circle', 'ellipse', 'line', 'polygon')}
    require(svg.tag == ns + 'svg' and svg.get('viewBox') == '0 0 320 162', 'Unexpected cover size')
    for node in svg.iter():
        require(node is svg or node.tag in shapes, 'Only vector shapes allowed in covers')
        require(all(not k.lower().startswith('on') and k not in ('style','href') and '}' not in k
                    and 'url' not in v.lower() for k,v in node.attrib.items()), 'Unsupported cover attribute')
    return body_ref(relative, data)


def source_refs(apps):
    for app in apps:
        yield from app['sources'].values()
        yield from app['packages'].values()
        yield app['cover']
        for files in app['files'].values():
            for asset in files:
                yield asset['body']


def localize(template, locale):
    def translate(match):
        parts = match[1].split('|')
        require(len(parts)==3 and all(v.strip() for v in parts), 'Missing translation ' + match[1])
        return parts[LOCALES.index(locale)]
    return LABEL.sub(translate,template).replace('@lang@',locale).strip()


def build(root, write=False):
    rows = json.loads(safe_path(root,FEATURED).read_text(encoding='utf-8'))
    paths, slugs = set(), set()
    for row in rows:
        surface = row.get('surface')
        if 'surface' in row:
            require(surface in SURFACES, 'Invalid route surface version')
        offline = row.get('offline', False)
        if 'offline' in row:
            require(offline is True and not surface, 'Invalid offline practice declaration')
        keys = {'slug','description_i18n','kind','revision'} | ({'surface'} if surface else set()) | ({'offline'} if offline else set())
        if 'category' in row:
            require(row['category'] == 'game' and not surface, 'Invalid app category')
            keys.add('category')
        require(set(row)==keys and row['kind']=='app' and
                type(row['revision']) is int and row['revision']>0, 'Invalid app metadata')
        slug = row['slug']
        require(SLUG.fullmatch(slug) and len(slug)<=48 and slug not in slugs, 'Invalid slug')
        slugs.add(slug)
        labels = row['description_i18n']
        require(set(labels)==set(LOCALES) and all(0<len(v)<=240 and v.isprintable() for v in labels.values()),
                'Invalid description')
        row['name_i18n'], row['sources'], row['files'] = {}, {}, {}
        row['packages'] = {}
        template = safe_path(root,f'apps/{slug}/app.html.in')
        require(template.is_file() and not template.is_symlink() and not template.parent.is_symlink()
                and not template.parent.parent.is_symlink(), 'Invalid template')
        source = template.read_text(encoding='utf-8')
        if 'data-presentation=' in source:
            require(row.get('category') == 'game', 'Game presentation requires game category')
        if '@wordOrbitReducer@' in source:
            require(slug == 'word-orbit' and offline, 'Only Word Orbit embeds its portable game rules')
            rules = safe_path(root, f'apps/{slug}/runtime/rules.mjs').read_text(encoding='utf-8')
            require(rules.count('export function orbitStep(') == 1 and '</script' not in rules.lower(),
                    'Invalid shared Orbit rules')
            source = source.replace('@wordOrbitReducer@', rules.replace('export function orbitStep(', 'function orbitStep('))
        row['cover'] = read_cover(root,slug)
        png = template.with_name('cover.png')
        require(png.is_file() and not png.is_symlink() and png.stat().st_size <= 100000, 'Missing workspace image')
        picture = png.read_bytes()
        require(picture.startswith(b'\x89PNG\r\n\x1a\n') and
                picture[16:24] == b'\x00\x00\x01@\x00\x00\x00\xa2', 'Invalid workspace illustration')
        data_files = ['data.json']
        # Practice banks are separate editable arrays. Only literal, local JSON names
        # are eligible for packaging. The initial state and surface example are special.
        banks = list(dict.fromkeys(re.findall(r'TypeBook\.files\.json\("([a-z][a-z0-9_-]{0,36}\.json)"\)', source)))
        data_files.extend(name for name in banks if name not in {'data.json', 'surface-example.json'})
        if surface:
            data_files.append('surface-example.json')
        require(len(data_files) + 1 <= 24, 'Too many practice banks')
        expected = {'app.html.in','cover.svg','cover.png'} | {locale+'.html' for locale in LOCALES}
        expected.update(locale+'.typebook.zip' for locale in LOCALES)
        for name in data_files:
            expected.add(name + '.in')
            expected.update(locale + '.' + name for locale in LOCALES)
        if slug=='storybooks':
            expected.add('README.md')
        require(all(not p.is_symlink() and ((p.is_file() and p.name in expected) or
                    (p.name == "runtime" and p.is_dir()))
                    for p in template.parent.iterdir()), 'Unexpected file in app directory')
        for locale in LOCALES:
            relative = f'apps/{slug}/{locale}.html'
            file = safe_path(root,relative)
            require(not file.is_symlink(), 'Invalid output')
            rendered = localize(source,locale)
            if write and (not file.exists() or file.read_bytes()!=rendered.encode()):
                file.write_bytes(rendered.encode())
            files = row['files'][locale] = []
            text_units = 0
            for name in data_files:
                relative_data = f'apps/{slug}/{locale}.{name}'
                origin = template.with_name(name+'.in')
                require(origin.is_file() and not origin.is_symlink(), 'Missing app data template')
                value = json.loads(localize(origin.read_text(encoding='utf-8'),locale))
                require((name=='data.json' and isinstance(value,dict)) or
                        (name not in {'data.json','surface-example.json'} and isinstance(value,list) and value) or
                        (name=='surface-example.json' and surface_example(value)), 'Invalid JSON file')
                body = (json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()
                require(len(body) <= 32768, 'Oversized app data')
                text_units += len(body.decode('utf-8').encode('utf-16le')) // 2
                target = safe_path(root,relative_data)
                require(not target.is_symlink(), 'Invalid file target')
                if write and (not target.exists() or target.read_bytes()!=body):
                    target.write_bytes(body)
                require(target.is_file() and target.read_bytes()==body, 'Regenerate '+relative_data)
                files.append({'kind':'text','name':name,'body':body_ref(relative_data,body)})
            require(text_units <= 120000, 'Oversized combined app data')
            files.append({'kind':'image','name':'cover.png','body':body_ref(f'apps/{slug}/cover.png',picture)})
            actions = {'files'} if surface else {'storage','files'}
            page, row['sources'][locale] = read_page(root,relative,locale,actions,surface,offline)
            require(row.setdefault('hooks', sorted(actions)) == sorted(actions), 'Inconsistent platform actions')
            require(page['html']==rendered, 'Regenerate '+relative+' with tools/featured_apps.py --write')
            row['name_i18n'][locale] = page['title']
            row['packages'][locale] = app_package.build(root, row, locale, write)
            paths.add(relative)
    require(paths and paths=={p.relative_to(root).as_posix() for p in (root/'apps').rglob('*.html')},
            'Unlisted app file')
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    apps = build(ROOT,args.write)
    print('Verified apps:',', '.join(row['slug'] for row in apps))
