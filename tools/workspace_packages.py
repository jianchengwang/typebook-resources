"""Build reproducible, content-only .typebook.zip workspaces from reviewed public files."""
from base64 import b64encode
from io import BytesIO
import json
from zipfile import ZipFile, ZipInfo

from featured_apps import LOCALES, SLUG
from import_hf_readers import body_ref, require, safe_path, sha256

CATALOG = 'catalogs/workspaces.json'


def handle(slug, name):
    return 'f' + sha256(f'{slug}/{name}'.encode())[:12]


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def archive(title, goal, resources, entry):
    """The same allowlisted manifest and resource parts as the browser export."""
    handles = {item['handle']: item['kind'] for item in resources}
    require(1 <= len(handles) == len(resources) <= 1000 and handles.get(entry) == 'app', 'Invalid entry app')
    manifest = dict(format='typebook-workspace', version=1, name=title, goal=goal,
                    entry=entry, direct=len(resources), progress=False, items=[], chats=[])
    out = BytesIO()
    # Fixed timestamps and stored bytes keep checksums stable across Python/zlib versions.
    with ZipFile(out, 'w') as package:
        for i, item in enumerate(resources, 1):
            content = compact(item)
            name = f'resources/{i:04}.json'
            package.writestr(ZipInfo(name), content)
            manifest['items'].append(dict(file=name, bytes=len(content), sha256=sha256(content)))
        manifest['checksum'] = sha256(compact(manifest))
        package.writestr(ZipInfo('manifest.json'), compact(manifest))
    return out.getvalue()


def app_resources(root, app, locale, grouped):
    slug = app['slug']
    title = app['name_i18n'][locale]
    html = safe_path(root, app['sources'][locale]['path']).read_text(encoding='utf-8')
    assets, files = [], []
    for source in app['files'][locale]:
        name = source['name']
        key = handle(slug, name)
        label = f'{title} · {name}' if grouped else name
        payload = safe_path(root, source['body']['path']).read_bytes()
        if source['kind'] == 'text':
            data = payload.decode('utf-8')
            files.append(dict(kind='material', title=label, handle=key, content=dict(
                type='file', title=name, mime='application/json', data=b64encode(payload).decode('ascii'))))
        else:
            require(source['kind'] == 'image', 'Unknown asset type')
            data = 'data:image/png;base64,' + b64encode(payload).decode('ascii')
            files.append(dict(kind='image', title=label, handle=key, data=data))
        assets.append(dict(kind=source['kind'], key=key, name=name, data=data))
    main = dict(handle=handle(slug, 'index.html'), kind='app', title=title, name=title, slug=slug,
                content=dict(type='html', title=title, html=html), assets=assets)
    return [main, *files]


def localized(value, limit):
    require(isinstance(value, dict) and set(value) == set(LOCALES) and
            all(isinstance(t, str) and t.strip() and len(t) <= limit for t in value.values()),
            'Missing or oversized workspace translation')
    return value


def build(root, apps, write=False):
    by_slug = {a['slug']: a for a in apps}
    projects = []
    for app in apps:
        projects.append((app['slug'], dict(title=app['name_i18n'], goal=app['description_i18n'],
                                          revision=app['revision']), [app['slug']]))
    for spec in sorted((root / 'workspaces').glob('*/course.json')):
        slug = spec.parent.name
        require(SLUG.fullmatch(slug) and len(slug) <= 48 and slug not in by_slug
                and not spec.is_symlink() and not spec.parent.is_symlink(), 'Invalid course workspace')
        info = json.loads(spec.read_bytes())
        require(set(info) == {'revision', 'title', 'goal', 'reading', 'lessons'} and
                1 <= len(info['lessons']) <= 200, 'Unexpected course fields')
        reading = info['reading']
        require(set(reading) == {'title','text'} and all(isinstance(v, str) and v.strip() for v in reading.values())
                and len(reading['title']) <= 120 and len(reading['text']) <= 32000, 'Invalid reading')
        ordered = []
        for lesson in info['lessons']:
            link = lesson['resource']
            require(set(lesson) == {'resource', 'title', 'text'} and
                    (link in by_slug or link == 'reading'), 'Unknown lesson resource')
            localized(lesson['title'], 160)
            localized(lesson['text'], 24000)
            if link != 'reading' and link not in ordered:
                ordered.append(link)
        require(ordered and any(l['resource']=='reading' for l in info['lessons']), 'Missing course resource')
        projects.append((slug, info, ordered))
    result = []
    for slug, spec, names in projects:
        require(type(spec['revision']) is int and spec['revision'] > 0, 'Invalid revision')
        title, goal = localized(spec['title'], 80), localized(spec['goal'], 2000)
        grouped = 'lessons' in spec
        entry = handle(names[0], 'index.html')
        row = dict(id='workspace:' + slug, slug=slug, revision=spec['revision'], entry=entry, apps=names,
                   name_i18n=title, description_i18n=goal, lesson_count=len(spec.get('lessons', [])), packages={})
        for locale in LOCALES:
            items = [item for name in names for item in app_resources(root, by_slug[name], locale, grouped)]
            if grouped:
                article = dict(handle=handle(slug, 'reading'), kind='article', author='TypeBook',
                               description='', **spec['reading'])
                links = {r['slug']:r['handle'] for r in items if r['kind']=='app'}
                links['reading'] = article['handle']
                lessons = [dict(title=l['title'][locale], text=l['text'][locale], link=links[l['resource']])
                           for l in spec['lessons']]
                items = [dict(kind='course', handle=handle(slug, 'course'), title=title[locale],
                              description=goal[locale], lessons=lessons), article, *items]
            require(row.setdefault('resource_count',len(items)) == len(items), 'Inconsistent resource count')
            body = archive(title[locale], goal[locale], items, entry)
            relative = f'workspaces/{slug}/{locale}.typebook.zip'
            path = safe_path(root, relative)
            require(not path.is_symlink() and not path.parent.is_symlink(), 'Invalid archive path')
            if write:
                path.parent.mkdir(parents=True, exist_ok=True)
                if not path.exists() or path.read_bytes()!=body:
                    path.write_bytes(body)
            require(path.is_file() and path.read_bytes()==body, 'Regenerate '+relative+' with tools/featured_apps.py --write')
            row['packages'][locale] = body_ref(relative,body)
        result.append(row)
    actual = {p.relative_to(root).as_posix() for p in (root/'workspaces').rglob('*') if not p.is_dir()}
    expected = {ref['path'] for row in result for ref in row['packages'].values()}
    expected.update(f'workspaces/{slug}/course.json' for slug,spec,_ in projects if 'lessons' in spec)
    require(actual == expected, 'Unlisted workspace file')
    return result
