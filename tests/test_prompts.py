"""Build-time companion modes, data isolation and inventory consistency."""
import copy
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import rebuild_prompts as prompts
import import_hf_readers as readers

class PromptTests(unittest.TestCase):
    def setUp(self):
        self.sources = prompts.load_prompts(ROOT)
        self.prompt = copy.deepcopy(next(p for p in self.sources if p['id'] == 'builtin-english-companion'))

    def write_pair(self, root, prompt):
        guide = root / 'prompts' / prompt['id'] / 'SKILL.md'
        guide.parent.mkdir(exist_ok=True)
        guide.write_bytes(prompts.skill_markdown(prompt))
        meta = copy.deepcopy(prompt)
        del meta['prompt_i18n']['en']
        (root / 'prompts' / (prompt['id'] + '.json')).write_bytes(prompts.json_bytes(meta))

    def fixture(self, root):
        for folder in ('catalogs', 'profiles', 'prompts'):
            (root / folder).mkdir()
        sources = []
        for prompt in self.sources:
            self.write_pair(root, prompt)
            entry = prompts.catalog_entry(prompt)
            sources.extend([entry['path'], entry['skill']['path']])
        files = {
            'catalogs/prompts.json': [prompts.catalog_entry(p) for p in self.sources],
            'catalogs/summary.json': {'books': 100, 'prompts': 3},
            'profiles/default.json': {'books': ['untouched-book'], 'prompts': list(prompts.CORE),
                                     'files': ['catalogs/prompts.json', *sources], 'payload_bytes': 0},
        }
        for name, value in files.items():
            (root / name).write_bytes(prompts.json_bytes(value))
        (root / 'manifest.json').write_bytes(prompts.json_bytes({
            'schema_version': 1, 'revision': 'before',
            'files': [{'path': name, 'source': {'kind': 'preserved-source'}} for name in [*files, *sources]]}))

    def test_sources_and_counts(self):
        self.assertEqual(tuple(p['id'] for p in self.sources), prompts.CORE)
        self.assertEqual(len(self.sources), 3)
        for p in self.sources:
            prompts.validate_prompt(p)
            self.assertEqual(set(p['title_i18n']), {'en', 'zh-CN', 'ja'})
            self.assertEqual(set(p['prompt_i18n']), {'en', 'zh-CN', 'ja'})
            self.assertEqual(p['name'], p['title_i18n']['en'])
            self.assertNotEqual(p['name'], p['title_i18n']['zh-CN'])
            self.assertNotEqual(p['name'], p['title_i18n']['ja'])

    def test_markdown_is_the_only_english_source_and_committed_bytes_match(self):
        profile = json.loads((ROOT / 'profiles/default.json').read_text())
        inventory = {f['path']: f for f in prompts.load_manifest(ROOT)['files']}
        for p in self.sources:
            with self.subTest(pid=p['id']):
                entry = prompts.catalog_entry(p)
                meta = json.loads((ROOT / entry['path']).read_text())
                self.assertEqual(set(meta), prompts.METADATA | {'prompt_i18n'})
                self.assertEqual(set(meta['prompt_i18n']), {'zh-CN', 'ja'})
                guide = entry['skill']
                self.assertEqual(guide['path'], f"prompts/{p['id']}/SKILL.md")
                data = (ROOT / guide['path']).read_bytes()
                self.assertEqual(guide['bytes'], len(data))
                self.assertEqual(guide['sha256'], hashlib.sha256(data).hexdigest())
                self.assertEqual(guide, {k: inventory[guide['path']][k] for k in guide})
                self.assertEqual(profile['prompts'], [])
                self.assertTrue({guide['path'], entry['path'], 'catalogs/prompts.json'}.isdisjoint(profile['files']))
                self.assertEqual(data.decode().split('\n---\n\n', 1)[1], p['prompt_i18n']['en'] + '\n')
                for body in p['prompt_i18n'].values():
                    self.assertNotIn('typebook-ui', body)
                    self.assertNotIn('typebook-artifact', body)

    def test_markdown_header_and_contents_are_required_and_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root)
            path = root / prompts.catalog_entry(self.prompt)['skill']['path']
            original = path.read_text()
            for value in ('', original.replace('name: builtin-', 'name: other-'),
                          original.replace('description: ', 'description: wrong '),
                          original + '{{unexpected}}\n', original.rstrip(),
                          original + ('z' * 16384)):
                path.write_text(value)
                with self.subTest(prefix=value[:45]), self.assertRaises(ValueError):
                    prompts.load_prompts(root)
            path.unlink()
            with self.assertRaisesRegex(ValueError, 'Missing or invalid SKILL.md'):
                prompts.load_prompts(root)
            other = root / 'other.md'
            other.write_text(original)
            path.symlink_to(other)
            with self.assertRaisesRegex(ValueError, 'Missing or invalid SKILL.md'):
                prompts.load_prompts(root)

    def test_guide_change_updates_catalog_without_touching_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root)
            entry = prompts.catalog_entry(self.prompt)
            meta = (root / entry['path']).read_bytes()
            guide = root / entry['skill']['path']
            guide.write_text(guide.read_text() + '\nExtra teaching instruction.\n')
            plan = prompts.make_plan(root)
            updated = next(r for r in json.loads(plan['catalogs/prompts.json']) if r['id'] == entry['id'])
            self.assertNotEqual(updated['skill']['sha256'], entry['skill']['sha256'])
            self.assertEqual(updated['skill']['sha256'], hashlib.sha256(guide.read_bytes()).hexdigest())
            self.assertEqual(meta, (root / entry['path']).read_bytes())
            self.assertNotIn(entry['skill']['path'], plan)

    def test_description_punctuation_is_quoted_in_yaml(self):
        self.prompt['description'] = self.prompt['description_i18n']['en'] = 'One card: a "quote" #1.'
        description = prompts.skill_header(self.prompt).splitlines()[2].removeprefix('description: ')
        self.assertEqual(json.loads(description), self.prompt['description'])

    def test_only_builtin_pairs_are_allowed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root)
            extra = root / 'prompts/extra.json'
            extra.write_text('{}')
            with self.assertRaisesRegex(ValueError, 'exactly three'):
                prompts.load_prompts(root)
            extra.unlink()
            (root / 'prompts/builtin-typing-article.json').unlink()
            with self.assertRaisesRegex(ValueError, 'exactly three'):
                prompts.load_prompts(root)

    def test_invalid_selection_metadata_rejected(self):
        for key, value in [('selection_group', 'unknown'), ('selection_group', []),
                           ('selection_group_i18n', {'en': 'Images'}),
                           ('selection_group_i18n', prompts.SELECTION_GROUPS['reading-writing']),
                           ('selection_tier', 'optional'), ('selection_tier', 'hidden'),
                           ('description_i18n', {'en': self.prompt['description']}),
                           ('description_i18n', None)]:
            bad = copy.deepcopy(self.prompt)
            bad[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                prompts.validate_prompt(bad)
        for key in prompts.METADATA:
            bad = copy.deepcopy(self.prompt)
            del bad[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                prompts.validate_prompt(bad)
        for value in ('', ' padded ', 'bad\u202etext', None, 5):
            bad = copy.deepcopy(self.prompt)
            bad['description_i18n']['ja'] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'Invalid localized description'):
                prompts.validate_prompt(bad)
        bad = copy.deepcopy(self.prompt)
        bad['description_i18n']['en'] = 'Different description.'
        with self.assertRaisesRegex(ValueError, 'English description differs'):
            prompts.validate_prompt(bad)
        bad = copy.deepcopy(next(p for p in self.sources if p['id'] == 'builtin-english-only'))
        bad['selection_tier'] = 'optional'
        with self.assertRaisesRegex(ValueError, 'Invalid built-in settings'):
            prompts.validate_prompt(bad)

    def test_modes_stay_localized_without_variables(self):
        for p in self.sources:
            for locale, body in p['prompt_i18n'].items():
                self.assertEqual(prompts.render_prompt(p, locale), body)
                self.assertNotIn('{{', body)
                self.assertIn('A1', body)
                self.assertIn('B1', body)
            self.assertEqual(prompts.render_prompt(p, 'fr'), p['prompt_i18n']['en'])
            self.assertEqual(len(set(p['prompt_i18n'].values())), 3)

    def test_builtins_keep_identity_and_routing(self):
        self.assertEqual(set(prompts.CORE), {'builtin-english-companion', 'builtin-english-only', 'builtin-typing-article'})
        for p in self.sources:
            if p['id'] in prompts.CORE:
                self.assertEqual(p['variables'], [])
                for body in p['prompt_i18n'].values():
                    self.assertNotIn('Yuki', body)
                    self.assertNotIn('Lafei', body)

    def test_companion_models_correction_and_first_language_support(self):
        for locale, phrase in [('en', 'first language'), ('zh-CN', '第一语言'), ('ja', '第一言語')]:
            body = prompts.render_prompt(self.prompt, locale)
            self.assertIn('you went there yesterday', body)
            self.assertIn(phrase, body)

    def test_english_only_remains_monolingual_without_forced_questions(self):
        prompt = next(p for p in self.sources if p['id'] == 'builtin-english-only')
        expectations = {
            'en': ['Do not switch languages', 'bilingual translations', 'emoji', 'CJK', 'at most one', 'Never force'],
            'zh-CN': ['不切换语言', '不做双语', '表情符号', '中日韩', '最多一个', '无需每次'],
            'ja': ['言語を変え', '対訳', '絵文字', '中国語・日本語・韓国語', '一つまで', '無理に質問'],
        }
        for locale, phrases in expectations.items():
            for phrase in phrases:
                self.assertIn(phrase, prompt['prompt_i18n'][locale])

    def test_typing_mode_returns_only_keyboard_ready_text(self):
        by_id = {p['id']: p for p in self.sources}
        typing = by_id['builtin-typing-article']['prompt_i18n']['en']
        for phrase in ('B1', '180 words', 'only the passage as plain text', 'keyboard punctuation', 'Omit titles'):
            self.assertIn(phrase, typing)
        self.assertEqual(by_id['builtin-typing-article']['display_type'], 'reading')

    def test_invalid_prompt_locales_and_duplicated_english_rejected(self):
        for value in ({'en': self.prompt['prompt_i18n']['en']}, [], None,
                      {'en': self.prompt['prompt_i18n']['en'], 'zh': '翻译', 'ja': '翻訳'}):
            bad = copy.deepcopy(self.prompt)
            bad['prompt_i18n'] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'Invalid prompt locales'):
                prompts.validate_prompt(bad)
        bad = copy.deepcopy(self.prompt)
        del bad['prompt_i18n']
        with self.assertRaisesRegex(ValueError, 'Unexpected or missing skill field'):
            prompts.validate_prompt(bad)
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root)
            path = root / 'prompts' / (self.prompt['id'] + '.json')
            path.write_bytes(prompts.json_bytes(self.prompt))
            with self.assertRaisesRegex(ValueError, 'Expected two translations'):
                prompts.load_prompts(root)
        for value in ('', ' padded ', 'bad\u202etext', None, 5):
            bad = copy.deepcopy(self.prompt)
            bad['prompt_i18n']['ja'] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'Invalid localized prompt'):
                prompts.validate_prompt(bad)

    def test_invalid_translations_rejected(self):
        for value in ({'en': self.prompt['name']}, [], {'en': self.prompt['name'], 'zh': '卡片', 'ja': 'カード'}):
            bad = copy.deepcopy(self.prompt)
            bad['title_i18n'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                prompts.validate_prompt(bad)
        for value in ('', ' padded ', 'bad\nline', 'bad\u202etext', None, 5):
            bad = copy.deepcopy(self.prompt)
            bad['title_i18n']['zh-CN'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                prompts.validate_prompt(bad)

    def test_english_fallback_equality_required(self):
        self.prompt['title_i18n']['en'] = 'A different title'
        with self.assertRaisesRegex(ValueError, 'English title differs'):
            prompts.validate_prompt(self.prompt)

    def test_invalid_types_and_enums_rejected(self):
        for key, value in [('id', '../escape'), ('source_type', 'private'), ('display_type', 'reading'),
                           ('output_type', 'audio'), ('extra', 'field'), ('category', 'unknown'),
                           ('cefr_levels', ['A3']), ('tags', ['card', 'card']), ('skill', {}),
                           ('prompt', ''), ('variables', None)]:
            bad = copy.deepcopy(self.prompt)
            bad[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                prompts.validate_prompt(bad)

    def test_catalog_metadata_matches_sources(self):
        catalog = json.loads((ROOT / 'catalogs/prompts.json').read_text())
        by_id = {p['id']: p for p in self.sources}
        self.assertEqual(set(by_id), {p['id'] for p in catalog})
        for item in catalog:
            self.assertEqual(item, prompts.catalog_entry(by_id[item['id']]))
            self.assertNotIn('prompt', item)
            self.assertNotIn('prompt_i18n', item)

    def test_no_duplicate_bodies(self):
        self.assertEqual(len({p['prompt_i18n']['en'] for p in self.sources}), len(self.sources))

    def test_filename_and_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root)
            source = root / f"prompts/{self.prompt['id']}.json"
            wrong = root / 'prompts/builtin-english-only.json'
            source.write_bytes(wrong.read_bytes())
            with self.assertRaisesRegex(ValueError, 'filename/ID mismatch'):
                prompts.load_prompts(root)
            source.unlink()
            source.symlink_to(wrong)
            with self.assertRaisesRegex(ValueError, 'Symlinked prompt'):
                prompts.load_prompts(root)

    def test_plan_is_idempotent_and_preserves_other_resources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root)
            first = prompts.make_plan(root)
            self.assertEqual(json.loads(first['catalogs/summary.json'])['books'], 100)
            self.assertEqual(json.loads(first['profiles/default.json'])['books'], ['untouched-book'])
            self.assertEqual(json.loads(first['profiles/default.json'])['files'], [])
            for name, data in first.items():
                (root / name).write_bytes(data)
            second = prompts.make_plan(root)
            self.assertEqual(first, second)
            self.assertEqual(json.loads(first['manifest.json'])['revision'], 'before')
            for item in prompts.load_manifest(root)['files']:
                if item['path'] not in ('catalogs/file-sources.json', 'catalogs/files.json'):
                    self.assertEqual(item['source'], {'kind': 'preserved-source'})

    def test_untracked_private_file_and_missing_recorded_file_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root)
            private = root / 'private.txt'
            private.write_text('Not a resource')
            with self.assertRaisesRegex(ValueError, 'Unexpected local files'):
                prompts.make_plan(root)
            private.unlink()
            manifest = json.loads((root / 'manifest.json').read_text())
            manifest['files'].append({'path': 'missing-original.txt'})
            (root / 'manifest.json').write_bytes(prompts.json_bytes(manifest))
            with self.assertRaisesRegex(ValueError, 'Removing recorded files'):
                prompts.make_plan(root)

    def test_repository_plan_has_no_changes(self):
        for name, data in prompts.make_plan(ROOT).items():
            self.assertEqual((ROOT / name).read_bytes(), data, name)

    def test_noop_book_import_preserves_prompt_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for folder in ('catalogs', 'profiles'):
                (root / folder).mkdir()
            files = {'catalogs/books.json': [], 'catalogs/summary.json': {'books': 0, 'chapters': 0, 'prompts': 3},
                     'profiles/default.json': {'books': [], 'files': [], 'payload_bytes': 0}}
            for name, value in files.items():
                (root / name).write_bytes(prompts.json_bytes(value))
            (root / 'manifest.json').write_bytes(prompts.json_bytes({'schema_version': 1, 'revision': 'newer-prompt-catalog',
                                                                    'files': [{'path': p} for p in files]}))
            plan = readers.make_plan(root, {'import_id': 'test', 'revision': 'older-book-import'}, [], {})
            self.assertEqual(json.loads(plan['manifest.json'])['revision'], 'newer-prompt-catalog')
            self.assertEqual(json.loads(plan['catalogs/summary.json'])['prompts'], 3)


if __name__ == '__main__':
    unittest.main()
