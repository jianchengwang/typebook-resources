"""Build a portable app from its reviewed public files."""
from base64 import b64encode
from io import BytesIO
import json
from zipfile import ZipFile, ZipInfo

from import_hf_readers import body_ref, require, safe_path, sha256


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


def build(root, app, locale, write=False):
    slug = app['slug']
    title = app['name_i18n'][locale]
    html = safe_path(root, app['sources'][locale]['path']).read_text(encoding='utf-8')
    assets, files = [], []
    for source in app['files'][locale]:
        name = source['name']
        key = handle(slug, name)
        payload = safe_path(root, source['body']['path']).read_bytes()
        if source['kind'] == 'text':
            data = payload.decode('utf-8')
            files.append(dict(kind='material', title=name, handle=key, content=dict(
                type='file', title=name, mime='application/json', data=b64encode(payload).decode('ascii'))))
        else:
            require(source['kind'] == 'image', 'Unknown asset type')
            data = 'data:image/png;base64,' + b64encode(payload).decode('ascii')
            files.append(dict(kind='image', title=name, handle=key, data=data))
        assets.append(dict(kind=source['kind'], key=key, name=name, data=data))
    main = dict(handle=handle(slug, 'index.html'), kind='app', title=title, name=title, slug=slug,
                content=dict(type='html', title=title, html=html), assets=assets)
    body = archive(title, app['description_i18n'][locale], [main, *files], main['handle'])
    relative = f'apps/{slug}/{locale}.typebook.zip'
    path = safe_path(root, relative)
    require(not path.is_symlink() and not path.parent.is_symlink(), 'Invalid archive path')
    if write and (not path.exists() or path.read_bytes()!=body):
        path.write_bytes(body)
    require(path.is_file() and path.read_bytes()==body, 'Regenerate '+relative+' with tools/featured_apps.py --write')
    return body_ref(relative, body)
