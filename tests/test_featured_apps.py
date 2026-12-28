"""Keep the public source tree, packaged examples and discovery records in sync."""
from base64 import b64decode
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from zipfile import ZipFile
import shutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import featured_apps as apps
import app_package
from manifest_io import load_manifest
from rebuild_skills import make_plan
from skill_examples import SavedPage, validate_demo


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


class AppSourcesTest(unittest.TestCase):
    def pages(self, slug):
        # App Studio's compact offline lessons are independent of the featured applications.
        activity = {'seven-steps':'build', 'cafe':'cafe', 'beacon-bay':'web'}[slug]
        entries = read('skills/app-studio/skill.json')['activities']
        example = next(v for v in entries if v['id']==activity)['demo_i18n']
        for locale in apps.LOCALES:
            yield example[locale]['html']

    def test_storyboard_uses_the_book_and_hosted_actions(self):
        for locale in apps.LOCALES:
            html = (ROOT / f'apps/storybooks/{locale}.html').read_text()
            state = read(f'apps/storybooks/{locale}.data.json')
            self.assertTrue(state['pagesVisible'])
            self.assertFalse(state['daily'])
            self.assertIn('data-then="dailyDraft" data-fields="topic,level,length"', html)
            self.assertIn('data-fields="line,gloss,level" data-then="polish"', html)
            self.assertIn('data-tb="publish-book" data-from="book"', html)
            self.assertNotIn('data-tb="books"', html)
            self.assertNotIn('排版副本', html)
            for page in state['book']['pages']:
                self.assertIn(page['phrase'], page['text'])
            for i in range(8):
                self.assertIn(f'data-show="book.pages.{i}.text"', html)
                self.assertIn(f'data-from="voice{i+1}"', html)
                self.assertIn(f'data-action="edit{i+1}"', html)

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

