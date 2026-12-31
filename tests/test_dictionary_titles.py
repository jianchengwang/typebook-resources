import copy
import json
import pathlib
import sys
import unittest
from unittest.mock import patch
import tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import rebuild_metadata as metadata
from rebuild_metadata import localized_dictionaries
from verify import verify_dictionary_inventory
from game_dictionaries import official_ngsl

class DictionaryTitleTests(unittest.TestCase):
    def setUp(self):
        self.rows=[{'id':'dict:1','name':'Original','revision':2,'body':{'path':'keep.json','sha256':'unchanged'}}]
        self.titles={'schema_version':1,'dictionaries':{'dict:1':{'en':'English','zh-CN':'中文','ja':'日本語'}}}
    def test_only_metadata_and_revision_change(self):
        original=copy.deepcopy(self.rows);result=localized_dictionaries(self.rows,self.titles)
        self.assertEqual(result[0]['title_i18n'],self.titles['dictionaries']['dict:1'])
        self.assertEqual(result[0]['revision'],3);result[0].pop('title_i18n');result[0]['revision']=2
        self.assertEqual(result,self.rows);self.assertEqual(self.rows,original)
    def test_idempotent(self):
        result=localized_dictionaries(self.rows,self.titles)
        self.assertEqual(result,localized_dictionaries(result,self.titles))
    def test_missing_id_rejected(self):
        self.titles['dictionaries']={}
        with self.assertRaises(ValueError):localized_dictionaries(self.rows,self.titles)
    def test_missing_locale_rejected(self):
        del self.titles['dictionaries']['dict:1']['ja']
        with self.assertRaises(ValueError):localized_dictionaries(self.rows,self.titles)
    def test_invalid_title_rejected(self):
        self.titles['dictionaries']['dict:1']['ja']=' '
        with self.assertRaises(ValueError):localized_dictionaries(self.rows,self.titles)
    def test_real_catalog(self):
        rows=json.loads((ROOT/'catalogs/dictionaries.json').read_text());titles=json.loads((ROOT/'tools/dictionary_titles.json').read_text())
        games = [r for r in rows if r.get('game_level', {}).get('series') == 'everyday']
        unified, = [r for r in rows if r['id']=='dict:850199']
        # The legacy catalog's counts are unchanged by later opt-in references.
        original = [r for r in rows if r not in games and r != unified and r['id'] != 'dict:850200']
        guides = [r.get('practice', {}) for r in original]
        self.assertEqual(sum(not (g.get('series') or g.get('dialogue')) for g in guides), 27)
        self.assertEqual(sum(bool(g.get('series')) for g in guides), 17)
        self.assertEqual(sum(bool(g.get('dialogue')) for g in guides), 4)
        self.assertEqual(len(original), 48)
        self.assertEqual(sum(r['word_count'] for r in original), 82295)
        self.assertEqual(len(games), 8)
        self.assertEqual(sum(r['word_count'] for r in games), 80)
        for row in games:
            self.assertEqual(row['game_level']['version'], 1)
            self.assertTrue(row['game_level']['legacy'])
            self.assertEqual(row['superseded_by'],unified['id'])
            self.assertEqual(row['license_status'], 'typebook-original')
            body = json.loads((ROOT / row['body']['path']).read_text())
            self.assertEqual(len(body), 10)
            self.assertTrue(all(set(entry) == {'name', 'trans', 'trans_en', 'trans_ja', 'example'} for entry in body))
        self.assertEqual(localized_dictionaries(rows,titles),rows)
        for row in rows:self.assertEqual(set(row['title_i18n']),{'en','zh-CN','ja'})

    def test_unified_everyday_vocabulary_has_full_rank_coverage_and_real_topics(self):
        rows = json.loads((ROOT/'catalogs/dictionaries.json').read_text())
        visible = [row['id'] for row in rows if row.get('superseded_by') != 'dict:850199']
        self.assertIn('dict:850199', visible)
        self.assertNotIn('dict:25', visible)
        self.assertTrue(all(f'dict:{number}' not in visible for number in range(850100, 850108)))
        unified = next(row for row in rows if row['id']=='dict:850199')
        self.assertEqual(unified['license_status'],'CC-BY-SA-4.0')
        data = json.loads((ROOT/unified['body']['path']).read_text())
        self.assertEqual(len(data), unified['word_count'])
        self.assertEqual(len({word['name'].lower() for word in data}),len(data))
        actual = {word['name'].lower(): word['ngsl_rank'] for word in data if 'ngsl_rank' in word}
        self.assertEqual(actual, {word: rank for word,(rank,_) in official_ngsl(ROOT).items()})
        self.assertTrue(all(word.get('trans_ja') and word.get('example') for word in data if word.get('ngsl_rank',2809) <= 100))
        playable = [word for word in data if word['study'].get('game')!='skip']
        self.assertGreaterEqual(len(playable),800)
        self.assertTrue(all(word.get('trans_ja') and word.get('example') for word in playable))
        self.assertTrue(any(' ' in word['name'] for word in playable))
        grammatical = [word for word in data if word['study']['topic']['slug']=='grammar']
        self.assertTrue(all(word['study']['game']=='skip' for word in grammatical))
        self.assertIn('the', [word['name'] for word in grammatical])
        self.assertIn('I', [word['name'] for word in grammatical])

    def test_dictionary_inventory_must_agree_with_profile_and_summary(self):
        name = 'dictionaries/demo.json'
        rows = [{'id': 'dict:1', 'word_count': 2, 'body': {'path': name}}]
        inventory = {name, 'dictionaries/dialogues/demo.svg'}
        profile = {'dictionaries': ['dict:1'], 'files': [name]}
        summary = {'dictionaries': 1, 'dictionary_entries': 2}
        verify_dictionary_inventory(rows, inventory, profile, summary)
        for files, selection, counts in [
            (inventory | {'dictionaries/orphan.json'}, profile, summary),
            (set(), profile, summary),
            (inventory, {**profile, 'dictionaries': []}, summary),
            (inventory, {**profile, 'files': []}, summary),
            (inventory, profile, {**summary, 'dictionaries': 2}),
            (inventory, profile, {**summary, 'dictionary_entries': 3}),
        ]:
            with self.subTest(files=files, selection=selection, counts=counts), self.assertRaises(ValueError):
                verify_dictionary_inventory(rows, files, selection, counts)

    def test_recover_runs_before_manifest_read(self):
        with patch.object(sys, 'argv', ['rebuild_metadata.py', '--recover']), \
             patch.object(metadata, 'recover_transaction') as recover, \
             patch.object(metadata, 'make_plan') as plan:
            metadata.main()
            recover.assert_called_once_with(metadata.ROOT)
            plan.assert_not_called()
    def test_pending_transaction_blocks_rebuild_before_read(self):
        with tempfile.TemporaryDirectory() as d, \
             patch.object(sys, 'argv', ['rebuild_metadata.py', '--write']), \
             patch.object(metadata, 'transaction_directory', return_value=pathlib.Path(d)), \
             patch.object(metadata, 'make_plan') as plan:
            with self.assertRaisesRegex(ValueError, 'run --recover first'): metadata.main()
            plan.assert_not_called()
