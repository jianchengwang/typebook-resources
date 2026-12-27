# Courses and companion dictionaries

The 23 entries in `catalogs/courses.json` have stable slugs, translations, audiences, scenes, lesson titles, covers and optional path positions. A paired entry points to a book and a dictionary. A dialogue entry points to a standalone exercise collection. The speaking course has its own unit files. The NGSL vocabulary course has a searchable word index, a first lesson preview and a separate verified lesson pack. Use these references to keep course study separate from general-purpose reading and dictionary pickers. Older clients can keep using their existing book and dictionary catalogs and continue from the same local records.

There are 1,680 lessons in the catalog, including 288 [NGSL lessons](ngsl-course.md). The 17 reading courses have 48 chapters each, including a collected edition of First Readers. Each chapter pairs a complete reading with three typing items drawn from the text. A learner can type a word, meet it in a phrase, then type the full sentence. A multiple-choice question points back to a passage and introduces a word in context. Each First Readers chapter includes three questions with evidence from the story.

The people, institutions, research observations, prices, travel arrangements, correspondence and project data in the new readings are fictional classroom examples. Age and difficulty labels are editorial starting points. They carry no formal proficiency certification.

## Suggested paths

| Audience | Suggested sequence |
| --- | --- |
| Children | First Readers, The Pocket Zoo, At Home with Kit, Room Nine, The Midnight Tram |
| Teens | Can We Talk?, Everyday English, The Midnight Tram, The Signal at Six, The School Paper, Write It Your Way |
| College | Everyday English, First Term, On Exchange, My First Internship, In the Meeting Room, The Writing Lab, The Working Inbox |
| Adults | NGSL · Words in Context, Everyday English in Action, Everyday English, The People Upstairs, On Exchange, My First Internship, In the Meeting Room, The Working Inbox, The Writing Lab |

A book can be useful to several age groups. Each path refers to the same book and dictionary IDs, so overlapping paths need only one copy. The classes include conversation, school, campus life, family, work, travel, writing and stories.

## Stage goals and challenges

Each reading course has four stages of twelve lessons, except First Readers which uses eight shorter stages of six. The four dialogue courses use six stages of twelve lessons. All 96 stages have one transfer task with a prompt and a possible answer. A learner can say or write a response before comparing it with the example. Wording can vary. The app records a learner's own decision to retry or move on.

- Children describe a morning routine, help a guest feel welcome, take turns on a playground or record a sound postcard.
- Teens follow a school radio mystery, interview students for the paper, settle a group chat disagreement or turn a diary into a speech.
- College students share a kitchen, balance a job with classes, check a print order and review evidence for a campus report.
- Adults plan meals and journeys, organize family responsibilities, compare proposals, hand over a shift and write a follow-up email.

The same structure supports short and long courses. `sections[].units` lists consecutive six-lesson blocks, starting at one. The paired and dialogue sections live in `tools/reading_series.json`. Each contains localized `title`, `goal`, `task.prompt` and `task.model` fields. A course's `materials.focus` lists a word and a phrase from each reading, or the two phrases from a dialogue lesson.

## Everyday English in Action

Adults start with eight stages, each with six units of six lessons. The 288 scenarios draw on daily life in mainland China and Southeast Asia. The examples include morning routines, family and neighbors, buying food and eating out, clothing and shopping, housing and local services, commuting and travel, and making or adjusting plans. The last stage brings the skills together to help a new neighbor settle in, prepare for a community event and rearrange plans when a journey changes. Names, prices, transit schedules and service arrangements belong to individual teaching scenarios. Learners ask hosts or staff about local expectations.

The `sections` in `courses/everyday-speaking/about.json` define the order in the course. Each section includes a goal and an ordered list of unit IDs. Units 1–48 and lessons 1–288 follow the learning sequence directly. The title at index 0 belongs to lesson 1. Store progress by course revision to keep unrelated lessons separate. Each unit's `focus` lists the English words and expression per lesson for previews and search.

The `unit-XX.json` files contain English, simplified Chinese and Japanese text. Two `words` and one `phrase` have contextual meanings. The learner takes turns 2, 4, 6 and 8 of each conversation. Each word occurs in the conversation. The expression occurs verbatim in a learner reply. Each transfer task provides a new prompt, a goal with different details, and one possible answer for self-assessment. Other answers can also be valid. Speaking is self-assessed and the course grants no proficiency certificate.

### Vocabulary audit

