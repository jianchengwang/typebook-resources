"""Source, discovery and reading regressions for the general English classics."""
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest
from collections import Counter
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import gutenberg_classics as classics
import import_gutenberg_readers as readers
from gutenberg_text import ExtractionError, extract_book


def read_json(path):
    return json.loads((ROOT / path).read_text())


class ClassicReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = read_json(readers.CLASSICS_CONFIG)
        cls.public = read_json('catalogs/books.json')
        cls.books = {b['source']['gutenberg_id']: b for b in cls.public
                     if b.get('source', {}).get('import_id') == classics.IMPORT_ID}

    def test_selection_and_compatibility(self):
        readers.validate_config(self.config, classics.IMPORT_ID)
        self.assertEqual(len(self.books), 60)
        self.assertEqual(sum(b['chapter_count'] for b in self.books.values()), 1438)
        self.assertEqual(sum(b['word_count'] for b in self.books.values()), 4503579)
        self.assertEqual({b['genre'] for b in self.books.values()}, set(classics.DESIGNS))
        self.assertEqual(Counter(b['practice']['reading_level'] for b in self.books.values()),
                         {'accessible': 14, 'intermediate': 29, 'advanced': 17})
        self.assertEqual(len({b['title'].casefold() for b in self.public}), len(self.public))
        youth = [b for b in self.public if b.get('source', {}).get('import_id') == readers.IMPORT_ID]
        self.assertEqual(hashlib.sha256(json.dumps(youth, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
                         'e583430d3df5a75100c525e2e8d44756c776b731af627a22a0af4b488be98735')

    def test_catalog_and_pinned_sources_are_the_same_edition(self):
        profile = set(read_json('profiles/default.json')['files'])
        for item in self.config['books']:
            number = item['gutenberg_id']
            book = self.books[number]
            with self.subTest(number=number):
                self.assertEqual(book['id'], f'book:{900000 + number}')
                self.assertEqual(book['title_i18n'], item['title_i18n'])
                self.assertEqual(book['description_i18n'], item['description_i18n'])
                self.assertEqual(book['description'], book['description_i18n']['en'])
                self.assertEqual(json.loads(book['tags']), ['english-original', 'classics', item['genre']])
                self.assertEqual(book['practice'], item['practice'])
                self.assertEqual(book['license_status'], 'verified-public-domain-us')
                self.assertEqual(book['word_count'], sum(ch['word_count'] for ch in book['chapters']))
                self.assertEqual(book['source']['url'], f'https://www.gutenberg.org/ebooks/{number}')
                rdf = readers.source_bytes(ROOT, None, item, '.rdf')
                raw = readers.source_bytes(ROOT, None, item, '.html')
                classics.validate_edition(item, rdf, raw)
                prefix = 'books/' + item['slug'] + '/'
                self.assertNotIn(prefix + 'catalog.rdf', profile)
                self.assertNotIn(prefix + 'original.html', profile)
                for asset in ['cover.svg', 'source.json', 'LICENSE.md']:
                    self.assertIn(prefix + asset, profile)
                self.assertIn('FULL PROJECT GUTENBERG', (ROOT / (prefix + 'LICENSE.md')).read_text())
                diag = read_json(prefix + 'source.json')['extraction_diagnostics']
                self.assertTrue(diag['reconstruction_verified'])
                self.assertEqual(diag['warnings'], [])

    def test_unrelated_and_unknown_rights_sources_rejected(self):
        item, other = self.config['books'][:2]
        rdf = readers.source_bytes(ROOT, None, item, '.rdf')
        raw = readers.source_bytes(ROOT, None, item, '.html')
        for metadata, text in [
            (readers.source_bytes(ROOT, None, other, '.rdf'), raw),
            (rdf, readers.source_bytes(ROOT, None, other, '.html')),
            (rdf.replace(b'Public domain in the USA.', b'Unknown'), raw),
            (rdf.replace(b'>en<', b'>fr<'), raw),
            (rdf.replace(b'Austen, Jane', b'Someone Else'), raw),
        ]:
            with self.subTest(), self.assertRaises(ValueError):
                classics.validate_edition(item, metadata, text)
        for key, value in [('catalog_url', 'https://example.invalid/1.rdf'), ('description_i18n', {'en': 'Only'}),
                           ('genre', 'unknown'), ('slug', 'pg-2-unrelated'), ('text_url', other['text_url'])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                classics.validate_classic({**item, key: value})
        invalid = copy.deepcopy(item)
        invalid['practice']['reading_level'] = 'unreviewed'
        with self.assertRaises(ValueError):
            classics.validate_classic(invalid)

    def test_cover_integrity_and_live_text(self):
        for item in self.config['books']:
            svg = classics.cover(item)
            self.assertEqual((ROOT / 'books' / item['slug'] / 'cover.svg').read_bytes(), svg)
            parsed = ElementTree.fromstring(svg)
            self.assertEqual(parsed.findtext('{*}title'), item['title'] + ' · ' + item['author'])
            self.assertNotRegex(svg.decode(), r'<(?:image|script|foreignObject)\b|href=|url\(')
        escaped = classics.cover({'title': '<Book & Test>', 'author': '<script>', 'genre': 'romance'})
        self.assertNotIn(b'<script>', escaped)
        ElementTree.fromstring(escaped)

    def test_all_sections_are_readable_and_distinct(self):
        seen = set()
        boilerplate = re.compile(
            r'(?im)^(?:contents|table of contents|list of illustrations|original|end papers|'
            r'footnotes?[.:]?|transcriber[’\x27]s? notes?|(?:a )?note on the text|\d{1,5}|'
            r'printed by .*|chiswick press.*|grosset & dunlap.*|other books by .*|'
            r'there’s more to follow!)$|\[\d+\]|\{\d+\}|\uFFFD|project gutenberg|https?://')
        for number, book in self.books.items():
            chapters = book['chapters']
            self.assertEqual(len({ch['title'] for ch in chapters}), len(chapters))
            for index, ch in enumerate(chapters, 1):
                with self.subTest(number=number, section=index):
                    self.assertEqual(ch['id'], f'chapter:{900000000 + number * 1000 + index}')
                    self.assertEqual(ch['source_url'], book['source']['url'])
                    self.assertIn('USA', ch['license_label'])
                    self.assertIn(book['author'], ch['attribution'])
                    body = (ROOT / ch['body']['path']).read_text()
                    self.assertEqual(ch['word_count'], len(body.split()))
                    self.assertGreaterEqual(ch['word_count'], 50)
                    self.assertNotRegex(body, boilerplate)
                    self.assertNotIn(ch['body']['sha256'], seen)
                    seen.add(ch['body']['sha256'])

    def test_reading_boundaries(self):
        def section(number, index):
            return (ROOT / self.books[number]['chapters'][index]['body']['path']).read_text()
        for number, length in {1342: 61, 1661: 12, 35: 17, 84: 28, 209: 25, 345: 29,
                               158: 55, 139: 17, 98: 45, 541: 34, 1429: 15, 946: 42, 160: 47,
                               10007: 17, 2776: 25, 3289: 15, 4368: 8, 550: 22, 339: 15}.items():
            self.assertEqual(self.books[number]['chapter_count'], length, number)
        self.assertIn('“I hope, my dear,”', section(1342, 12))
        self.assertTrue(section(1342, 26).startswith('CHAPTER XXVII.'))
        self.assertTrue(section(84, 0).startswith('Letter 1'))
        self.assertTrue(section(84, 4).startswith('Chapter 1'))
        self.assertIn('darkness and distance.', section(84, -1))
        self.assertTrue(section(35, -1).startswith('Epilogue'))
        self.assertTrue(section(345, 0).startswith('How these papers'))
        self.assertIn('Seven years ago', section(345, -1))
        self.assertTrue(section(139, 0).startswith('Mr. E. D. Malone'))
        self.assertIn('VOLUME II', section(158, 18))
        self.assertIn('VOLUME III', section(158, 36))
        self.assertTrue(section(98, 6).startswith('Book the Second'))
        self.assertTrue(section(98, 30).startswith('Book the Third'))
        self.assertIn('THE GIFT OF THE MAGI', section(2776, 1))
        self.assertIn('BEYOND THE BAYOU', section(160, 39))
        self.assertTrue(section(1429, 1).startswith('The Garden-Party'))
        self.assertTrue(section(4368, 0).startswith('The Offshore Pirate'))

    def test_apparatus_omissions_require_matching_note_and_page(self):
        page = ('<html><body><h2 id="a">Chapter 1</h2><p>One<a href="#fn1">[1]</a>.</p>'
                '<p class="footnote"><a id="fn1"></a>[1] Credit.</p>'
                '<div class="pg_body_wrapper">8</div><h2>Chapter 2</h2><p>Two.</p>'
                '<div id="end"></div></body></html>')
        opts = dict(start_id='a', end_id='end', omit_note_ids=['fn1'], omit_page_labels=['8'])
        result = extract_book(page, **opts)
        self.assertEqual(result['chapters'][0]['text'], 'Chapter 1\n\nOne.\n')
        for bad in [page.replace('class="footnote"', ''), page.replace('href="#fn1"', 'href="#other"'),
                    page.replace('[1] Credit', '[2] Credit'), page.replace('pg_body_wrapper', 'prose')]:
            with self.assertRaises(ExtractionError):
                extract_book(bad, **opts)


if __name__ == '__main__':
    unittest.main()
