import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import ceelog_wordbook as wb

class CeelogWordbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cat = json.loads((ROOT / wb.CATALOG).read_bytes())
        (cls.meta,) = [r for r in cat if r['legacy_id'] == wb.ID]
        cls.payload = (ROOT / cls.meta['body']['path']).read_bytes()
        cls.rows = json.loads(cls.payload)
        cls.words = {r['name']: r for r in cls.rows}

    def test_edition_and_license(self):
        self.assertEqual(self.meta['license_status'], 'CC-BY-SA-4.0')
        self.assertEqual(self.meta['attribution']['revision'], wb.REVISION)
        self.assertEqual(wb.sha256((ROOT/wb.LICENSE).read_bytes()),wb.LICENSE_HASH)
        self.assertEqual(self.meta['body']['sha256'],wb.sha256(self.payload))
        self.assertEqual(self.meta['body']['bytes'],len(self.payload))
        self.assertIn('Ceelog',self.meta['description_i18n']['zh-CN'])
        self.assertTrue(self.meta['entry_notes'])
        self.assertNotIn('game_level',self.meta)
        self.assertNotIn('game_dictionary',self.meta)
        self.assertLess(len(self.payload),20*1024*1024)

    def test_case_duplicates_and_exclusions(self):
        self.assertEqual(len(self.words),len(self.rows))
        self.assertEqual(len(self.rows),self.meta['word_count'])
        self.assertEqual(len(self.rows),8027 - len(wb.EXCLUDED))
        self.assertTrue(wb.EXCLUDED.isdisjoint(self.words))
        self.assertIn('例句',self.words['assistance']['notes_markdown'])
        self.assertIn('\n\n---\n\n',self.words['blueprint']['notes_markdown'])
        for cap,lower in [('May','may'),('March','march'),('IT','it'),('US','us')]:
            self.assertNotEqual(self.words[cap]['notes_markdown'],self.words[lower]['notes_markdown'])
            self.assertNotEqual(self.words[cap]['trans'],self.words[lower]['trans'])

    def test_glosses_are_short_attested_excerpts_and_notes_are_retained(self):
        self.assertTrue(all(r['notes_markdown'].strip() for r in self.rows))
        for r in self.rows:
            self.assertEqual(set(r),{'name','trans','notes_markdown'})
            for gloss in r['trans']:
                self.assertLessEqual(len(gloss),24)
                self.assertIn(gloss,r['notes_markdown'])
                self.assertNotIn('\n',gloss)
        self.assertEqual(self.words['apple']['trans'],['苹果'])
        self.assertIn('小故事',self.words['apple']['notes_markdown'])
        self.assertTrue(any(not r['trans'] for r in self.rows))
        self.assertGreater(sum(bool(r['trans']) for r in self.rows),3000)
        self.assertIsNone(wb.short_meaning('fixture','未明确给出译文。\n### 列举例句\n例句的意思是“苹果”。'))

    def test_builder_rejects_different_source(self):
        with self.assertRaisesRegex(ValueError,'Unrecognized upstream'):
            wb.build_rows(b'{"word":"example","content":"changed"}\n')
