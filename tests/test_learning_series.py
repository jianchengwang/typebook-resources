"""Published learning paths, content integrity, and compatibility contracts."""
import copy
import json
import pathlib
import re
import sys
import unittest
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import learning_series as courses
import rebuild_first_readers as first


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


class LearningSeriesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public = read('catalogs/books.json')
        cls.series = [row for row in cls.public if row.get('source', {}).get('import_id') == courses.SERIES]
        cls.dicts = {d['id']: d for d in read('catalogs/dictionaries.json') if d.get('practice', {}).get('series')}

    def test_paired_catalog_and_curriculum(self):
        self.assertEqual(len(self.series), 17)
        self.assertEqual(len(self.dicts), 17)
        self.assertEqual(sum(b['chapter_count'] for b in self.series), 816)
        self.assertEqual(sum(d['word_count'] for d in self.dicts.values()), 2448)
        stages = defaultdict(list)
        bodies = set()
        questions = set()
        samples = {}
        for book in self.series:
            guide = book['practice']
            dictionary = self.dicts[guide['paired_id']]
            self.assertEqual(dictionary['practice'], {**guide, 'paired_id': book['id']})
            self.assertEqual(book['cover'], dictionary['cover'])
            self.assertEqual(set(guide['stages']), set(guide['audiences']))
            for age, stage in guide['stages'].items():
                stages[age].append(stage)
            self.assertEqual(book['chapter_count'], 48)
            self.assertEqual(guide['lesson_count'], book['chapter_count'])
            words = read(dictionary['body']['path'])
            self.assertEqual(len(words), 3 * book['chapter_count'])
            for i, chapter in enumerate(book['chapters']):
                text = (ROOT / chapter['body']['path']).read_text()
                self.assertNotIn(text, bodies)
                bodies.add(text)
                for check in [chapter['reading_check'], *chapter.get('additional_checks', [])]:
                    first.validate_check(check, text)
                    questions.add(check['question'])
                if book['legacy_id'] != 830000:
                    parts = re.findall("[a-z]+(?:[-'][a-z]+)*", text.lower())
                    self.assertGreaterEqual(len(parts), 120)
                    for start in range(len(parts)-10):
                        sample = tuple(parts[start:start+11])
                        self.assertEqual(samples.setdefault(sample, chapter['id']), chapter['id'], sample)
                unit = words[3*i:3*i+3]
                for kind, item in zip(courses.KINDS, unit):
                    self.assertEqual(item['study'], dict(lesson=i+1, title_i18n=chapter['title_i18n'], kind=kind))
                    self.assertTrue(item['trans'][0] and item['trans_ja'])
                self.assertIn(unit[0]['name'], unit[1]['name'].casefold())
                self.assertTrue(courses.phrase_in_line(unit[1]['name'], unit[2]['name']))
                self.assertEqual(unit[0]['example'], unit[2]['name'])
                self.assertIn(unit[2]['name'], text)
        self.assertEqual(len(questions), 912)
        self.assertEqual(set(stages), set(courses.AUDIENCES))
        for steps in stages.values():
            self.assertEqual(sorted(steps), list(range(1, len(steps)+1)))

    def test_dialogues_are_independent_ordered_exchanges(self):
        sets = [d for d in read('catalogs/dictionaries.json') if d.get('practice', {}).get('dialogue')]
        self.assertEqual([d['id'] for d in sets], [f'dict:{840000+i}' for i in range(4)])
        seen = set()
        for course, age in zip(sets, courses.AUDIENCES):
            guide = course['practice']
            self.assertNotIn('paired_id', guide)
            self.assertNotIn('series', guide)
            self.assertEqual(guide['audiences'], [age])
            self.assertIn('conversation', guide['scenes'])
            self.assertEqual(guide['lesson_count'], 72)
            rows = read(course['body']['path'])
            self.assertEqual(len(rows), course['word_count'])
            self.assertEqual(len(rows), 432)
            self.assertEqual(rows, courses.dialogue_entries(read(course['source']['path']), age))
            for i in range(0, len(rows), 3):
                phrase, lead, reply = rows[i:i+3]
                self.assertEqual([item['study']['turn'] for item in rows[i:i+3]], ['phrase', 'lead', 'reply'])
                self.assertEqual([item['study']['kind'] for item in rows[i:i+3]], ['chunk', 'sentence', 'sentence'])
                self.assertIn(phrase['name'].casefold(), lead['name'].casefold())
                self.assertEqual(phrase['example'], lead['name'])
                self.assertEqual(reply['example'], lead['name'])
                self.assertNotIn('example', lead)
                for item in rows[i:i+3]:
                    self.assertEqual(item['study']['lesson'], 1+i//6)
                    self.assertTrue(courses.localized(item['study']['title_i18n']))
                    self.assertTrue(item['trans'][0] and item['trans_ja'])
                    self.assertNotIn(item['name'].casefold(), seen)
                    seen.add(item['name'].casefold())
        self.assertEqual(len(seen), 1728)

    def test_dialogue_validation(self):
        original = read('tools/dialogues/after-class.json')
        for change in [
            lambda rows: rows[0]['pairs'][0]['reply'].pop('ja'),
            lambda rows: rows[0]['pairs'][0]['phrase'].update(en='new hero'),
            lambda rows: rows[0]['pairs'][0].pop('reply'),
            lambda rows: rows[0]['pairs'].pop(),
            lambda rows: rows[1].update(lesson=1),
            lambda rows: rows[1].update(pairs=rows[0]['pairs']),
        ]:
            rows = copy.deepcopy(original)
            change(rows)
            with self.assertRaises(ValueError):
                courses.dialogue_entries(rows, 'after-class')

    def test_first_readers_use_one_complete_story_per_lesson(self):
        lessons = read('tools/series/first-readers.json')
        chapters = self.series[0]['chapters']
        self.assertEqual(len(lessons), len(chapters))
        dictionary = self.dicts[self.series[0]['practice']['paired_id']]
        drills = read(dictionary['body']['path'])
        for lesson, chapter in zip(lessons, chapters):
            self.assertEqual(lesson['title_i18n'], chapter['title_i18n'])
            self.assertEqual(lesson['reading_check'], chapter['reading_check'])
            self.assertEqual(lesson['additional_checks'], chapter['additional_checks'])
            self.assertEqual([d['name'] for d in lesson['drills']],
                             [d['name'] for d in drills if d['study']['lesson'] == lesson['number']])

    def test_phrase_capitals_keep_names_and_pronouns(self):
        self.assertTrue(courses.phrase_in_line("what happens next", "I'm here. What happens next?"))
        self.assertTrue(courses.phrase_in_line("should I offer", "Should I offer to help?"))
        self.assertFalse(courses.phrase_in_line("wish i'd listened", "I wish I'd listened."))
        self.assertFalse(courses.phrase_in_line("i know someone", "I know someone who can help."))
        self.assertFalse(courses.phrase_in_line("ask li", "I'll ask Li."))
        self.assertFalse(courses.phrase_in_line("meet on friday", "Can we meet on Friday?"))

    def test_reject_out_of_context_drills(self):
        row = read('tools/series/first-term.json')[0]
        text = (ROOT / self.series[9]['chapters'][0]['body']['path']).read_text()
        for index, value in [(0, 'wrong'), (1, 'found beds'), (2, 'We can swap beds today.')]:
            drills = copy.deepcopy(row['drills'])
            drills[index]['name'] = value
            with self.assertRaises(ValueError):
                courses.entries(drills, row['title_i18n'], 1, text)

    def test_extending_a_course_preserves_existing_chapter_identifiers_and_revisions(self):
        current = self.series[1]
        before = copy.deepcopy(current)
        before['chapters'] = before['chapters'][:12]
        before['chapter_count'] = 12
        updated = copy.deepcopy(current)
        courses.align_revisions([updated], [before])
        self.assertEqual(updated['chapters'][:12], before['chapters'])
        self.assertEqual(updated['revision'], before['revision'] + 1)
        with self.assertRaisesRegex(ValueError, 'appended'):
            courses.align_revisions([before], [current])
        updated['chapters'].reverse()
        with self.assertRaisesRegex(ValueError, 'identity'):
            courses.align_revisions([updated], [current])

    def test_stable_public_revision(self):
        original = self.series[1]
        edited = copy.deepcopy(original)
        edited['chapters'][1]['word_count'] += 1
        self.assertFalse(courses.align_revisions([edited], [original]))
        self.assertEqual(edited['revision'], original['revision']+1)
        self.assertEqual(edited['chapters'][0], original['chapters'][0])
        self.assertEqual(edited['chapters'][1]['revision'], original['chapters'][1]['revision']+1)
        edited['source']['path'] = 'different'
        with self.assertRaises(ValueError):
            courses.align_revisions([edited], [original])
