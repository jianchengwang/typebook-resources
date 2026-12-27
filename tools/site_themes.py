"""Build the site palette catalog from declarative light and dark pairs."""
import json
import re
from import_hf_readers import body_ref, require, safe_path

CATALOG = 'catalogs/themes.json'
ORDER = ('paper', 'clean', 'sage', 'clay')
ROLES = {'page', 'panel', 'text', 'muted', 'border', 'hover', 'accent', 'accentHover'}
PREVIEW = ('page', 'panel', 'text', 'accent')


def luminance(color):
    def srgb(x):
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    return sum(weight * srgb(int(color[i:i+2], 16) / 255)
               for i, weight in zip((1, 3, 5), (.2126, .7152, .0722)))


def validate(theme, slug):
    require(isinstance(theme, dict) and set(theme) == {'schema_version', 'id', 'title_i18n', 'light', 'dark'}
            and type(theme['schema_version']) is int and theme['schema_version'] == 1
            and theme['id'] == 'theme:' + slug, 'Invalid theme: ' + slug)
    titles = theme['title_i18n']
    require(isinstance(titles, dict) and set(titles) == {'en', 'zh-CN', 'ja'}
            and all(isinstance(s, str) and s.strip() == s and s.isprintable() and 0 < len(s) <= 32
                    for s in titles.values()), 'Missing theme translations: ' + slug)
    for mode in ('light', 'dark'):
        colors = theme[mode]
        require(isinstance(colors, dict) and set(colors) == ROLES
                and all(isinstance(c, str) and re.fullmatch('#[0-9a-f]{6}', c) for c in colors.values()),
                'Invalid theme colors: ' + slug)
        for surface in ('page', 'panel', 'hover'):
            for ink in ('text', 'muted', 'accent', 'accentHover'):
                bg, fg = luminance(colors[surface]), luminance(colors[ink])
                if mode == 'dark':
                    fg, bg = bg, fg
                require((bg + .05) / (fg + .05) >= 4.5,
                        f'Insufficient contrast: {slug} {mode} {ink} on {surface}')


def build(root):
    rows = []
    for slug in ORDER:
        path = f'themes/{slug}.json'
        file = safe_path(root, path)
        require(not file.is_symlink() and file.stat().st_size <= 4096, 'Invalid theme file: ' + path)
        data = file.read_bytes()
        theme = json.loads(data)
        validate(theme, slug)
        rows.append({
            'id': theme['id'], 'slug': slug, 'title_i18n': theme['title_i18n'],
            'included_in_default_profile': slug == ORDER[0],
            'preview': {mode: {role: theme[mode][role] for role in PREVIEW} for mode in ('light', 'dark')},
            'body': body_ref(path, data)
        })
    return rows
