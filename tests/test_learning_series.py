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
        self.assertEqual(sum(b['chapter_count'] for b in self.series), 210)
        self.assertEqual(sum(d['word_count'] for d in self.dicts.values()), 630)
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
            self.assertEqual(book['chapter_count'], 18 if book['legacy_id'] == 830000 else 12)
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
                self.assertIn(unit[0]['name'], unit[1]['name'])
                self.assertIn(unit[1]['name'], unit[2]['name'].lower())
                self.assertEqual(unit[0]['example'], unit[2]['name'])
                self.assertIn(unit[2]['name'], text)
        self.assertEqual(len(questions), 246)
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
            self.assertEqual(guide['lesson_count'], 12)
            rows = read(course['body']['path'])
            self.assertEqual(len(rows), course['word_count'])
            self.assertEqual(len(rows), 72)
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
        self.assertEqual(len(seen), 288)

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

    def test_all_short_editions_and_evidence_preserved(self):
        shorts = [b for b in self.public if b.get('source', {}).get('import_id') == first.SERIES]
        combined = self.series[0]['chapters']
        self.assertEqual(len(shorts), len(combined))
        self.assertEqual([c['practice']['first_reader_level'] for c in combined], [1]*6+[2]*6+[3]*6)
        for short, chapter in zip(shorts, combined):
            self.assertEqual(short['id'], chapter['source_book_id'])
            self.assertEqual([c['reading_check'] for c in short['chapters']],
                             [chapter['reading_check'], *chapter['additional_checks']])
            expected = '\n\n'.join((ROOT / c['body']['path']).read_text().strip() for c in short['chapters'])
            self.assertEqual(expected + '\n', (ROOT / chapter['body']['path']).read_text())

    def test_reject_out_of_context_drills(self):
        row = read('tools/series/first-term.json')[0]
        text = (ROOT / self.series[9]['chapters'][0]['body']['path']).read_text()
        for index, value in [(0, 'wrong'), (1, 'found beds'), (2, 'We can swap beds today.')]:
            drills = copy.deepcopy(row['drills'])
            drills[index]['name'] = value
            with self.assertRaises(ValueError):
                courses.entries(drills, row['title_i18n'], 1, text)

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
