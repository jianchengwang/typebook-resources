"""Offline regression tests for complete stories in the First Readers course."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import rebuild_first_readers as first
import learning_series as courses


class FirstReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.books = json.loads((ROOT / 'catalogs/books.json').read_text())
        cls.course = next(b for b in cls.books if b['id'] == 'book:830000')
        cls.chapters = cls.course['chapters']
        cls.lessons = json.loads((ROOT / 'tools/series/first-readers.json').read_text())

    def test_reading_bands_and_checks_are_complete(self):
        self.assertEqual(len(self.chapters), 48)
        self.assertEqual([c['practice']['first_reader_level'] for c in self.chapters], [1]*6 + [2]*6 + [3]*6 + [1, 1, 2, 2, 3, 3]*5)
        self.assertEqual(len({c['body']['sha256'] for c in self.chapters}), 48)
        self.assertEqual(sum(c['word_count'] for c in self.chapters[:18]), 2860)
        self.assertEqual(self.course['word_count'], sum(c['word_count'] for c in self.chapters))
        checks = []
        for c in self.chapters:
            self.assertTrue(c['practice']['not_cefr_tested'])
            self.assertEqual(c['title_i18n']['en'], c['title'])
            self.assertEqual(len(c['additional_checks']), 2)
            self.assertNotIn('source_book_id', c)
            checks.extend([c['reading_check'], *c['additional_checks']])
        self.assertEqual(len({q['question'] for q in checks}), 144)
        self.assertEqual(len({q['vocabulary']['term'] for q in checks}), 144)

    def test_stories_only_appear_in_the_course(self):
        profile = json.loads((ROOT / 'profiles/default.json').read_text())
        self.assertEqual(profile['books'], [b['id'] for b in self.books])
        self.assertTrue({c['body']['path'] for c in self.chapters} <= set(profile['files']))
        stories = {c['title'] for c in self.chapters}
        for book in self.books:
            self.assertNotIn('first_reader_level', book.get('practice', {}))
            self.assertNotIn(book['title'], stories)
        anthology = next(b for b in self.books if b['id'] == 'book:810000')
        self.assertEqual(len(anthology['chapters']), 64)

    def test_invalid_answers_and_unrelated_evidence_rejected(self):
        check = self.chapters[0]['reading_check']
        for change in ({'question': '   '}, {'answer': True}, {'answer': 3}, {'choices': ['A', 'a', 'C']},
                       {'evidence': 'Not in this book.'}, {'evidence': ''}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                first.validate_check({**check, **change}, check['evidence'])

    def test_vocabulary_requires_a_whole_word_or_phrase_and_three_meanings(self):
        check = self.chapters[0]['reading_check']
        for change in ({'term': 'old'}, {'term': 'moon'}, {'term': 'cold.'},
                       {'meaning': {'en': 'not warm'}}, {'term': 'cold', 'meaning': []}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                first.validate_check({**check, 'vocabulary': {**check['vocabulary'], **change}}, check['evidence'])

    def test_invalid_level_length_and_incomplete_questions_rejected(self):
        for change, words in [({'level': True}, 60), ({'level': 2}, 60), ({'level': 1}, 160),
                              ({'additional_checks': []}, 60), ({'additional_checks': 'xx'}, 60)]:
            with self.subTest(change=change, words=words), self.assertRaises(ValueError):
                courses.first_reader_checks({**self.lessons[0], **change}, 1, words)

    def test_catalog_and_manifest_rebuild_offline(self):
        for path, data in first.make_plan(ROOT).items():
            self.assertEqual((ROOT / path).read_bytes(), data, path)
