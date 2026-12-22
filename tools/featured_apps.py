"""Render standalone localized TypeBook apps and check their complete source files."""
import argparse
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
ACTIONS = {'update', 'speak', 'type', 'ask', 'image', 'save', 'works', 'keep', 'publish-book', 'books',
           'checkpoint', 'restore', 'reset'}
TAGS = set('''html head meta body title style main header section article aside footer nav div
    h1 h2 h3 h4 span b strong i small output p em sub sup br mark time blockquote dl dd dt
    ul li ol button label input select option textarea details summary img script
    svg g rect circle ellipse path line polygon polyline defs lineargradient stop clippath'''.split())


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.tags = [], []
        self.title = self.script = ''
        self.language = self.state = None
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
            self.state = json.loads(values['data-state'])
            require(isinstance(self.state, dict) and len(values['data-state'].encode()) <= 32768, 'Invalid state')
        if tag == 'button':
            require(values.get('data-tb') in ACTIONS, 'Unknown action')
            self.controls.append(values)
        if tag in {'textarea','select','input','img'}:
            require(FIELD.fullmatch(values.get('data-bind','')), 'Unbound field')
        if tag in {'input','select','textarea'}:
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

    def verify(self, locale):
        require(not self.stack and self.language == locale and self.state and
                0 < len(self.title.strip()) <= 80 and self.title.strip() == self.title and
                all(self.tags.count(tag) == 1 for tag in ('html','head','title','body','main','script')),
                'Incomplete app')
        require(0 < len(self.script) <= 32000 and 'TypeBook.storage' in self.script, 'Incomplete rules')
        require(any(c.get('data-then') for c in self.controls), 'Missing model workflow')
        require({'keep','works','ask','speak','type'} <= {c['data-tb'] for c in self.controls},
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


def read_page(root, relative, locale):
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
    page.verify(locale)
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
        yield app['cover']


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
        require(set(row)=={'slug','description_i18n','kind','revision'} and row['kind']=='web' and
                type(row['revision']) is int and row['revision']>0, 'Invalid app metadata')
        slug = row['slug']
        require(SLUG.fullmatch(slug) and len(slug)<=48 and slug not in slugs, 'Invalid slug')
        slugs.add(slug)
        labels = row['description_i18n']
        require(set(labels)==set(LOCALES) and all(0<len(v)<=240 and v.isprintable() for v in labels.values()),
                'Invalid description')
        row['name_i18n'], row['sources'] = {}, {}
        template = safe_path(root,f'apps/{slug}/app.html.in')
        require(template.is_file() and not template.is_symlink() and not template.parent.is_symlink()
                and not template.parent.parent.is_symlink(), 'Invalid template')
        source = template.read_text(encoding='utf-8')
        row['cover'] = read_cover(root,slug)
        expected = {'app.html.in','cover.svg'} | {locale+'.html' for locale in LOCALES}
        if slug=='storybooks':
            expected.add('README.md')
        require(all(p.is_file() and not p.is_symlink() and p.name in expected
                    for p in template.parent.iterdir()), 'Unexpected file in app directory')
        for locale in LOCALES:
            relative = f'apps/{slug}/{locale}.html'
            file = safe_path(root,relative)
            require(not file.is_symlink(), 'Invalid output')
            rendered = localize(source,locale)
            if write and (not file.exists() or file.read_bytes()!=rendered.encode()):
                file.write_bytes(rendered.encode())
            page, row['sources'][locale] = read_page(root,relative,locale)
            require(page['html']==rendered, 'Regenerate '+relative+' with tools/featured_apps.py --write')
            row['name_i18n'][locale] = page['title']
            paths.add(relative)
    require(paths and paths=={p.relative_to(root).as_posix() for p in (root/'apps').rglob('*.html')},
            'Unlisted app file')
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    print('Verified web apps:',', '.join(row['slug'] for row in build(ROOT,args.write)))
