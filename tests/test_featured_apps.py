"""Keep the public source tree, packaged examples and discovery records in sync."""
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import featured_apps as apps
from manifest_io import load_manifest
from rebuild_skills import make_plan
from skill_examples import SavedPage, validate_demo


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


class AppSourcesTest(unittest.TestCase):
    def pages(self, slug):
        for locale in apps.LOCALES:
            yield apps.read_page(ROOT, f'apps/{slug}/{locale}.html', locale)[0]['html']

    def test_document_and_metadata_integrity(self):
        for slug in ('seven-steps', 'cafe', 'beacon-bay'):
            for source in self.pages(slug):
                self.assertIn('<meta name="viewport"', source)
                self.assertIn(':focus-visible', source)
                self.assertEqual(source.count('data-tb="app"'), 1)
                for action in ('checkpoint', 'restore', 'reset'):
                    self.assertEqual(source.count(f'data-tb="{action}"'), 1)

    def test_seven_steps_review_preserves_the_goal_and_note(self):
        for page in self.pages('seven-steps'):
            self.assertEqual(page.count('data-bind="goal"'), 2)
            self.assertEqual(page.count('data-bind="note"'), 2)
            self.assertIn('data-show="review"', page)
            self.assertIn('article:has(section input:not(:checked)) strong', page)
            self.assertEqual(re.findall(r'type="checkbox" data-bind="(d\d)"', page),
                             [f'd{i}' for i in range(1, 8)])

    def test_cafe_correct_replies_are_the_listening_and_typing_targets(self):
        for page in self.pages('cafe'):
            turns = re.findall(r'<article data-show="turn=(\d)">(.*?)</article>', page, re.S)
            self.assertEqual([n for n, _ in turns], list('1234'))
            for n, scene in turns[:3]:
                self.assertIn(f'data-tb="quiz" data-bind="q{n}"', scene)
                correct = re.findall(r'data-tb="right"[^>]*>([^<]+)</button>', scene)
                self.assertEqual(len(correct), 1)
                self.assertEqual(scene.count('data-tb="wrong"'), 1)
                speech = re.findall(r'data-tb="speak" data-text="([^"]+)"', scene)
                practice = re.findall(r'data-tb="type" data-text="([^"]+)"', scene)
                passages = re.findall(r'<p [^>]*data-tb="passage"[^>]*>([^<]+)</p>', scene)
                self.assertEqual(len(speech), 2)
                self.assertEqual(speech, passages)
                self.assertEqual(speech[1:], correct)
                self.assertEqual(practice, correct)
            self.assertIn('data-bind="order"', turns[3][1])

    def test_beacon_art_matches_the_state_in_all_eight_scenes(self):
        for page in self.pages('beacon-bay'):
            scenes = re.findall(r'<section data-show="lamps=(\d{3})">(.*?)</section>', page, re.S)
            self.assertEqual({n for n, _ in scenes}, {format(i, '03b') for i in range(8)})
            for state, scene in scenes:
                lamps = re.findall(r'<div class="tower( on)?">', scene)
                self.assertEqual(''.join('1' if lamp else '0' for lamp in lamps), state)

    def test_cafe_order_slip_has_an_editable_offline_example_and_separate_results(self):
        for page in self.pages('cafe'):
            rounds, slip = page.split('<article data-show="turn=4">')
            self.assertNotRegex(rounds, 'data-from=|data-result=|data-tb="(?:ask|image)"')
            self.assertEqual(rounds.count('data-tb="quiz"'), 3)
            self.assertEqual(rounds.count('data-tb="speak"'), 6)
            self.assertEqual(rounds.count('data-tb="type"'), 3)
            parsed = SavedPage()
            parsed.feed(page)
            parsed.close()
            self.assertEqual(parsed.connections, [('ask', 'order', 'reply'), ('speak', 'reply', None),
                                                  ('type', 'reply', None), ('image', 'reply', 'art')])
            self.assertEqual(parsed.inputs, {'order', 'reply'})
            self.assertEqual(parsed.images, {'art'})
            self.assertEqual(parsed.state['art'], '')
            self.assertEqual(parsed.state['order'], '')
            self.assertEqual(parsed.state['reply'], 'Could I have an iced tea to go, please?')
            self.assertIn('lang="en" rows="2">' + parsed.state['reply'] + '</textarea>', slip)
            self.assertEqual(slip.count('data-tb="update"'), 1)
            self.assertNotIn('data-tb="save"', slip)
            self.assertNotIn('src=', slip)

    def test_invalid_order_slip_field_connections_and_remote_images_fail(self):
        page = next(self.pages('cafe'))
        for original, replacement in [
            ('data-from="order"', 'data-from="order.secret"'),
            ('data-from="order"', 'data-from="turn"'),
            ('data-result="reply"', 'data-result="art"'),
            ('data-result="reply"', 'data-result="order"'),
            ('data-result="art"', 'data-result="unknown"'),
            ('data-from="reply"', 'data-from="order"'),
            ('data-tb="image"', 'data-tb="save"'),
            ('data-tb="ask"', 'data-tb="send"'),
            ('<img data-bind="art"', '<img src="https://example.invalid/" data-bind="art"'),
            ('<img data-bind="art"', '<img srcset="local" data-bind="art"'),
            ('<img data-bind="art"', '<img onerror="run()" data-bind="art"'),
            ('<img data-bind="art"', '<img data-bind="reply"'),
        ]:
            self.assertIn(original, page)
            broken = {'type': 'html', 'title': 'Café', 'html': page.replace(original, replacement, 1)}
            with self.subTest(change=replacement), self.assertRaises(ValueError):
                validate_demo({'id': 'cafe', 'output': 'html'}, 'en', broken)

    def test_app_guide_example_uses_the_published_field_contract(self):
        guide = (ROOT / 'skills/app-studio/SKILL.md').read_text()
        html = guide.split('```html\n', 1)[1].split('```', 1)[0]
        samples = []
        for source in (html, next(self.pages('cafe'))):
            parsed = SavedPage()
            parsed.feed(source)
            parsed.close()
            samples.append((parsed.inputs, parsed.images, parsed.connections))
        self.assertEqual(samples[0], samples[1])

    def test_malformed_or_active_page_is_rejected(self):
        sample = next(self.pages('cafe'))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for bad in [sample + '\n', sample.replace('lang="en"', 'lang="ja"', 1),
                        sample.replace('</main>', ''), sample.replace('<title>', '<title></title><title>'),
                        sample.replace('<body>', '<body onload="run()">'),
                        sample.replace('</body>', '<script>run()</script></body>')]:
                (root / 'en.html').write_bytes(bad.encode())
                with self.assertRaises(ValueError):
                    apps.read_page(root, 'en.html', 'en')

    def test_source_scanner_rejects_unknown_files_and_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / apps.STORY_SOURCE
            src.mkdir(parents=True)
            component = src / 'Book.vue'
            component.write_text('<template>Book</template>')
            self.assertEqual(len(apps.story_sources(root)), 1)
            alias = src / 'Mirror.vue'
            alias.symlink_to(component)
            with self.assertRaises(ValueError):
                apps.story_sources(root)
            alias.unlink()
            (src / 'extra.js').write_text('unlisted')
            with self.assertRaises(ValueError):
                apps.story_sources(root)


