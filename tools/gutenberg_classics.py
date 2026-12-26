"""Checks and original SVG covers for the general English classics collection."""
import html
import re
import textwrap
from xml.etree import ElementTree

from import_hf_readers import require

IMPORT_ID = 'gutenberg-english-classics-v1'
MIRROR = 'https://gutenberg.pglaf.org/cache/epub'
LEVELS = ('accessible', 'intermediate', 'advanced')
# Each genre has a distinct device. All geometry is local to the cover.
DESIGNS = {
    'mystery': (
        '#173e37', '#d6c477',
        '<circle cx="-18" cy="-15" r="49"/><circle cx="-18" cy="-15" r="39"/>'
        '<path d="M17 20l11 11 6-6 42 42-13 13-42-42 7-7M-39-23q6-15 22-16"/>'),
    'science-fiction': (
        '#162e55', '#9ed9f1',
        '<circle r="48"/><ellipse rx="90" ry="21" transform="rotate(-26)"/>'
        '<path d="M-65-63v24m-12-12h24m104 93v23M40 54h23"/><circle cx="60" cy="-65" r="5"/>'),
    'gothic': (
        '#43213f', '#eda997',
        '<path d="M-50 66V-3Q-50-44 0-77Q50-44 50-3V66ZM-65 66H65M-50 6H50M0 6V66"/>'
        '<path d="M-4-48a20 20 0 1 0 24 24A24 24 0 0 1-4-48Z"/>'),
    'romance': (
        '#7e2e3d', '#f8c299',
        '<path d="M0 70V-21M0 47Q-55 45-65 6Q-14 6 0 47ZM0 25Q15-11 60-12Q55 20 0 25Z"/>'
        '<path d="M0-16Q-40-16-41-63L-16-49L0-75L16-49L41-63Q40-16 0-16Z"/>'),
    'society': (
        '#2f4054', '#e7c787',
        '<path d="M-88-22L0-70L88-22ZM-86-10H86M-83 49H83M-94 61H94"/>'
        + ''.join(f'<path d="M{x}-10V49"/>' for x in (-66, -56, -25, -15, 15, 25, 56, 66))),
    'adventure': (
        '#754025', '#f6d596',
        '<path d="M-68 27H68L52 45H-44ZM-9 18V-70L-62 18ZM3-53V18H57Z"/>'
        '<path d="M-81 59q20-16 40 0t40 0 40 0 40 0"/><circle cx="53" cy="-49" r="14"/>'),
    'story-collection': (
        '#23525a', '#efd69b',
        '<path d="M0 58Q-34 32-77 41V-46Q-31-56 0-33Q31-56 77-46V41Q34 32 0 58ZM0-32V58"/>'
        '<path d="M-90-31V55Q-44 47-13 67M90-31V55Q44 47 13 67M-19-67H19M0-86V-48"/>'),
}


def validate_classic(book):
    number = book['gutenberg_id']
    root = f'{MIRROR}/{number}/pg{number}'
    require(book['text_url'] == root + '-images.html' and book['catalog_url'] == root + '.rdf',
            'Incorrect Gutenberg mirror paths')
    require(book['slug'].startswith(f'pg-{number}-'), 'Book slug does not match edition')
    require(book['genre'] in DESIGNS, 'Missing classic genre')
    require(book['practice']['reading_level'] in LEVELS and book['practice']['not_cefr_tested'] is True,
            'Invalid editorial reading level')
    blurbs = book['description_i18n']
    require(set(blurbs) == {'en', 'zh-CN', 'ja'} and
            all(isinstance(x, str) and x.strip() and x == x.strip() for x in blurbs.values()),
            'Missing localized introduction')


def validate_edition(book, rdf, raw):
    """Bind both downloaded files to the reviewed edition, language and author."""
    number = book['gutenberg_id']
    root = ElementTree.fromstring(rdf)
    ns = {'pg': 'http://www.gutenberg.org/2009/pgterms/', 'dc': 'http://purl.org/dc/terms/',
          'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'}
    editions = root.findall('pg:ebook', ns)
    require(len(editions) == 1 and editions[0].get('{' + ns['rdf'] + '}about') == f'ebooks/{number}',
            'Mismatched catalog edition')
    edition = editions[0]
    require(edition.findtext('dc:rights', namespaces=ns) == 'Public domain in the USA.',
            'Missing US public-domain declaration')
    require(edition.findtext('dc:title', namespaces=ns) == book['catalog_title'],
            'Mismatched catalog title')
    require([x.text for x in edition.findall('dc:language/rdf:Description/rdf:value', ns)] == ['en']
            and edition.find('.//{*}trl') is None, 'Unexpected language or translator')
    authors = edition.findall('dc:creator/pg:agent', ns)
    require(len(authors) == 1 and authors[0].findtext('pg:name', namespaces=ns) == book['authors_catalog']
            and authors[0].findtext('pg:deathdate', namespaces=ns) == str(book['rights']['author_death_year']),
            'Mismatched author or life dates')
    require(re.search(rf'<link rel="dcterms\.isFormatOf" href="https?://www\.gutenberg\.org/ebooks/{number}">',
                      raw.decode('utf-8-sig')) is not None, 'Mismatched source edition')


def cover(book):
    """Render a jacket with a self-contained line illustration and live type."""
    background, accent, ornament = DESIGNS[book['genre']]
    title = book['title']
    wraps = (textwrap.wrap(title, width=width, break_long_words=False, break_on_hyphens=False)
             for width in range(17, 8, -1))
    lines = min(wraps, key=lambda candidate: (len(candidate), max(map(len, candidate))))
    require(1 <= len(lines) <= 4, 'Review cover title wrapping: ' + title)
    size = min(51, 625 // max(map(len, lines)))
    title_start = 405 - (len(lines) - 1) * 27
    labels = ''.join(f'<text y="{title_start + i*54}">{html.escape(line)}</text>' for i, line in enumerate(lines))
    genre = book['genre'].replace('-', ' ').upper()
    author = html.escape(book['author'])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="640" viewBox="0 0 480 640">\n'
            f'<title>{html.escape(title)} · {author}</title>'
            f'<rect width="480" height="640" fill="{background}"/>'
            f'<g stroke="{accent}" fill="none"><rect x="20" y="20" width="440" height="600" stroke-width="2"/>'
            f'<rect x="27" y="27" width="426" height="586"/>'
            '<g stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round" transform="translate(240 191)">'
            f'{ornament}</g><path d="M130 527H350"/></g>'
            f'<g transform="translate(240)" text-anchor="middle" fill="{accent}">'
            f'<text y="73" font-size="17" letter-spacing="4" font-family="sans-serif">{genre}</text>'
            f'<g font-family="Georgia, serif"><g fill="#fff8e8" font-size="{size}" font-weight="bold">{labels}</g>'
            f'<text y="573" font-size="25">{author}</text></g></g></svg>\n').encode()
