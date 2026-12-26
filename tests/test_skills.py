import copy
from html.parser import HTMLParser
from itertools import product
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from rebuild_skills import build_catalog, make_plan, validate
from skill_examples import validate_demo, validate_examples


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
    @classmethod
    def setUpClass(cls):
        cls.examples = {}
        for folder in (ROOT / 'skills').iterdir():
            package = json.loads((folder / 'skill.json').read_text())
            for activity in package['activities']:
                cls.examples[package['command'], activity['id']] = activity

    def test_complete_and_reproducible(self):
        catalog = build_catalog(ROOT)
        self.assertEqual([r['command'] for r in catalog], ['english', 'novel', 'roleplay', 'repair', 'listening', 'typing', 'create', 'app', 'game'])
        self.assertEqual([row['count'] for row in catalog], [5, 3, 3, 3, 3, 3, 5, 10, 4])
        revisions = {'english': 4, 'typing': 3, 'create': 5, 'app': 6, 'game': 3,
                     'novel': 1, 'roleplay': 1, 'repair': 1, 'listening': 1}
        for row in catalog:
            self.assertGreaterEqual(row['revision'], revisions[row['command']])
            self.assertLessEqual(row['body']['bytes'], 100000)
            guide = (ROOT / row['guide']['path']).read_text()
            self.assertIn('first language', guide)
            self.assertIn('A1', guide)
            self.assertIn('B1', guide)
        for path, data in make_plan(ROOT).items():
            self.assertEqual((ROOT / path).read_bytes(), data, path)

    def test_reading_speaking_correction_and_listening(self):
        self.assertEqual(sum(len(row.get('demo_i18n', {})) for row in self.examples.values()), 105)
        for locale in ('en', 'zh-CN', 'ja'):
            def sample(command, activity):
                return self.examples[command, activity]['demo_i18n'][locale]

            with self.subTest(locale=locale, skill='novel'):
                clues = sample('novel', 'clues')['blocks'][1]['options']
                sentence = sample('novel', 'unpack')['parts']
                self.assertEqual(' '.join(part['text'] for part in sentence), clues[-1]['line'])
                questions = sample('novel', 'evidence')['questions']
                self.assertEqual(len(questions), len(clues))
                for clue, question in zip(clues, questions):
                    self.assertIn(clue['line'], question['prompt'])
                self.assertEqual(questions[-1]['answer'], 'The timetable')

            with self.subTest(locale=locale, skill='roleplay'):
                blocks = sample('roleplay', 'turns')['blocks']
                self.assertEqual(blocks[1]['type'], 'slider')
                self.assertEqual(blocks[-1]['type'], 'reveal')
                turns = blocks[1]['options']
                self.assertEqual(len(turns), 3)
                self.assertIn('by noon', turns[1]['reply'])
                for field in ('partner', 'reply'):
                    self.assertIn('east gate at eleven thirty', turns[-1][field])
                self.assertEqual(len({turn['retry'] for turn in turns}), len(turns))

            with self.subTest(locale=locale, skill='repair'):
                changes = sample('repair', 'pattern')['items']
                self.assertEqual([row['revised'] for row in changes],
                                 ['I didn’t see the sign.', 'Did we miss the bus?', 'Why did she leave so early?'])
                choice, fill, order = sample('repair', 'retry')['questions']
                self.assertIn('baker make', choice['answer'])
                self.assertEqual(fill['answers'], ['buy'])
                self.assertEqual(' '.join(order['order']), 'Why did the shop close early?')

            with self.subTest(locale=locale, skill='listening'):
                pairs = sample('listening', 'listen')['words']
                self.assertEqual([row['word'] for row in pairs],
                                 ['ship', 'sheep', 'sit', 'seat', 'fill', 'feel', 'bin', 'bean'])
                for row in pairs:
                    self.assertNotIn(row['word'], (row['clue'] + ' ' + row['hint']).lower().split())
                blocks = sample('listening', 'changes')['blocks']
                self.assertTrue(blocks[2]['listenFirst'])
                notices = blocks[1]['options']
                self.assertIn('not platform thirty', notices[1]['line'])
                self.assertIn('13', notices[1]['result'])
                self.assertIn('16', notices[2]['result'])
                self.assertIn('sixteen', notices[2]['line'])

    def test_listen_first_is_limited_to_english_examples(self):
        activity = self.examples['listening', 'changes']
        for index, value in ((0, True), (2, 'true'), (2, 1), (2, {'url': 'example'})):
            example = copy.deepcopy(activity['demo_i18n']['en'])
            example['blocks'][index]['listenFirst'] = value
            with self.assertRaises(ValueError):
                validate_demo(activity, 'en', example)

    def test_each_demo_activity_has_three_independent_usable_examples(self):
        self.assertEqual(len(self.examples), 39)
        for key, activity in self.examples.items():
            if key[0] == 'game':
                continue
            with self.subTest(activity=key):
                validate_examples(activity)
                demos = activity['demo_i18n']
                self.assertEqual(set(demos), {'en', 'zh-CN', 'ja'})
                self.assertEqual(len({json.dumps(item, sort_keys=True) for item in demos.values()}), 3)
                for language in demos:
                    partial = copy.deepcopy(activity)
                    partial['demo_i18n'].pop(language)
                    with self.assertRaises(ValueError):
                        validate_examples(partial)

    def test_all_examples_reject_wrong_format_and_missing_required_data(self):
        for key, original in self.examples.items():
            if key[0] == 'game':
                continue
            for error in ('wrong-type', 'missing-body'):
                with self.subTest(activity=key, error=error), self.assertRaises(ValueError):
                    activity = copy.deepcopy(original)
                    if error == 'wrong-type':
                        activity['demo_i18n']['en']['type'] = 'other'
                    else:
                        activity['demo_i18n']['ja'] = {'type': activity['output'], 'title': 'Incomplete'}
                    validate_examples(activity)

    def test_hotel_examples_cover_the_same_request_and_quiz_can_be_graded(self):
        for locale in ('en', 'zh-CN', 'ja'):
            def example(name):
                return self.examples['english', name]['demo_i18n'][locale]
            line = ' '.join(part['text'] for part in example('parse')['parts'])
            self.assertIn(line, [card['example'] for card in example('words')['items']])
            questions = example('test')['questions']
            self.assertEqual({q['kind'] for q in questions}, {'choice', 'fill', 'order'})
            self.assertEqual(' '.join(next(q['order'] for q in questions if q['kind'] == 'order')), line)
            for q in questions:
                if q['kind'] == 'choice':
                    self.assertEqual(q['options'].count(q['answer']), 1)
                if q['kind'] == 'fill':
                    self.assertTrue(all(answer not in q['hint'].lower() for answer in q['answers']))

    def test_invalid_quiz_grading_data_is_rejected(self):
        for index, change in [(0, {'answer': 'not an option'}), (0, {'options': ['same', 'same']}),
                              (1, {'answers': []}), (1, {'answers': ['?']}), (2, {'order': ['one']})]:
            activity = copy.deepcopy(self.examples['english', 'test'])
            activity['demo_i18n']['zh-CN']['questions'][index].update(change)
            with self.assertRaises(ValueError):
                validate_examples(activity)

    def test_photo_timeline_all_times_places_and_subjects(self):
        activity = self.examples['english', 'explore']
        self.assertEqual(activity['output'], 'explore')
        times = [('Yesterday', 'took', 'took'), ('Right now', 'am taking', 'is taking'),
                 ('Tomorrow', 'will take', 'will take')]
        places = ['outside the hotel', 'by the river', 'in the park']
        for locale, demo in activity['demo_i18n'].items():
            self.assertEqual([b['type'] for b in demo['blocks']],
                             ['text', 'slider', 'tabs', 'example', 'text', 'reveal'])
            task, slider, tabs, model, reason, check = demo['blocks']
            self.assertIn({'en': 'Predict', 'zh-CN': '先猜', 'ja': '予想'}[locale], task['text'])
            self.assertIn('Mia', check['label'])
            self.assertEqual((len(slider['options']), len(tabs['options'])), (3, 3))
            for i, j in product(range(3), range(3)):
                with self.subTest(locale=locale, time=i, place=j):
                    time = SimpleNamespace(**slider['options'][i])
                    place = SimpleNamespace(**tabs['options'][j])
                    fields = {slider['id']: time, tabs['id']: place}
                    start, first, third = times[i]
                    self.assertEqual(model['text'].format_map(fields), f'{start}, I {first} a photo {places[j]}.')
                    self.assertEqual(reason['text'].format_map(fields), time.why)
                    self.assertIn(first, time.why)
                    self.assertEqual(check['text'].format_map(fields).splitlines(),
                                     [f'{start}, Mia {third} a photo {places[j]}.', time.note])

    def test_explore_supports_plain_labels_and_grouped_leaves(self):
        activity = self.examples['english', 'explore']
        sample = {'type': 'explore', 'title': 'Choose a place', 'blocks': [
            {'type': 'tabs', 'id': 'place', 'label': 'Where?', 'options': ['at home', 'outside']},
            {'type': 'columns', 'items': [{'type': 'example', 'text': 'I stayed {place}.'},
                                          {'type': 'reveal', 'label': 'Ask a question',
                                           'text': 'Did you stay {place.label}?'}]}]}
        validate_demo(activity, 'en', sample)
        for item in [sample['blocks'][0], sample['blocks'][1], {'type': 'script', 'text': 'run()'}]:
            broken = copy.deepcopy(sample)
            broken['blocks'][1]['items'].append(item)
            with self.assertRaises(ValueError):
                validate_demo(activity, 'en', broken)
        sample['blocks'].extend([{'type': 'text', 'text': 'Try a different place.'}] * 12)
        validate_demo(activity, 'en', sample)
        sample['blocks'].append({'type': 'text', 'text': 'One too many.'})
        with self.assertRaises(ValueError):
            validate_demo(activity, 'en', sample)

    def test_explore_rejects_broken_bindings_and_invalid_controls(self):
        activity = self.examples['english', 'explore']
        for invalid in ('{time.past}', '{where}', '{time.verb', 'time.verb}', '{time.verb.length}', '{}'):
            demo = copy.deepcopy(activity['demo_i18n']['en'])
            demo['blocks'][3]['text'] = invalid
            with self.subTest(template=invalid), self.assertRaises(ValueError):
                validate_demo(activity, 'en', demo)
        for mutate in [
            lambda b: b.insert(0, b.pop(3)),
            lambda b: b[1].update(id='Time'),
            lambda b: b[1]['options'][0].update(label='{time}'),
            lambda b: b[-1].update(label='{missing}'),
            lambda b: b[-1].update(text='{time.why}' * 30),
            lambda b: [option.update(constructor='bad') for option in b[2]['options']],
            lambda b: b[2].update(id='time'),
            lambda b: b[1].update(options=b[1]['options'][:1]),
            lambda b: b[2]['options'].extend(['other']),
            lambda b: b[1]['options'][1].pop('verb'),
            lambda b: b[1]['options'][0].update(label='Tomorrow'),
            lambda b: b[1]['options'][0].update(extra='new'),
            lambda b: b[1]['options'][0].update(note={'text': 'nested'}),
            lambda b: b[1]['options'][0].update(note='x' * 241),
            lambda b: b[5].update(label='x' * 81),
            lambda b: b[0].update(text='x' * 401),
        ]:
            demo = copy.deepcopy(activity['demo_i18n']['en'])
            with self.subTest(line=mutate.__code__.co_firstlineno), self.assertRaises(ValueError):
                mutate(demo['blocks'])
                validate_demo(activity, 'en', demo)

    def test_typing_exercises_retain_plain_english(self):
        for activity in ('passage', 'repeat', 'dialogue'):
            samples = self.examples['typing', activity]['demo_i18n']
            self.assertEqual(len({demo['text'] for demo in samples.values()}), 1)
            body = samples['en']['text']
            self.assertNotIn(samples['en']['title'], body)
            if activity == 'repeat':
                for word in ('bake', 'wait', 'share'):
                    self.assertGreaterEqual(body.lower().split().count(word), 2)
            if activity == 'dialogue':
                self.assertGreaterEqual(len(body.splitlines()), 4)
                self.assertNotIn(':', body)

    def test_story_localization_and_character_continuity(self):
        demos = self.examples['create', 'book']['demo_i18n']
        for locale, demo in demos.items():
            self.assertEqual(len(demo['pages']), 5)
            for index, page in enumerate(demo['pages']):
                self.assertEqual(page['text'], demos['en']['pages'][index]['text'])
                self.assertIn('red paper', page['illustrationPrompt'])
                self.assertEqual('translation' in page, locale != 'en')

    def test_whiteboard_is_self_contained_and_labels_do_not_overlap(self):
        for demo in self.examples['create', 'diagram']['demo_i18n'].values():
            self.assertEqual(set(demo), {'title', 'type', 'elements'})
            boxes = [element for element in demo['elements'] if element.get('text')]
            for i, first in enumerate(boxes):
                for second in boxes[i + 1:]:
                    self.assertTrue(any(a[axis] + a[size] <= b[axis]
                                        for a, b in ((first, second), (second, first))
                                        for axis, size in (('x', 'width'), ('y', 'height'))))

    def test_invalid_geometry_and_partial_board_edits_rejected(self):
        for field, value in [('x', 10**350), ('y', float('nan')), ('height', 0), ('fontSize', 9)]:
            activity = copy.deepcopy(self.examples['create', 'diagram'])
            activity['demo_i18n']['en']['elements'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_examples(activity)
        for field in ('base', 'changes', 'remove', 'add'):
            activity = copy.deepcopy(self.examples['create', 'diagram'])
            activity['demo_i18n']['ja'][field] = []
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_examples(activity)

    def test_word_game_modes_preserve_a_playable_localized_vocabulary_set(self):
        targets = ['pillow', 'towel', 'wallet', 'backpack', 'toothbrush', 'umbrella', 'mirror', 'spoon']
        for locale, title in [('en', 'Garden defense · Everyday objects'), ('zh-CN', '花园保卫战 · 日常用品'),
                              ('ja', '庭を守ろう・日用品')]:
            for mode in ('defend', 'spell', 'listen'):
                demo = self.examples['app', mode]['demo_i18n'][locale]
                self.assertEqual((demo['mode'], demo['theme'], demo['title']), (mode, 'garden', title))
                self.assertEqual([w['word'] for w in demo['words']], targets)
                self.assertEqual(len({w['clue'] for w in demo['words']}), len(targets))
                self.assertTrue(all(w['hint'] != w['clue'] for w in demo['words']))

    def test_bad_game_clues_hints_and_repeated_words_rejected(self):
        for patch in [{'word': 'TOWEL'}, {'clue': 'It is a PILLOW.'}, {'hint': 'p · 7'},
                      {'hint': 't · 6'}, {'example': 'A bed.'}]:
            activity = copy.deepcopy(self.examples['app', 'spell'])
            activity['demo_i18n']['en']['words'][0].update(patch)
            with self.subTest(change=patch), self.assertRaises(ValueError):
                validate_examples(activity)

    def test_broken_or_network_dependent_html_examples_rejected(self):
        for before, after in [('data-tb="right"', 'data-tb="wrong"'), ('data-tb="ask"', 'data-tb="run"'),
                              ('data-tb="ask"', 'data-tb="save"'), ('data-tb="image"', 'data-tb="speak"'),
                              ('data-word="lend"', ''), ('<main>', '<main><script>test</script>'),
                              ('<style>', '<style>@import "other.css";')]:
            activity = copy.deepcopy(self.examples['create', 'page'])
            page = activity['demo_i18n']['ja']
            page['html'] = page['html'].replace(before, after)
            with self.subTest(before=before), self.assertRaises(ValueError):
                validate_examples(activity)

    def test_notebook_requires_bound_fields_and_restore_without_scripts(self):
        activity = self.examples['create', 'notebook']
        for locale, original in activity["demo_i18n"].items():
            for old, new in [('data-tb="restore"', 'data-tb="send"'), ('data-bind="note"', ''),
                             ('type="checkbox"', 'type="password"'), ('</main>', '<script></script></main>')]:
                demo = dict(original, html=original['html'].replace(old, new))
                with self.subTest(lang=locale, old=old), self.assertRaises(ValueError):
                    validate_demo(activity, locale, demo)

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
        self.assertEqual({path for path in paths if path.startswith('skills/')},
                         {r[key]['path'] for r in catalog for key in ('body', 'guide')})
        self.assertNotIn('prompts', profile)
        self.assertNotIn('catalogs/prompts.json', paths)
        self.assertFalse(any(path.startswith('prompts/') for path in paths))
        models = json.loads((ROOT / 'catalogs/live2d.json').read_text())
        self.assertEqual(profile['models'], ['live2d:7'])
        self.assertEqual([m['name'] for m in models if m['included_in_default_profile']], ['Lafei'])
        self.assertEqual({name for name in paths if name.startswith('live2d/models/')},
                         {p.relative_to(ROOT).as_posix() for p in (ROOT / 'live2d/models/lafei').rglob('*')
                          if p.is_file()})

    def test_guide_sections_must_match_the_declared_activities(self):
        folder = ROOT / 'skills/english-coach'
        spec = json.loads((folder / 'skill.json').read_text())
        guide = (folder / 'SKILL.md').read_text()
        for heading in ['## `unknown` ', '## `words` `words` ', '## `words ', '## ']:
            with self.subTest(heading=heading), self.assertRaises(ValueError):
                validate(spec, guide.replace('## `words` ', heading), folder.name)

    def test_invalid_activity_or_guide_is_rejected(self):
        folder = ROOT / 'skills/english-coach'
        source = json.loads((folder / 'skill.json').read_text())
        guide = (folder / 'SKILL.md').read_text()
        for change in [
            lambda s: s.update(schema_version=True),
            lambda s: s.update(revision=True),
            lambda s: s.update(command='image'),
            lambda s: s.update(command='skill'),
            lambda s: s['activities'][0].pop('demo_i18n'),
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
