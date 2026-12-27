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
        self.assertEqual([c['mode'] for c in rows], ['speaking', 'vocabulary'] + ['paired'] * 17 + ['dialogue'] * 4)
        self.assertEqual({b['id'] for b in self.books}, {c['book_id'] for c in rows if 'book_id' in c})
        self.assertEqual({d['id'] for d in self.dicts}, {c['dictionary_id'] for c in rows if 'dictionary_id' in c})
        self.assertEqual(len(files), 68)
        self.assertTrue(files <= set(read('profiles/default.json')['files']))
        for row in rows:
            self.assertEqual(len(row['titles']), row['lesson_count'])
            self.assertEqual(row['id'], 'course:' + row['slug'])
        self.assertNotIn('dictionary_id', rows[0])
        self.assertNotIn('book_id', rows[0])

    def test_every_section_has_a_transfer_task_and_verified_materials(self):
        self.assertEqual(sum(c['lesson_count'] for c in self.rows), 1680)
        seen = set()
        books = {b['id']: b for b in self.books}
        for course in self.rows[2:]:
            paired = course['mode'] == 'paired'
            count = 48 if paired else 72
            self.assertEqual(course['lesson_count'], count)
            units = courses.ordered_units(course['sections'])
            self.assertEqual(len(units) * 6, count)
            for section in course['sections']:
                task = section['task']
                self.assertTrue(all(courses.localized(task[field]) for field in ['prompt', 'model']))
                self.assertNotIn(task['prompt']['en'], seen)
                seen.add(task['prompt']['en'])
            files = course['materials']
            for ref in [files['dictionary']] + ([files['chapters']] if paired else []):
                path = ref['path']
                self.assertEqual(ref, courses.body_ref(path, (ROOT / path).read_bytes()))
            rows = read(files['dictionary']['path'])
            width = 3 if paired else 6
            self.assertEqual(files['focus'], [[rows[i]['name'], rows[i + (1 if paired else 3)]['name']]
                                              for i in range(0, len(rows), width)])
            if not paired:
                self.assertNotIn('chapters', files)
                continue
            book = books[course['book_id']]
            pack = read(files['chapters']['path'])
            self.assertEqual(len(pack), count)
            self.assertEqual(files['lengths'], [c['word_count'] for c in book['chapters']])
            for i, (row, chapter) in enumerate(zip(pack, book['chapters']), 1):
                self.assertEqual(row['study_lesson'], i)
                self.assertEqual(row['title_i18n'], course['titles'][i-1])
                self.assertEqual(row['content'], (ROOT / chapter['body']['path']).read_text())
                for key in ('reading_check', 'additional_checks'):
                    self.assertEqual(row.get(key), chapter.get(key))
                self.assertEqual(row.get('first_reader_level'), chapter.get('practice', {}).get('first_reader_level'))
        self.assertEqual(len(seen), 96)

    def test_progressive_paths_and_unmodified_edition_numbers(self):
        for age, length in zip(('children', 'teens', 'college', 'adults'), (5, 6, 7, 9)):
            steps = sorted(c['stages'][age] for c in self.rows if age in c['stages'])
            self.assertEqual(steps, list(range(1, length + 1)))
        self.assertEqual(self.rows[0]['stages'], {'adults': 2})
        self.assertEqual(self.rows[1]['stages'], {'adults': 1})
        original = {b['id']: b['practice']['stages'] for b in self.books}
        for course in self.rows:
            if 'book_id' in course and 'adults' in course['stages']:
                self.assertEqual(course['stages']['adults'], original[course['book_id']]['adults'] + 2)

    def test_units_contain_complete_alternating_dialogues_and_unseen_tasks(self):
        course = self.rows[0]
        self.assertEqual(course['lesson_count'], 288)
        self.assertEqual(len(course['units']), 48)
        lessons = []
        for unit in course['units']:
            path = unit['body']['path']
            self.assertEqual(unit['body'], courses.body_ref(path, (ROOT / path).read_bytes()))
            lessons.extend(read(path)['lessons'])
        self.assertEqual([lesson['number'] for lesson in lessons], list(range(1, 289)))
        self.assertEqual([lesson['title'] for lesson in lessons], course['titles'])
        self.assertEqual(len({lesson['task']['prompt']['en'] for lesson in lessons}), 288)
        self.assertEqual(sum(len(lesson['dialogue'][1::2]) for lesson in lessons), 1152)
        self.assertEqual(len({l['phrase']['en'].lower() for l in lessons}), len(lessons))
        self.assertEqual(len({d['en'].lower() for l in lessons for d in l['dialogue'][1::2]}), 1152)
        self.assertEqual([f for unit in course['units'] for f in unit['focus']],
                         [[w['en'] for w in l['words']] + [l['phrase']['en']] for l in lessons])
        # Sanity check from the existing local dictionary. The separate research
        # audit additionally accounts for inflections, frequency and spoken words.
        core = {w['name'].lower() for w in read('dictionaries/ngsl.json')}
        targets = [w['en'] for l in lessons for w in l['words']]
        self.assertEqual(len(targets), 576)
        self.assertGreaterEqual(len(set(targets)), 400)
        self.assertGreaterEqual(sum(w in core for w in targets) / len(targets), .90)

    def test_sections_use_consecutive_units_in_learning_order(self):
        sections = self.rows[0]['sections']
        self.assertEqual([len(s['units']) for s in sections], [6] * 8)
        self.assertEqual(courses.ordered_units(sections), list(range(1, 49)))
        self.assertEqual(self.rows[0]['titles'][0]['zh-CN'], '再睡五分钟')
        self.assertEqual(self.rows[0]['titles'][251]['zh-CN'], '回程前给家人留段语音')
        self.assertEqual(self.rows[0]['titles'][-1]['zh-CN'], '临别时约好下次相聚')
        for invalid in [[], [*sections, sections[0]], sections[1:], sections[::-1], [{'title': 'bad'}]]:
            with self.assertRaises(ValueError):
                courses.ordered_units(invalid)

    def test_invalid_learner_lines_hints_and_transfer_tasks_fail_validation(self):
        data = read(self.rows[0]['units'][0]['body']['path'])
        for change in (lambda l: l.update(number=100), lambda l: l['dialogue'].pop(),
                       lambda l: l['dialogue'][1].pop('ja'), lambda l: l['task'].pop('cue'),
                       lambda l: l.update(phrase='not present here'),
                       lambda l: l['phrase'].update(en='not present here'),
                       lambda l: l['words'][0].pop('zh-CN'), lambda l: l['words'].pop(),
                       lambda l: l['words'][1].update(en='roundabout'),
                       lambda l: l['words'].__setitem__(0, l['words'][1]),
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
