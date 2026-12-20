# TypeBook First Readers

This series contains 48 complete English stories with 7,120 words and 144 comprehension checks.
The stories, comprehension checks and course cover were created for TypeBook with AI assistance.
They use no external story text, characters or artwork. No separate third-party license is assigned.

Each lesson pairs a story with a word, a phrase and a sentence from the text. Each band has 16 stories. The first three stages introduce six stories per band. Five more stages revisit the three bands in pairs of stories, at the breakfast stalls, on the playground, on the way home, at family celebrations and by the sea.
They are editorial reading suggestions with no CEFR or age certification.

| Band | Words per story | Reading focus | Examples from the opening stages |
| --- | --- | --- | --- |
| 1 | 53–70 | Repetition, actions, colors and places | One Red Sock, The Blue Boat, Two Busy Boots, A Window for the Moon, The Bus on the Rug, The Last Pear |
| 2 | 123–149 | Dialogue, requests, time and everyday sequences | The Seed Post Office, Who Took the Ding?, Owl's Early Breakfast, The Button Club, A Line at the Bakery, A Kite for Two |
| 3 | 226–268 | Cause, prediction and inference | The Bell in the Fog, A Shadow with Ears, The Rain Map, The Third Chair, The Night Garden, A Library at Sea |

## Catalog fields

The course uses `book:830000` and `dict:830000`. Each chapter has a
`practice.first_reader_level` between 1 and 3. Each lesson title is available in English,
Simplified Chinese and Japanese. Each lesson has a `reading_check` and two
`additional_checks`. Each check contains an English `question`, three
distinct strings in `choices`, a zero-based `answer` and verbatim `evidence` from that chapter.
Each check includes a vocabulary card with a `term` found in the quoted line and a `meaning` in
English, Simplified Chinese and Japanese. The series introduces 144 different words and phrases.
Clients should accept older checks without cards and omit malformed or stale exercises.
Only the story is in the text to be typed.

## Maintenance

Edit the full stories and cover in `books/learning-series/first-readers/`. Edit the
lesson titles, levels, questions and exercises in `tools/series/first-readers.json`.
Keep the lesson order in sync with the full stories and the paired exercises.

```sh
python3 tools/rebuild_first_readers.py --write
python3 tools/rebuild_first_readers.py --check
python3 tools/verify.py
python3 -m unittest discover -s tests -v
```
