"""Build the featured app catalog and embed each public HTML source in App studio."""
import json
import re

from import_hf_readers import body_ref, require, safe_path
from skill_examples import SavedPage

CATALOG = 'catalogs/apps.json'
FEATURED = 'apps/featured.json'
PACKAGE = 'skills/app-studio/skill.json'
STORY_SOURCE = 'apps/storybooks/src'
LOCALES = ('en', 'zh-CN', 'ja')
SLUG = re.compile(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*')


def labels(values, maximum):
    require(isinstance(values, dict) and set(values) == set(LOCALES)
            and all(isinstance(s, str) and 0 < len(s) <= maximum and s.strip() == s and s.isprintable()
                    for s in values.values()), 'Invalid app translations')


class Page(SavedPage):
    """Read the page title and check the standalone document around the app controls."""
    def __init__(self):
        super().__init__()
        self.stack = []
        self.title = ''
        self.language = None
        self.tags = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        require(len(values) == len(attrs), 'Duplicate HTML attribute')
        super().handle_starttag(tag, attrs)
        if tag == 'html':
            self.language = values.get('lang')
        self.tags.append(tag)
        if tag not in ('meta', 'input', 'img'):
            self.stack.append(tag)

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        require(self.stack and self.stack.pop() == tag, 'Mismatched closing tag for ' + tag)

    def handle_data(self, data):
        if self.stack and self.stack[-1] == 'title':
            self.title += data


def read_page(root, relative, locale):
    path = safe_path(root, relative)
    require(path.is_file() and not path.is_symlink() and not path.parent.is_symlink()
            and path.stat().st_size <= 100000, 'Invalid app source ' + relative)
    data = path.read_bytes()
    html = data.decode('utf-8')
    require(html.startswith('<!doctype html>') and html.endswith('</html>') and '\r' not in html,
            'Use a complete UTF-8 document with LF and no trailing whitespace in ' + relative)
    page = Page()
    page.feed(html)
    page.close()
    require(not page.stack and page.language == locale and page.state and
            all(page.tags.count(tag) == 1 for tag in ('html', 'head', 'title', 'body', 'main')),
            'Incomplete or incorrectly localized page ' + relative)
    return {'type': 'html', 'title': page.title, 'html': html}, body_ref(relative, data)


def story_sources(root):
    """Only the official storybook package is compiled, at application build time."""
    src = safe_path(root, STORY_SOURCE)
    require(src.is_dir() and not src.is_symlink() and not src.parent.is_symlink(), 'Missing storybook source tree')
    refs = []
    for file in sorted(src.rglob('*'), key=lambda p: p.as_posix()):
        require(not file.is_symlink(), 'Symlink in storybook package')
        if file.is_dir():
            continue
        require(file.is_file() and file.suffix in ('.vue', '.ts'), 'Unexpected storybook file ' + file.name)
        relative = file.relative_to(root).as_posix()
        data = file.read_bytes()
        require(data.decode('utf-8').strip() and b'\x00' not in data, 'Invalid source text ' + relative)
        refs.append(body_ref(relative, data))
    require(refs and any(ref['path'].endswith('.vue') for ref in refs), 'Missing storybook component')
    return refs


def source_refs(apps):
    for app in apps:
        sources = app['sources']
        yield from sources if app['kind'] == 'package' else sources.values()


def build(root):
    """HTML is authored once under apps/. Other activities stay in the package."""
    for relative in ('apps', FEATURED, 'skills', 'skills/app-studio', PACKAGE):
        require(not safe_path(root, relative).is_symlink(), 'Symlinked app input')
    rows = json.loads((root / FEATURED).read_text(encoding='utf-8'))
    require((root / PACKAGE).stat().st_size <= 100000, 'Oversized App studio input')
    package = json.loads((root / PACKAGE).read_text(encoding='utf-8'))
    require(package['id'] == 'app-studio' and package['command'] == 'app', 'Invalid app package')
    templates = {a['id']: a for a in package['activities'] if a['output'] == 'html'}
    slugs = set()
    paths = set()
    require(isinstance(rows, list) and rows, 'Empty app catalog')
    for row in rows:
        slug = row['slug']
        require(isinstance(slug, str) and SLUG.fullmatch(slug) and slug not in slugs, 'Invalid app slug')
        slugs.add(slug)
        labels(row['description_i18n'], 240)
        common = {'slug', 'kind', 'description_i18n'}
        if row['kind'] == 'package':
            require(set(row) == common | {'entry', 'name_i18n'} and row['entry'] == slug == 'storybooks',
                    'Unknown build-time app')
            row['sources'] = story_sources(root)
        else:
            require(row['kind'] == 'template' and set(row) == common | {'template'}, 'Invalid app metadata')
            ref = row['template']
            require(set(ref) == {'skill', 'activity'} and ref['skill'] == package['id']
                    and ref['activity'] in templates, 'Unknown or repeated template')
            activity = templates.pop(ref['activity'])
            demos = activity['demo_i18n'] = {}
            row['name_i18n'], row['sources'] = {}, {}
            for locale in LOCALES:
                path = f'apps/{slug}/{locale}.html'
                demos[locale], row['sources'][locale] = read_page(root, path, locale)
                row['name_i18n'][locale] = demos[locale]['title']
                paths.add(path)
        labels(row['name_i18n'], 100)
    require('storybooks' in slugs and not templates, 'Missing featured app')
    require(paths == {p.relative_to(root).as_posix() for p in (root / 'apps').rglob('*.html')},
            'Unlisted app source')
    # Trim only JSON whitespace. Public HTML remains readable and byte-identical.
    data = (json.dumps(package, ensure_ascii=False, indent=0, separators=(',', ':')) + '\n').encode('utf-8')
    return rows, data
