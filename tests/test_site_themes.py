import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import site_themes


class SiteThemes(unittest.TestCase):
    def test_catalog_matches_sources_and_only_default_is_bundled(self):
        rows = site_themes.build(ROOT)
        self.assertEqual(rows, json.loads((ROOT / site_themes.CATALOG).read_text()))
        profile = json.loads((ROOT / 'profiles/default.json').read_text())
        self.assertEqual(profile['themes'], ['theme:paper'])
        self.assertEqual({p for p in profile['files'] if p.startswith('themes/')}, {'themes/paper.json'})
        self.assertEqual([r['slug'] for r in rows if r['included_in_default_profile']], ['paper'])
        for row in rows:
            colors = json.loads((ROOT / row['body']['path']).read_text())
            for mode in ('light', 'dark'):
                self.assertEqual(row['preview'][mode], {k: colors[mode][k] for k in site_themes.PREVIEW})

    def test_invalid_or_unreadable_data_is_rejected(self):
        for key, value in (('id', 'theme:clean'), ('title_i18n', {'en': 'Incomplete'}),
                           ('light', {'text': 'url(https://example.org)'}), ('dark', {'extra': '#888888'}),
                           ('dark', {'accent': '#111111'}), ('light', {'muted': '#fafafa'})):
            with self.subTest(key=key, value=value):
                source = json.loads((ROOT / 'themes/paper.json').read_text())
                if key in ('light', 'dark'):
                    source[key].update(value)
                else:
                    source[key] = value
                with self.assertRaises(ValueError):
                    site_themes.validate(source, 'paper')
