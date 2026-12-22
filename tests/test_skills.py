import copy
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from rebuild_skills import build_catalog, make_plan, validate


class LessonExample(HTMLParser):
    def __init__(self):
        super().__init__()
        self.buttons = {}
        self.words = {}
        self.in_quiz = False

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag in {'script', 'iframe', 'form', 'a'} or any(k.startswith('on') for k in attrs):
            raise ValueError('The lesson must work without scripts or external interactions')
        action = attrs.get('data-tb')
        if action == 'quiz' and tag == 'section':
            self.in_quiz = True
        if tag == 'button':
            self.buttons[action] = (self.in_quiz, attrs.get('data-text', ''))
        if 'data-word' in attrs:
            self.words[attrs['data-word']] = (attrs.get('data-clue'), attrs.get('data-example'))

    def handle_endtag(self, tag):
        if tag == 'section':
            self.in_quiz = False


class StudySkillsTest(unittest.TestCase):
    def test_complete_and_reproducible(self):
        catalog = build_catalog(ROOT)
        self.assertEqual([r['command'] for r in catalog], ['english', 'typing', 'create'])
        self.assertEqual(sum(row['count'] for row in catalog), 11)
        for row in catalog:
            self.assertGreaterEqual(row['revision'], 2)
            guide = (ROOT / row['guide']['path']).read_text()
            self.assertIn('first language', guide)
            self.assertIn('A1', guide)
            self.assertIn('B1', guide)
        for path, data in make_plan(ROOT).items():
            self.assertEqual((ROOT / path).read_bytes(), data, path)

    def test_typing_lesson_actions_and_game_cards(self):
        guide = (ROOT / 'skills/creative-studio/SKILL.md').read_text()
        fence = chr(96) * 3
        html = guide.split(fence + 'html\n', 1)[1].split(fence, 1)[0]
        example = LessonExample()
        example.feed(html)
        example.close()
        self.assertEqual(set(example.buttons), {'speak', 'type', 'save', 'ask', 'image', 'right', 'wrong'})
        for action, (in_quiz, text) in example.buttons.items():
            self.assertTrue(text.strip())
            self.assertEqual(in_quiz, action in {'right', 'wrong'})
        self.assertEqual(example.buttons['type'], example.buttons['speak'])
        self.assertEqual(example.buttons['type'], example.buttons['save'])
        self.assertGreaterEqual(len(example.words), 2)
        for word, (clue, sentence) in example.words.items():
            self.assertTrue(clue)
            self.assertIn(word, sentence)
        self.assertFalse(example.in_quiz)

    def test_default_install_includes_skills_and_only_lafei(self):
        profile = json.loads((ROOT / 'profiles/default.json').read_text())
        catalog = build_catalog(ROOT)
        paths = set(profile['files'])
        self.assertIn('catalogs/skills.json', paths)
        self.assertEqual(profile['skills'], [r['id'] for r in catalog])
        self.assertTrue(all(r[key]['path'] in paths for r in catalog for key in ('body', 'guide')))
        models = json.loads((ROOT / 'catalogs/live2d.json').read_text())
        self.assertEqual(profile['models'], ['live2d:7'])
        self.assertEqual([m['name'] for m in models if m['included_in_default_profile']], ['Lafei'])
        self.assertEqual({name for name in paths if name.startswith('live2d/models/')},
                         {p.relative_to(ROOT).as_posix() for p in (ROOT / 'live2d/models/lafei').rglob('*')
                          if p.is_file()})

    def test_invalid_activity_or_guide_is_rejected(self):
        folder = ROOT / 'skills/english-coach'
        source = json.loads((folder / 'skill.json').read_text())
        guide = (folder / 'SKILL.md').read_text()
        for change in [
            lambda s: s.update(schema_version=True),
            lambda s: s.update(revision=True),
            lambda s: s.update(command='image'),
            lambda s: s.update(command='play'),
            lambda s: s['activities'][0].update(output=[]),
            lambda s: s['title_i18n'].pop('ja'),
            lambda s: s['activities'].append(s['activities'][0]),
            lambda s: s['activities'][0].update(sizes=[0, 2]),
            lambda s: s['activities'][0].update(output='script'),
            lambda s: s.update(url='https://example.invalid/'),
        ]:
            spec = copy.deepcopy(source)
            change(spec)
            with self.assertRaises(ValueError):
                validate(spec, guide, folder.name)
        with self.assertRaises(ValueError):
            validate(source, guide.replace('name: english-coach', 'name: other'), folder.name)