The English teaching examples and contextual glosses are original. We used the [New General Service List 1.2](https://www.newgeneralservicelist.com/new-general-service-list) by Browne, Culligan and Phillips and the [NGSL-Spoken 1.2](https://www.newgeneralservicelist.com/ngsl-spoken) by Browne and Culligan as frequency references. Both lists are available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Their definitions and research CSVs are not included in the course.

To reproduce the offline check, download the [general stats](https://www.newgeneralservicelist.com/s/NGSL_12_stats.csv), [general forms](https://www.newgeneralservicelist.com/s/NGSL_12_lemmatized_for_research.csv), [spoken stats](https://www.newgeneralservicelist.com/s/NGSL-Spoken_12_stats.csv) and [spoken forms](https://www.newgeneralservicelist.com/s/NGSL-Spoken_12_lemmatized_for_research.csv) to a local folder. Run `python3 tools/check_speaking_vocabulary.py <folder> --study`. The script verifies all four original file hashes and uses lowercased written forms from the research lists, irrespective of sense.

| Reference | Matches among 576 practice slots | Matches among 437 distinct written forms |
| --- | ---: | ---: |
| NGSL first 1,000 | 433 | 316 |
| All NGSL | 562 | 424 |
| NGSL-Spoken | 375 | 268 |
| Either list | 566 | 428 |

These overlapping counts describe the two highlighted words per lesson only. They do not measure whole-dialogue coverage, unique lemmas or learner proficiency. A few useful scenario terms such as “spoon” remain even where neither list provides a match.

For the 816 readings the same audit counts just the single word that introduces each set of typing exercises. Of these, 780 appear on NGSL, 543 on NGSL-Spoken and 784 on either list. Among the 606 new readings, 604 focus words appear on at least one list. The two exceptions are “scarf” and “spicy”. In the four dialogue courses the script checks the individual word forms inside each focus phrase. A match on one word makes no claim about the frequency of the whole expression.

The adult path begins with NGSL at step 1, followed by this speaking course at step 2. The index advances adult paired steps by two while keeping the original edition numbers intact. Other paths are unchanged. Dialogue collections can supplement any stage in their audience group.

## Standalone dialogues

Four additional dictionaries cover family and classroom conversations, friendships and school clubs, campus life and research presentations, and daily errands and workplace communication. Each course has 72 lessons with two short exchanges per lesson. Learners can begin with a useful phrase, type a line that contains it and reply to that line. In the reply exercise, `example` preserves the preceding line even if the learner shuffles the entries.

`dict:840000` through `dict:840003` use `practice.dialogue` and `practice.lesson_count`. They can be imported without a reader. `tools/dialogues/<slug>.json` provides the translated exchanges. `study.turn` distinguishes `phrase`, `lead` and `reply`, while `study.kind` keeps phrase and sentence filters compatible with companion dictionaries.

## Data and compatibility

- `tools/reading_series.json` owns the paths, localized labels and study tags. `tools/series/<slug>.json` holds chapter metadata, reading checks and translated typing items. Each new chapter has its own UTF-8 text file in `books/learning-series/<slug>/chapters/` and each book has an original SVG cover.
- `book:830000` contains 48 complete First Readers stories in three bands of 16 lessons each. Every chapter includes `practice.first_reader_level`, `reading_check` and two `additional_checks`. Its companion `dict:830000` contains 144 matching typing items.
- `book:830001` through `book:830016` are the new series. The matching `dict:` entries use the same number. Each pair declares its counterpart in `practice.paired_id` along with `audiences`, `scenes`, per-audience `stages` and `difficulty`. Clients can select either resource independently.
- A reading course has one generated `courses/readings/<slug>.json` chapter pack. It contains each full text and its original title and questions, with the source lesson number. The course manifest points to this pack and its dictionary by byte count and SHA-256. The reading library still uses the ordinary chapter files. `practice.lesson_count` allows a client to append only new lessons after local edits.
- A dictionary payload remains an array with English `name` and Chinese `trans` values. It adds `trans_ja`, a `study` tag with a one-based lesson number, localized chapter title and kind (`word`, `chunk`, `sentence`), plus the source example for the first two items.
- `python3 tools/rebuild_first_readers.py --write` rebuilds the dictionaries, title tables, catalogs, default profile and manifest offline. Keep published IDs and paths stable. Use `--check`, `python3 tools/verify.py` and the full test suite after editing. Validation checks exact evidence, translations, unique exercises, sentence provenance, progression, revisions, chapter sizes and byte hashes.
