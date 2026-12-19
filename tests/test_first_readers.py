"""Offline regression tests for the illustrated, graded English series."""
import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import rebuild_first_readers as first


class FirstReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT / first.SOURCE).read_text())
        cls.books, cls.payloads = first.read_series(ROOT, cls.config)

    def test_reading_bands_and_checks_are_complete(self):
        self.assertEqual(len(self.books), 18)
        self.assertEqual(len(self.payloads), 72)
        self.assertEqual([b['practice']['first_reader_level'] for b in self.books], [1]*6 + [2]*6 + [3]*6)
        chapters = [c for book in self.books for c in book['chapters']]
        self.assertEqual(len({c['body']['sha256'] for c in chapters}), 54)
        self.assertEqual(len({c['reading_check']['question'] for c in chapters}), 54)
        self.assertEqual(len({c['reading_check']['vocabulary']['term'] for c in chapters}), 54)
        for book in self.books:
            self.assertEqual(book['word_count'], sum(c['word_count'] for c in book['chapters']))
            self.assertTrue(book['practice']['not_cefr_tested'])
            self.assertEqual(book['title_i18n']['en'], book['title'])
        public = json.loads((ROOT / 'catalogs/books.json').read_text())
        self.assertEqual([b['id'] for b in public[:18]], [b['id'] for b in self.books])
        self.assertTrue(self.payloads <= set(json.loads((ROOT / 'profiles/default.json').read_text())['files']))

    def test_invalid_answers_and_unrelated_evidence_rejected(self):
        check = self.books[0]['chapters'][0]['reading_check']
        for change in ({'question': '   '}, {'answer': True}, {'answer': 3}, {'choices': ['A', 'a', 'C']},
                       {'evidence': 'Not in this book.'}, {'evidence': ''}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                first.validate_check({**check, **change}, check['evidence'])

    def test_vocabulary_requires_a_whole_word_or_phrase_and_three_meanings(self):
        check = self.books[0]['chapters'][0]['reading_check']
        for change in ({'term': 'old'}, {'term': 'moon'}, {'term': 'cold.'},
                       {'meaning': {'en': 'not warm'}}, {'term': 'cold', 'meaning': []}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                first.validate_check({**check, 'vocabulary': {**check['vocabulary'], **change}}, check['evidence'])

    def test_broken_source_rejected(self):
        for change in ({'number': 2}, {'slug': '../escape'}, {'level': 3}, {'description_i18n': {'en': 'Only'}}):
            config = copy.deepcopy(self.config)
            config['books'][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                first.read_series(ROOT, config)

    def test_catalog_and_manifest_rebuild_offline(self):
        for path, data in first.make_plan(ROOT).items():
            self.assertEqual((ROOT / path).read_bytes(), data, path)