class FeaturedCatalogTest(unittest.TestCase):
    def test_editing_one_source_updates_the_example_and_both_catalogs(self):
        # Exercise the complete plan in memory without modifying the editor's files.
        changed = 'apps/seven-steps/ja.html'
        read_bytes = Path.read_bytes

        def edit_title(path):
            data = read_bytes(path)
            if path == ROOT / changed:
                return re.sub(b'<title>.*?</title>', '<title>新しい目標</title>'.encode(), data)
            return data

        with patch.object(Path, 'read_bytes', edit_title):
            plan = make_plan(ROOT)
        page = json.loads(plan[apps.CATALOG])[1]
        self.assertEqual(page['name_i18n']['ja'], '新しい目標')
        example = json.loads(plan[apps.PACKAGE])['activities'][0]['demo_i18n']['ja']
        self.assertIn('<title>新しい目標</title>', example['html'])
        self.assertEqual(page['sources']['ja']['sha256'], hashlib.sha256(example['html'].encode()).hexdigest())
        inventory = json.loads(plan['catalogs/files.json'])['files']
        file = next(r for r in inventory if r['path'] == changed)
        self.assertEqual(file['sha256'], page['sources']['ja']['sha256'])
        descriptor = next(r for r in json.loads(plan['catalogs/skills.json']) if r['id'] == 'app-studio')
        self.assertEqual(descriptor['body']['sha256'], hashlib.sha256(plan[apps.PACKAGE]).hexdigest())
        manifest = json.loads(plan['manifest.json'])
        self.assertEqual(manifest['catalogs']['apps']['sha256'], hashlib.sha256(plan[apps.CATALOG]).hexdigest())

    def test_catalog_and_bundle_rebuild_from_sources(self):
        rows, data = apps.build(ROOT)
        self.assertEqual(rows, read(apps.CATALOG))
        self.assertEqual(data, (ROOT / apps.PACKAGE).read_bytes())
        self.assertEqual([row['slug'] for row in rows], ['storybooks', 'seven-steps', 'cafe', 'beacon-bay'])
        first = rows[0]
        self.assertEqual((first['kind'], first['entry']), ('package', 'storybooks'))
        self.assertNotIn('template', first)
        paths = [r['path'] for r in first['sources']]
        files = [p for p in (ROOT / apps.STORY_SOURCE).rglob('*') if p.is_file()]
        self.assertEqual(paths, sorted(p.relative_to(ROOT).as_posix() for p in files))
        self.assertEqual({p.suffix for p in files}, {'.ts', '.vue'})
        activities = {a['id']: a for a in json.loads(data)['activities']}
        for row, key in zip(rows[1:], ('build', 'cafe', 'web')):
            self.assertEqual(row['kind'], 'template')
            self.assertEqual(row['template'], {'skill': 'app-studio', 'activity': key})
            self.assertEqual(set(row['sources']), set(apps.LOCALES))
            for locale, ref in row['sources'].items():
                example = activities[key]['demo_i18n'][locale]
                self.assertEqual(row['name_i18n'][locale], example['title'])
                self.assertEqual(ref['path'], f"apps/{row['slug']}/{locale}.html")
                self.assertEqual(example['html'].encode('utf-8'), (ROOT / ref['path']).read_bytes())
                validate_demo(activities[key], locale, example)

    def test_profile_uses_catalog_and_skips_duplicate_source_downloads(self):
        rows = read(apps.CATALOG)
        manifest = load_manifest(ROOT)
        files = {item['path']: item for item in manifest['files']}
        profile = read('profiles/default.json')
        self.assertEqual(manifest['catalogs']['apps']['path'], apps.CATALOG)
        self.assertEqual(manifest['counts']['apps'], 4)
        self.assertEqual(profile['apps'], [row['slug'] for row in rows])
        self.assertIn(apps.CATALOG, profile['files'])
        self.assertIn(apps.PACKAGE, profile['files'])
        for ref in apps.source_refs(rows):
            path = ref['path']
            source = (ROOT / path).read_bytes()
            self.assertNotIn(path, profile['files'])
            self.assertEqual(files[path]['category'], 'app')
            self.assertEqual(ref['bytes'], len(source))
            self.assertEqual(ref['sha256'], hashlib.sha256(source).hexdigest())
            self.assertEqual(files[path]['sha256'], ref['sha256'])
