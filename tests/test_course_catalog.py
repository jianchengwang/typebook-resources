"""Course discovery, publication integrity, separation from classic catalogs."""
import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import course_catalog as courses


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


class CourseCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read(courses.CATALOG)
        cls.books = [b for b in read('catalogs/books.json') if b.get('practice', {}).get('series')]
        cls.dicts = [d for d in read('catalogs/dictionaries.json') if d.get('practice', {}).get('series')
                     or d.get('practice', {}).get('dialogue')]

    def test_index_reuses_existing_ids_without_duplicate_entries(self):
        rows, files = courses.build(ROOT, self.books, self.dicts)
        self.assertEqual(rows, self.rows)
        self.assertEqual([c['mode'] for c in rows], ['speaking'] + ['paired'] * 17 + ['dialogue'] * 4)
        self.assertEqual({b['id'] for b in self.books}, {c['book_id'] for c in rows if 'book_id' in c})
        self.assertEqual({d['id'] for d in self.dicts}, {c['dictionary_id'] for c in rows if 'dictionary_id' in c})
        self.assertEqual(len(files), 13)
        self.assertTrue(files <= set(read('profiles/default.json')['files']))
        for row in rows:
            self.assertEqual(len(row['titles']), row['lesson_count'])
            self.assertEqual(row['id'], 'course:' + row['slug'])
        self.assertNotIn('dictionary_id', rows[0])
        self.assertNotIn('book_id', rows[0])

    def test_progressive_paths_and_unmodified_edition_numbers(self):
        for age, length in zip(('children', 'teens', 'college', 'adults'), (5, 6, 7, 8)):
            steps = sorted(c['stages'][age] for c in self.rows if age in c['stages'])
            self.assertEqual(steps, list(range(1, length + 1)))
        self.assertEqual(self.rows[0]['stages'], {'adults': 1})
        original = {b['id']: b['practice']['stages'] for b in self.books}
        for course in self.rows:
            if 'book_id' in course and 'adults' in course['stages']:
                self.assertEqual(course['stages']['adults'], original[course['book_id']]['adults'] + 1)

    def test_units_contain_complete_alternating_dialogues_and_unseen_tasks(self):
        course = self.rows[0]
        self.assertEqual(course['lesson_count'], 72)
        self.assertEqual(len(course['units']), 12)
        lessons = []
        for unit in course['units']:
            path = unit['body']['path']
            self.assertEqual(unit['body'], courses.body_ref(path, (ROOT / path).read_bytes()))
            lessons.extend(read(path)['lessons'])
        self.assertEqual([lesson['number'] for lesson in lessons], list(range(1, 73)))
        self.assertEqual([lesson['title'] for lesson in lessons], course['titles'])
        self.assertEqual(len({lesson['task']['prompt']['en'] for lesson in lessons}), 72)
        self.assertEqual(sum(len(lesson['dialogue'][1::2]) for lesson in lessons), 288)

    def test_invalid_learner_lines_hints_and_transfer_tasks_fail_validation(self):
        data = read(self.rows[0]['units'][0]['body']['path'])
        for change in (lambda l: l.update(number=100), lambda l: l['dialogue'].pop(),
                       lambda l: l['dialogue'][1].pop('ja'), lambda l: l['task'].pop('cue'),
                       lambda l: l.update(phrase='not present here'),
                       lambda l: l['task'].update(model=l['dialogue'][1]),
                       lambda l: l['task'].update(prompt=l['dialogue'][0])):
            invalid = copy.deepcopy(data)
            change(invalid['lessons'][0])
            with self.assertRaises(ValueError):
                courses.validate_unit(invalid, 1)

    def test_broken_companions_rejected(self):
        dictionaries = copy.deepcopy(self.dicts)
        first = next(d for d in dictionaries if d['practice'].get('series'))
        first['practice']['paired_id'] = 'book:1'
        with self.assertRaisesRegex(ValueError, 'Invalid course pair'):
            courses.build(ROOT, self.books, dictionaries)
