"""The learning pack, course directory and ranked source must describe exactly the same curriculum."""
import csv
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import ngsl_course as ngsl


class NGSLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / 'tools/vocabulary_sources/NGSL_12_stats.csv').open(encoding='utf-8-sig') as f:
            cls.ranks = [r['Lemma'].lower() for r in sorted(csv.DictReader(f), key=lambda r: int(r['SFI Rank']))]
        cls.course = next(c for c in json.loads((ROOT / 'catalogs/courses.json').read_text()) if c['mode'] == 'vocabulary')
        cls.lessons = json.loads((ROOT / ngsl.PACK).read_text())['lessons']

    def test_built_from_published_sources_with_attribution(self):
        output = {}
        row, files = ngsl.build(ROOT, output)
        self.assertEqual(self.course, row)
        self.assertEqual(row['audiences'], ['adults'])
        self.assertEqual(row['stages'], {'adults': 1})
        self.assertEqual(row['vocabulary']['attribution']['license'], 'CC-BY-SA-4.0')
        self.assertEqual(files, {ngsl.COVER, ngsl.PACK})
        self.assertEqual(output[ngsl.PACK], (ROOT / ngsl.PACK).read_bytes())
        self.assertEqual(row['vocabulary']['preview'], self.lessons[0])
        self.assertEqual(row['vocabulary']['ranked'], len(self.ranks))
        self.assertEqual(row['vocabulary']['count'], 2861)
        self.assertEqual([n for s in row['sections'] for n in s['units']], list(range(1,49)))

    def test_independent_rank_audit(self):
        self.assertEqual(len(self.lessons), 288)
        all_rows = [w for l in self.lessons for w in l['words']]
        self.assertEqual([w['rank'] for w in all_rows], list(range(1,2810)) + [None]*52)
        self.assertEqual([w['word'].lower() for w in all_rows[:2809]], self.ranks)
        self.assertEqual([w['position'] for w in all_rows], list(range(1,2862)))
        self.assertEqual(len({w['chunk'].casefold() for w in all_rows}), 2861)
        with (ROOT / ngsl.SUPPLEMENT).open() as f:
            self.assertEqual([w['word'] for w in all_rows[2809:]], [r[0] for r in csv.reader(f)])
        for i, lesson in enumerate(self.lessons):
            self.assertEqual(lesson['title'], self.course['titles'][i])
            self.assertEqual(lesson['number'], i+1)
            self.assertEqual(len(lesson['words']), ([10]*280 + [9,7,6,6,9,10,7,7])[i])
            self.assertEqual(self.course['vocabulary']['focus'][i], [w['word'] for w in lesson['words']])
            tokens = set(re.findall(r'[a-z]+', ' '.join(lesson['paragraphs']).lower()))
            for word in lesson['words']:
                self.assertIn(word['word'].lower(), tokens)
                self.assertIn(word['word'].lower(), re.findall(r'[a-z]+', word['chunk'].lower()))
                for key in ['meaning', 'contrast', 'sentence']:
                    self.assertEqual(set(word[key]), {'en','zh-CN','ja'})
                    self.assertRegex(word[key]['zh-CN'], r'[\u3400-\u9fff]')
                    self.assertRegex(word[key]['ja'], r'[\u3040-\u30ff\u3400-\u9fff]')

    def test_incomplete_lessons_do_not_publish(self):
        text = (ROOT / ngsl.SOURCES[0]).read_text().split('\n@2|')[0]
        self.assertEqual(ngsl.parse_lessons(text, self.ranks)[0], self.lessons[0])
        for change in (
            text.replace('|the front door|', '|the back door|'),
            text.replace('|a|introduces one new thing|', '|the|introduces one new thing|'),
            text.replace('a specific thing', 'a specific thing|extra'),
            text.replace('请锁好前门。', ''),
            text.replace('@1|', '@9|'),
            text.replace('>You have a key', '>You own a key'),
            text.split('\n>')[0],
        ):
            with self.assertRaises(ValueError):
                ngsl.parse_lessons(change, self.ranks)
        self.assertFalse(ngsl.contains('a theory', 'the'))
        self.assertFalse(ngsl.contains('a careful choice', 'care'))
        self.assertTrue(ngsl.contains('Have you seen the box?', 'have'))
