#!/usr/bin/env python3
"""Check declarative study skills and refresh their verified v2 catalog."""
import argparse
import json
import re
import featured_apps
import workspace_packages
from import_hf_readers import (ROOT, apply_plan, body_ref, json_bytes, require,
                               resource_files, safe_path, transaction_directory)
from manifest_io import finish_manifest, load_manifest
from skill_examples import GAME_SIZES, validate_examples

CATALOG = 'catalogs/skills.json'
SUPPORT = {'tools/workspace_packages.py','tools/rebuild_skills.py', 'tools/skill_examples.py', 'tests/test_skills.py', 'tests/test_game_studio.py',
           'tools/verify.py', 'README.md', 'docs/prompts.md', 'tools/featured_apps.py', 'tests/test_featured_apps.py',
           featured_apps.FEATURED, 'apps/README.md', 'apps/storybooks/README.md',
           'docs/RIGHTS.md', 'docs/childrens-short-stories.md', 'docs/compact-manifest.md',
           'docs/english-original-readers.md'}
SLUG = re.compile(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*')
OUTPUTS = {'flashcards': 8, 'correction': 0, 'sentence': 0, 'practice': 6, 'explore': 0, 'game': 0,
           'typing': 900, 'storybook': 12, 'slides': 12, 'whiteboard': 0, 'html': 0}
ORDER = ('english', 'typing', 'create', 'app')
HEAD = {'schema_version', 'id', 'command', 'revision', 'title_i18n', 'description_i18n'}
RESERVED = {'story', 'type', 'board', 'ppt', 'html', 'open', 'voice', 'file', 'image', 'read',
            'draw', 'quiz', 'grammar', 'passage', 'correct', 'tale', 'include', 'skills', 'skill'}


def line(value, limit):
    return isinstance(value, str) and 0 < len(value) <= limit and value.isprintable() and value == value.strip()


def label(value, limit):
    require(isinstance(value, dict) and set(value) == {'en', 'zh-CN', 'ja'}
            and all(line(text, limit) for text in value.values()), 'Invalid skill translation')


def validate(spec, guide, slug):
    require(isinstance(spec, dict) and set(spec) == HEAD | {'activities', 'example_i18n'}, 'Unknown skill field')
    require(type(spec['schema_version']) is int and spec['schema_version'] == 1
            and type(spec['revision']) is int and 1 <= spec['revision'] <= 999999,
            'Invalid skill version')
    require(spec['id'] == slug and SLUG.fullmatch(slug) and len(slug) <= 48, 'Invalid skill name')
    require(line(spec['command'], 24) and SLUG.fullmatch(spec['command'])
            and spec['command'] not in RESERVED, 'Invalid skill command')
    label(spec['title_i18n'], 60)
    label(spec['example_i18n'], 180)
    label(spec['description_i18n'], 240)
    header = f"---\nname: {slug}\ndescription: {spec['description_i18n']['en']}\n---\n"
    require(guide.startswith(header) and guide[len(header):].strip() and len(guide.encode()) <= 12000
            and '\0' not in guide, 'Missing or invalid SKILL.md')
    items = spec['activities']
    require(isinstance(items, list) and 1 <= len(items) <= 12, 'Invalid skill activity count')
    ids = set()
    for activity in items:
        require(isinstance(activity, dict) and isinstance(activity.get('output'), str)
                and activity['output'] in OUTPUTS, 'Unknown activity output')
        minimum, limit = 1, OUTPUTS[activity['output']]
        if activity['output'] == 'game':
            require(isinstance(activity.get('id'), str) and activity['id'] in GAME_SIZES, 'Unknown game activity')
            minimum, limit = GAME_SIZES[activity['id']]
        fields = {'id', 'title_i18n', 'output', 'instruction', 'demo_i18n'} | ({'sizes'} if limit else set())
        require(set(activity) == fields and line(activity['id'], 32) and SLUG.fullmatch(activity['id'])
                and activity['id'] not in ids, 'Invalid activity')
        ids.add(activity['id'])
        label(activity['title_i18n'], 60)
        require(line(activity['instruction'], 600), 'Invalid activity instructions')
        if limit:
            choices = activity['sizes']
            require(isinstance(choices, list) and 1 <= len(choices) <= 5
                    and all(type(n) is int and minimum <= n <= limit for n in choices)
                    and choices == sorted(set(choices)), 'Invalid activity sizes')
        validate_examples(activity)

    # Activity IDs at the start of a Markdown heading scope its examples.
    # Never silently send a mistyped section to every activity.
    covered = set()
    for section in re.split(r'^## ', guide, flags=re.M)[1:]:
        title, _, body = section.partition('\n')
        if not title.startswith('`'):
            continue
        keys = set()
        while title.startswith('`'):
            match = re.match(r'`([a-z][a-z0-9-]*)` +', title)
            require(match and match[1] in ids and match[1] not in keys,
                    'Unknown or duplicate activity in the guide')
            keys.add(match[1])
            title = title[match.end():]
        require(title.strip() and body.strip(), 'Missing activity heading or guide text')
        covered.update(keys)
    require(covered == ids, 'Every activity needs a guide section')


def build_catalog(root, generated=None):
    rows = []
    base = root / 'skills'
    require(not base.is_symlink(), 'Invalid skills directory')
    for folder in sorted(base.iterdir()):
        require(folder.is_dir() and not folder.is_symlink() and SLUG.fullmatch(folder.name), 'Invalid skill directory')
        require({p.name for p in folder.iterdir()} == {'skill.json', 'SKILL.md'}, 'Unexpected package contents')
        def payload(name):
            path = folder / name
            limit = 100000 if name == 'skill.json' else 12000
            require(path.is_file() and not path.is_symlink(), 'Invalid skill file')
            data = (generated or {}).get(path.relative_to(root).as_posix())
            if data is None:
                require(path.stat().st_size <= limit, 'Invalid skill file')
                data = path.read_bytes()
            require(len(data) <= limit, 'Oversized skill file')
            return data
        body, guide = payload('skill.json'), payload('SKILL.md')
        spec = json.loads(body)
        validate(spec, guide.decode(), folder.name)
        prefix = 'skills/' + folder.name + '/'
        rows.append({**{k: v for k, v in spec.items() if k in HEAD},
                     'count': len(spec['activities']), 'body': body_ref(prefix + 'skill.json', body),
                     'guide': body_ref(prefix + 'SKILL.md', guide)})
    require(rows and len(set(r['command'] for r in rows)) == len(rows), 'Empty catalog or duplicate command')
    return sorted(rows, key=lambda r: (ORDER.index(r['command']) if r['command'] in ORDER else len(ORDER), r['id']))


def make_plan(root):
    apps = featured_apps.build(root)
    sources = {ref['path']: ref for ref in featured_apps.source_refs(apps)}
    packages = workspace_packages.build(root,apps)
    sources.update({ref['path']:ref for project in packages for ref in project['packages'].values()})
    app_sources = set(sources)
    outputs = {featured_apps.CATALOG: json_bytes(apps), workspace_packages.CATALOG: json_bytes(packages)}
    rows = build_catalog(root, outputs)
    manifest = load_manifest(root)
    recorded = {item['path']: item for item in manifest['files']}
    payloads = {row[key]['path'] for row in rows for key in ('body', 'guide')}
    # A renamed package replaces the two files of the previous revision at the same command.
    # Unrelated missing resources still stop the build.
    retired = set()
    by_command = {row['command']: row for row in rows}
    if (root / CATALOG).exists():
        for old in json.loads((root / CATALOG).read_text()):
            current = by_command.get(old['command'])
            if not current or current['id'] == old['id']:
                continue
            require(SLUG.fullmatch(old['id']) and current['revision'] > old['revision'],
                    'Rename requires a newer revision')
            for key, name in [('body', 'skill.json'), ('guide', 'SKILL.md')]:
                path = f"skills/{old['id']}/{name}"
                require(old[key]['path'] == path and recorded.get(path, {}).get('category') == 'skill'
                        and recorded[path]['sha256'] == old[key]['sha256'] and not (root / path).exists(),
                        'Old package still present or absent from the verified inventory')
                retired.add(path)
                del recorded[path]
    outputs[CATALOG] = json_bytes(rows)
    summary = json.loads((root / 'catalogs/summary.json').read_text())
    summary['skills'] = len(rows)
    summary['apps'] = len(apps)
    summary['workspaces'] = len(packages)
    outputs['catalogs/summary.json'] = json_bytes(summary)
    profile = json.loads((root / 'profiles/default.json').read_text())
    profile['skills'] = [row['id'] for row in rows]
    profile['apps'] = [app['slug'] for app in apps]
    profile['workspaces'] = [project['id'] for project in packages]
    profile['files'] = sorted((set(profile['files']) - retired) | app_sources | payloads | {CATALOG, featured_apps.CATALOG, workspace_packages.CATALOG})
    profile['payload_bytes'] = sum(len(outputs[p]) if p in outputs else safe_path(root, p).stat().st_size
                                   for p in profile['files'])
    outputs['profiles/default.json'] = json_bytes(profile)
    actual = {p.relative_to(root).as_posix() for p in resource_files(root)}
    require(not set(recorded) - actual, 'Missing recorded files')
    templates = {p.relative_to(root).as_posix() for p in (root / 'apps').glob('*/*.in')}
    templates.update(f"workspaces/{p['slug']}/course.json" for p in packages if p['lesson_count'])
    tracked = set(outputs) | payloads | SUPPORT | app_sources | templates
    require(not actual - set(recorded) - tracked, 'Unexpected resource files')
    for path in sorted(tracked):
        file = safe_path(root, path)
        require(not file.is_symlink(), 'Symlinked file')
        entry = recorded.setdefault(path, {})
        if path in sources:
            entry.update(sources[path])
        else:
            entry.update(body_ref(path, outputs[path] if path in outputs else file.read_bytes()))
        entry.setdefault('content_type', {'.json': 'application/json', '.py': 'text/x-python',
                                          '.md': 'text/markdown', '.html': 'text/html',
                                          '.svg': 'image/svg+xml', '.png':'image/png', '.zip':'application/zip',
                                          '.in': 'application/json' if path.endswith('.json.in') else 'text/html'}[file.suffix])
        if path in payloads:
            entry.update(category='skill', source={'kind': 'original-typebook-skill'})
        if path in app_sources or path in templates:
            entry.update(category='app', source={'kind': 'original-typebook-app'})
        if path.startswith('workspaces/'):
            entry.update(category='workspace', source={'kind':'original-typebook-workspace'})
        if file.suffix == '.md':
            entry.setdefault('category', 'documentation')
        entry.setdefault('category', 'catalog' if path in (CATALOG, featured_apps.CATALOG, workspace_packages.CATALOG) else 'tooling')
    if any(not (root / p).exists() or (root / p).read_bytes() != outputs[p] for p in (CATALOG, featured_apps.CATALOG, workspace_packages.CATALOG)):
        manifest['revision'] = '2026-12-23-runnable-workspaces'
    manifest['catalogs']['skills'] = {'path': CATALOG}
    manifest['catalogs']['apps'] = {'path': featured_apps.CATALOG}
    manifest['catalogs']['workspaces'] = {'path': workspace_packages.CATALOG}
    manifest.update(counts=summary, files=list(recorded.values()))
    finish_manifest(manifest, outputs)
    return outputs


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--write', action='store_true')
    modes.add_argument('--check', action='store_true')
    args = parser.parse_args()
    require(not transaction_directory(ROOT).exists(), 'Resolve the unfinished resource transaction first')
    plan = make_plan(ROOT)
    changed = [path for path, data in plan.items() if not (ROOT / path).exists() or (ROOT / path).read_bytes() != data]
    if args.check:
        require(not changed, 'Rebuild differs: ' + str(changed))
    if args.write:
        apply_plan(ROOT, plan, changed)
    print(json.dumps({'changed_files': changed}))