class FeaturedCatalogTest(unittest.TestCase):
    def test_game_filter_and_phone_presentation_are_independent(self):
        rows = json.loads((ROOT / apps.CATALOG).read_text())
        games = [row for row in rows if row.get('category') == 'game']
        self.assertEqual(len(games), 10)
        self.assertIn('reply-rush', {row['slug'] for row in games})
        self.assertTrue(all('surface' not in row for row in games))
        for lang in apps.LOCALES:
            portable = [row['slug'] for row in rows
                        if 'data-presentation="game@1"' in (ROOT / row['sources'][lang]['path']).read_text()]
            self.assertCountEqual(portable, ['sentence-express', 'pair-cafe'])
        for tag in ['<main data-tb="app" data-state-file="data.json" data-presentation="game@2">',
                    '<main data-tb="app" data-state-file="data.json" data-presentation="game@1" data-surface="typing@1">',
                    '<section data-presentation="game@1">']:
            with self.assertRaises(ValueError):
                apps.Page().feed(tag)

    def test_default_profile_includes_each_standalone_page_once(self):
        catalog = apps.build(ROOT)
        self.assertEqual(catalog, read(apps.CATALOG))
        profile = read('profiles/default.json')
        self.assertEqual(profile['apps'], ['storybooks', 'listen-and-read', 'casebook', 'field-trip', 'airwaves','word-snake','episode-vocab','zombie-sniper','trail-journal','chapter-atlas','typing-studio','word-orbit','word-switch-sprint','word-trail','word-cascade','reply-rush',
                'night-reader', 'paragraph-lens', 'key-beacon', 'proof-desk',
                'echo-room', 'message-workshop', 'sentence-express', 'pair-cafe'])
        inventory = {f['path']: f for f in load_manifest(ROOT)['files']}
        refs = list(apps.source_refs(catalog))
        self.assertEqual(len(refs), 381)
        for path in {ref['path'] for ref in refs}:
            self.assertEqual(profile['files'].count(path), 1)
        self.assertNotIn('workspaces', profile)
        self.assertEqual(len({app['cover']['sha256'] for app in catalog}), len(catalog))
        for app in catalog:
            self.assertEqual(app['kind'], 'app')
            self.assertEqual(app['cover'], apps.read_cover(ROOT,app['slug']))
            self.assertEqual(profile['files'].count(app['cover']['path']), 1)
            self.assertEqual(set(app['sources']), set(apps.LOCALES))
            for locale, ref in app['sources'].items():
                path = ref['path']
                self.assertEqual(profile['files'].count(path), 1)
                data = (ROOT / path).read_bytes()
                self.assertEqual(len(data), ref['bytes'])
                self.assertEqual(hashlib.sha256(data).hexdigest(), ref['sha256'])
                self.assertEqual(inventory[path]['sha256'], ref['sha256'])
                page = apps.read_page(ROOT, path, locale, surface=app.get('surface'), offline=app.get('offline',False))[0]
                self.assertEqual(page['title'], app['name_i18n'][locale])
                self.assertIn(':focus-visible', page['html'])
                if 'surface' in app:
                    self.assertNotIn('<script', page['html'])
                    self.assertEqual(app['hooks'], ['files'])
                    self.assertIn('data-surface="' + app['surface'] + '"', page['html'])
                elif app.get('offline'):
                    self.assertEqual(app['hooks'], ['files','speak','storage','type'])
                    self.assertNotIn('data-tb="ask"', page['html'])
                else:
                    self.assertIn('TypeBook.result', page['html'])
                self.assertNotIn('⟦', page['html'])
                self.assertNotIn('localStorage', page['html'])

    def test_route_packages_have_scoped_standalone_examples_in_all_locales(self):
        catalog = {row['slug']: row for row in apps.build(ROOT)}
        for slug, surface in [('chapter-atlas', 'reading@1'), ('typing-studio', 'typing@1'),
                              ('night-reader', 'reading@1'), ('paragraph-lens', 'reading@1'),
                              ('proof-desk', 'typing@1'), ('key-beacon', 'typing@1')]:
            row = catalog[slug]
            self.assertEqual(row['surface'], surface)
            for locale in apps.LOCALES:
                with ZipFile(ROOT / row['packages'][locale]['path']) as package:
                    entry = json.loads(package.read('resources/0001.json'))
                    files = {f['name']: f for f in entry['assets']}
                    example = json.loads(files['surface-example.json']['data'])
                    self.assertTrue(apps.surface_example(example))
                    self.assertLess(len(files['surface-example.json']['data'].encode()), 5120)
                    if surface == 'reading@1':
                        self.assertGreater(len(set(c['text'] for c in example['chapters'])), 1)
                    elif slug == 'typing-studio':
                        self.assertIn('<details class="copy" open>', entry['content']['html'])
                        self.assertIn('data-follow="cursor"', entry['content']['html'])
                        self.assertIn('overflow:auto', entry['content']['html'])
                    else:
                        self.assertIn('data-slot="retry"',entry['content']['html'])
                        self.assertIn('data-slot="input"',entry['content']['html'])
                        extra = 'key' if slug == 'key-beacon' else 'errors'
                        self.assertIn('data-slot="' + extra + '"',entry['content']['html'])

    def test_invalid_slot_or_active_markup_cannot_be_catalogued(self):
        html = (ROOT / 'apps/typing-studio/en.html').read_text()
        for old, new in [('typing@1', 'typing@2'), ('typing@1', 'reading@1'),
                         ('data-slot="input"', 'data-slot="text"'), ('data-slot="input"', 'data-slot="other"'),
                         ('data-slot="input"', 'data-bind="draft"'), ('data-slot="input"', 'data-slot="input" readonly'),
                         ('<footer>', '<footer data-tb="ask">'), ('<div class="source"', '<i class="source"'),
                         ('<body>', '<body><script type="text/typebook">start()</script>')]:
            with self.subTest(new=new), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root/'test.html').write_text(html.replace(old,new,1))
                shutil.copy(ROOT/'apps/typing-studio/en.data.json', root/'en.data.json')
                with self.assertRaises(ValueError):
                    apps.read_page(root,'test.html','en',surface='typing@1')

    def test_sniper_lobby_leaves_launch_to_host_and_keeps_deck_actions(self):
        for locale in apps.LOCALES:
            prefix = f'apps/zombie-sniper/{locale}'
            page = (ROOT / (prefix + '.html')).read_text()
            anchor = '<div class="sniper-lobby-actions" data-sniper-lobby-actions="1"></div>'
            self.assertEqual(page.count(anchor), 1)
            self.assertLess(page.index('</header>'), page.index(anchor))
            self.assertLess(page.index(anchor), page.index('class="sniper-warmup"'))
            self.assertNotRegex(page, r'Press ▶ above|点上方|上の ▶')
            self.assertIn('class="sniper-deck-tools"', page)
            self.assertIn('data-tb="keep" data-from="title"', page)
            self.assertIn('data-tb="works"', page)
            self.assertIn('data-tb="ask" data-fields="topic" data-then="generate"', page)
            self.assertEqual(read(prefix + '.data.json')['sniperWords'],
                             read(prefix + '.examples.json')[0]['words'])

    def test_word_switch_sprint_contains_a_trilingual_deck_with_plausible_distractors(self):
        for locale in apps.LOCALES:
            base = f'apps/word-switch-sprint/{locale}'
            words = read(base+'.examples.json')
            self.assertEqual(len({item['word'] for item in words}), 24)
            self.assertEqual(len({item['meaning'] for item in words}), 24)
            self.assertEqual([sum(item['group']==i for item in words) for i in range(8)], [3]*8)
            for item in words:
                self.assertIn(item['word'], item['example'].lower())
            html = (ROOT / (base+'.html')).read_text()
            self.assertIn('data-word-switch="1"',html)
            self.assertNotRegex(html, 'data-tb="(?:ask|image|publish-book)"')
            with ZipFile(ROOT / (base+'.typebook.zip')) as package:
                entry = json.loads(package.read('resources/0001.json'))
                self.assertEqual({f['name'] for f in entry['assets']}, {'data.json','examples.json','cover.png'})

    def test_reply_rush_packages_have_two_distinct_original_replies_per_scene(self):
        baseline = None
        for locale in apps.LOCALES:
            prefix = f'apps/reply-rush/{locale}'
            state = read(prefix + '.data.json')
            self.assertEqual(state['replyRush'], 1)
            scenes = state['scenes']
            self.assertEqual(len({scene['id'] for scene in scenes}), 6)
            for start in (0, 3):
                self.assertEqual({scene['actor'] for scene in scenes[start:start + 3]},
                                 {'aunt', 'boss', 'cousin'})
            shared = []
            for scene in scenes:
                self.assertEqual(len(scene['options']), 2)
                for field in ('text', 'reaction', 'label'):
                    self.assertEqual(len({choice[field] for choice in scene['options']}), 2)
                for choice in scene['options']:
                    self.assertRegex(choice['text'], r"^[A-Za-z ,.!?']{8,38}$")
                    self.assertTrue(choice['gloss'] and choice['note'])
                shared.append((scene['id'], scene['prompt'], [(choice['text'], choice['reaction'])
                               for choice in scene['options']]))
            self.assertEqual(state['sample'], scenes[0]['options'][0]['text'])
            if baseline is not None:
                self.assertEqual(baseline, shared)
            baseline = shared
            page = (ROOT / (prefix + '.html')).read_text()
            self.assertIn('class="reply-rush-fallback"', page)
            self.assertIn('data-action="change-tone"', page)
            self.assertNotRegex(page, r'data-tb="(?:ask|image|publish-book)"')
            with ZipFile(ROOT / (prefix + '.typebook.zip')) as package:
                entry = json.loads(package.read('resources/0001.json'))
                files = {file['name']: file for file in entry['assets']}
                self.assertEqual(set(files), {'data.json', 'examples.json', 'cover.png'})
                self.assertEqual(json.loads(files['data.json']['data']), state)
                tips = json.loads(files['examples.json']['data'])
                self.assertEqual(len(tips), len(scenes))
                self.assertEqual(state['sampleHint'], tips[0]['hint'])
                self.assertTrue(all(tip['hint'].strip() for tip in tips))

    def test_word_orbit_carries_localized_cards_and_real_rotation(self):
        for locale in apps.LOCALES:
            prefix = f'apps/word-orbit/{locale}'
            cards = read(prefix + '.examples.json')
            state = read(prefix + '.data.json')
            self.assertEqual(len({entry['word'] for entry in cards}), 32)
            self.assertEqual({row['group'] for row in cards}, {'home','out','food','daily'})
            self.assertTrue(all(re.fullmatch(r'[a-z]{3,7}', row['word']) for row in cards))
            self.assertEqual(sorted(row['letter'] for row in state['tiles']), sorted(cards[0]['word'].upper()))
            self.assertEqual(state['pinned'], [])
            page = (ROOT / (prefix + '.html')).read_text()
            self.assertIn('perspective:', page)
            self.assertIn('transform-style:preserve-3d', page)
            self.assertIn('prefers-reduced-motion', page)
            self.assertNotRegex(page, r'localStorage|fetch\(|audio/|data-tb="image"|data-tb="ask"')

    def test_listen_and_read_bank_answers_match_each_localized_passage(self):
        originals = []
        for locale in apps.LOCALES:
            prefix = f'apps/listen-and-read/{locale}'
            starter = read(prefix + '.data.json')
            html = (ROOT / (prefix + '.html')).read_text()
            self.assertNotRegex(html, r'data-tb="(?:ask|image)"|fetch\(|localStorage')
            self.assertIn('data-narration="segments"', html)
            self.assertIn('data-tb="rate" data-bind="pace"', html)
            self.assertEqual(html.count('data-tb="part"'), 3)
            self.assertIn('data-tb="listen-practice" data-action="create"', html)
            self.assertIn('data-tb="listen-practice" data-action="mine"', html)
            self.assertNotIn('personal', starter)
            self.assertNotIn('lastRun', starter)
            stories = []
            for name in ('basics', 'everyday', 'insight'):
                bank = read(f'{prefix}.{name}.json')
                self.assertEqual(len(bank), 8)
                stories.extend(bank)
            self.assertEqual(len({row['title'] for row in stories}), 24)
            first = stories[0]
            self.assertEqual(starter['title'], first['title'])
            self.assertEqual(starter['hints'], first['hints'])
            self.assertEqual([starter[f'p{i}'] for i in range(3)], first['paragraphs'])
            self.assertEqual(starter['full'], '\n\n'.join(first['paragraphs']))
            self.assertEqual(starter['words'], len(starter['full'].split()))
            self.assertEqual(starter['records'], {})
            english = []
            for story in stories:
                paragraphs = story['paragraphs']
                self.assertEqual(len(paragraphs), 3)
                self.assertLessEqual(len('\n\n'.join(paragraphs)), 2000)
                self.assertTrue(all(p.strip() for p in paragraphs))
                self.assertEqual(len(story['hints']), 3)
                for hint in story['hints']:
                    self.assertEqual(len([s for s in hint.split('·') if s.strip()]), 2)
                questions = story['questions']
                self.assertEqual(len(questions), 4)
                self.assertEqual(len({q['prompt'] for q in questions}), 4)
                self.assertEqual(len({q['quote'] for q in questions}), 4)
                for q in questions:
                    with self.subTest(locale=locale, story=story['title'], question=q['prompt']):
                        self.assertTrue(q['prompt'].endswith('?'))
                        self.assertEqual(len(q['options']), 3)
                        self.assertEqual(len({o.strip() for o in q['options'] if o.strip()}), 3)
                        self.assertIs(type(q['answer']), int)
                        self.assertIn(q['answer'], range(3))
                        self.assertTrue(q['why'].strip())
                        self.assertTrue(q['quote'].strip())
                        self.assertEqual(sum(q['quote'] in p for p in paragraphs), 1)
                        english.append((story['title'], paragraphs, q['prompt'], q['options'],
                                        q['answer'], q['quote']))
            self.assertEqual(len(english), 96)
            if originals:
                self.assertEqual(english, originals)
            originals = english

    def test_featured_apps_are_portable_and_do_not_contain_personal_data(self):
        catalog = apps.build(ROOT)
        self.assertEqual(catalog, read(apps.CATALOG))
        for project in catalog:
            for locale in apps.LOCALES:
                ref = project['packages'][locale]
                self.assertEqual(hashlib.sha256((ROOT/ref['path']).read_bytes()).hexdigest(), ref['sha256'])
                with ZipFile(ROOT/ref['path']) as archive:
                    manifest = json.loads(archive.read('manifest.json'))
                    checksum = manifest.pop('checksum')
                    self.assertEqual(checksum, hashlib.sha256(app_package.compact(manifest)).hexdigest())
                    self.assertEqual(manifest['format'], 'typebook-workspace')
                    self.assertFalse(manifest['progress'])
                    self.assertEqual(manifest['chats'], [])
                    self.assertEqual(manifest['direct'], 1+len(project['files'][locale]))
                    self.assertEqual(len(archive.namelist()), 1 + manifest['direct'])
                    rows = {}
                    for index, part in enumerate(manifest['items'], 1):
                        self.assertEqual(part['file'], f'resources/{index:04}.json')
                        raw = archive.read(part['file'])
                        self.assertEqual((len(raw),hashlib.sha256(raw).hexdigest()),(part['bytes'],part['sha256']))
                        item = json.loads(raw)
                        self.assertNotIn(item['handle'], rows)
                        rows[item['handle']] = item
                    self.assertEqual(rows[manifest['entry']]['slug'],project['slug'])
                    for item in rows.values():
                        if item['kind']=='app':
                            self.assertNotIn('save',item)
                            self.assertNotIn('works',item)
                            self.assertIn('data-state-file="data.json"',item['content']['html'])
                            self.assertNotIn('data-state=',item['content']['html'])
                            for asset in item['assets']:
                                source=rows[asset['key']]
                                self.assertEqual(asset['data'],source['data'] if source['kind']=='image'
                                                 else b64decode(source['content']['data']).decode('utf-8'))

    def test_app_generation_fails_closed_for_unlisted_files_and_changed_packages(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(ROOT/'apps',root/'apps')
            apps.build(root,write=True)
            path = root/'apps/casebook/en.typebook.zip'
            path.write_bytes(path.read_bytes()[:100])
            with self.assertRaisesRegex(ValueError,'Regenerate'):
                apps.build(root)
            apps.build(root,write=True)
            (root/'apps/casebook/private.txt').write_text('do not include')
            with self.assertRaisesRegex(ValueError,'Unexpected file'):
                apps.build(root)

    def test_sources_rebuild_byte_for_byte(self):
        for path, data in make_plan(ROOT).items():
            self.assertEqual((ROOT / path).read_bytes(), data, path)

    def test_malformed_or_active_page_is_rejected(self):
        raw = (ROOT / 'apps/storybooks/en.html').read_text()
        for before, after in [
            ('<body>', '<body onload="x()">'),
            ('<body>', '<body><script>run()</script>'),
            ('<body>', '<body><iframe></iframe>'),
            ('data-fields="topic,level,length"', 'data-fields="topic,unknown"'),
            ('data-then="generate"', 'data-then="a.b"'),
            ('data-result="art1"', 'data-result="missing"'),
            ('<img data-bind', '<img src="https://example.invalid/test" data-bind'),
            ('lang="en"', 'lang="ja"'),
            ('</main>', '</article>'),
        ]:
            self.assertIn(before,raw)
            with self.subTest(replacement=after), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root / 'test.html').write_text(raw.replace(before,after,1))
                shutil.copyfile(ROOT/'apps/storybooks/en.data.json',root/'en.data.json')
                with self.assertRaises(ValueError):
                    apps.read_page(root,'test.html','en')

    def test_sources_are_localized_and_unlisted_files_are_rejected(self):
        with self.assertRaises(ValueError):
            apps.localize('⟦One|二⟧','en')
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            page = root/'apps'/'casebook'
            page.mkdir(parents=True)
            spec = [a for a in read(apps.FEATURED) if a['slug']=='casebook']
            (root/apps.FEATURED).write_text(json.dumps(spec))
            (page/'app.html.in').write_text((ROOT/'apps/casebook/app.html.in').read_text())
            for name in ('data.json.in', 'examples.json.in', 'cover.png'):
                shutil.copyfile(ROOT/'apps/casebook'/name, page/name)
            cover=page/'cover.svg'
            with self.assertRaises(ValueError):
                apps.build(root,write=True)
            cover.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 162"><script/></svg>')
            with self.assertRaises(ValueError):
                apps.build(root,write=True)
            cover.write_bytes((ROOT/'apps/casebook/cover.svg').read_bytes())
            apps.build(root,write=True)
            (page/'en.html').write_text('edited output')
            with self.assertRaises(ValueError):
                apps.build(root)
            apps.build(root,write=True)
            extra = page/'unknown.html'
            extra.write_text('unlisted')
            with self.assertRaises(ValueError):
                apps.build(root)
            extra.unlink()
            extra.symlink_to('en.html')
            with self.assertRaises(ValueError):
                apps.build(root)


if __name__ == '__main__':
    unittest.main()
