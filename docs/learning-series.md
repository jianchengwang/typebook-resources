# Learning series and companion dictionaries

TypeBook's original English curriculum adds 16 series of 12 chapters and a collected edition of First Readers. Each chapter pairs a complete reading with three typing items drawn from the text. A learner can type a word, meet it in a phrase, then type the full sentence. A multiple-choice question points back to a passage and introduces a word in context. Each collected First Readers chapter retains the three checks from its original short edition.

The people, institutions, research observations, prices, travel arrangements, correspondence and project data in the new readings are fictional classroom examples. Age and difficulty labels are editorial starting points. They carry no formal proficiency certification.

## Suggested paths

| Audience | Suggested sequence |
| --- | --- |
| Children | First Readers, The Pocket Zoo, At Home with Kit, Room Nine, The Midnight Tram |
| Teens | Can We Talk?, Everyday English, The Midnight Tram, The Signal at Six, The School Paper, Write It Your Way |
| College | Everyday English, First Term, On Exchange, My First Internship, In the Meeting Room, The Writing Lab, The Working Inbox |
| Adults | Everyday English, The People Upstairs, On Exchange, My First Internship, In the Meeting Room, The Working Inbox, The Writing Lab |

A book can be useful to several age groups. Each path refers to the same book and dictionary IDs, so overlapping paths need only one copy. The classes include conversation, school, campus life, family, work, travel, writing and stories.

## Standalone dialogues

Four additional dictionaries cover family and classroom conversations, friendships and school clubs, campus life and research presentations, and daily errands and workplace communication. Each course has 12 lessons with two short exchanges per lesson. Learners can begin with a useful phrase, type a line that contains it and reply to that line. In the reply exercise, `example` preserves the preceding line even if the learner shuffles the entries.

`dict:840000` through `dict:840003` use `practice.dialogue` and `practice.lesson_count`. They can be imported without a reader. `tools/dialogues/<slug>.json` provides the translated exchanges. `study.turn` distinguishes `phrase`, `lead` and `reply`, while `study.kind` keeps phrase and sentence filters compatible with companion dictionaries.

## Data and compatibility

- `tools/reading_series.json` owns the paths, localized labels and study tags. `tools/series/<slug>.json` holds chapter metadata, reading checks and translated typing items. Each new chapter has its own UTF-8 text file in `books/learning-series/<slug>/chapters/` and each book has an original SVG cover.
- `book:830000` assembles the three parts of each existing story in `book:820001` through `book:820018` in their original order. Each combined chapter includes `source_book_id`, a level from 1 to 3, `reading_check` and two `additional_checks`. Keep all original IDs and bodies for older clients.
- `book:830001` through `book:830016` are the new series. The matching `dict:` entries use the same number. Each pair declares its counterpart in `practice.paired_id` along with `audiences`, `scenes`, per-audience `stages` and `difficulty`. Clients can select either resource independently.
- A dictionary payload remains an array with English `name` and Chinese `trans` values. It adds `trans_ja`, a `study` tag with a one-based lesson number, localized chapter title and kind (`word`, `chunk`, `sentence`), plus the source example for the first two items.
- `python3 tools/rebuild_first_readers.py --write` rebuilds the combined texts, dictionaries, title tables, catalogs, default profile and manifest offline. Keep published IDs and paths stable. Use `--check`, `python3 tools/verify.py` and the full test suite after editing. Validation checks exact evidence, translations, unique exercises, sentence provenance, progression, revisions, chapter sizes and byte hashes.
