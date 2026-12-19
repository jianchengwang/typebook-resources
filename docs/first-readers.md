# TypeBook First Readers

This series contains 18 original English stories in 54 short chapters, with 2,860 words.
The stories, comprehension checks and vector covers were created for TypeBook with AI assistance.
They use no external story text, characters or artwork. No separate third-party license is assigned.

Each book tells a single story in three parts. The bands below describe the current edition.
They are editorial reading suggestions with no CEFR or age certification.

| Band | Words per chapter | Reading focus | Books |
| --- | --- | --- | --- |
| 1 | 19–24 | Repetition, actions, colors and places | One Red Sock, The Blue Boat, Two Busy Boots, A Window for the Moon, The Bus on the Rug, The Last Pear |
| 2 | 45–53 | Dialogue, requests, time and everyday sequences | The Seed Post Office, Who Took the Ding?, Owl's Early Breakfast, The Button Club, A Line at the Bakery, A Kite for Two |
| 3 | 84–93 | Cause, prediction and inference | The Bell in the Fog, A Shadow with Ears, The Rain Map, The Third Chair, The Night Garden, A Library at Sea |

## Catalog fields

Existing consumers can read the chapter bodies as ordinary text. `practice.first_reader_level` is
an optional integer from 1 through 3. Titles and descriptions are localized in English, Simplified
Chinese and Japanese. Each optional chapter `reading_check` contains an English `question`, three
distinct strings in `choices`, a zero-based `answer` and verbatim `evidence` from that chapter.
Each check includes a vocabulary card with a `term` found in the quoted line and a `meaning` in
English, Simplified Chinese and Japanese. The series introduces 54 different words and phrases.
Clients should accept older checks without cards and omit malformed or stale exercises.
Only the story is in the text to be typed.

## Maintenance

Edit the source text and covers in `books/first-readers/<slug>/`. Edit metadata and checks in
`tools/first_readers.json`. Keep published numbers and chapter order stable. IDs derive from the
book number and chapter position. The builder preserves the other catalogs and existing book IDs.

```sh
python3 tools/rebuild_first_readers.py --write
python3 tools/rebuild_first_readers.py --check
python3 tools/verify.py
python3 -m unittest discover -s tests -v
```
