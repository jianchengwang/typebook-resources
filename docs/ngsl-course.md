# NGSL · Words in Context

The first course on the adult path covers the 2,809 ranked headwords in the [New General Service List 1.2](https://www.newgeneralservicelist.com/new-general-service-list). The course follows the SFI rank in the official [statistics CSV](https://www.newgeneralservicelist.com/s/NGSL_12_stats.csv). The figures count distinct target headwords. They do not estimate how many words a learner knows or what percentage of any text they understand.

## Studying the course

Start with the first lesson in the catalog or download the complete verified course. Lessons 1–280 introduce ten words each. Lesson 281 covers ranks 2,801–2,809. Lessons 282–288 cover all 52 [supplementary headwords](https://www.newgeneralservicelist.com/s/SUP_lemmatized.csv) for days, months and numbers. These have no published frequency rank. May and March are months here, distinct from the verbs. We preserve the source order and use a separate position for saving answers. The local supplementary CSV uses UTF-8 without BOM and LF line endings. Stages 1–8 each group 300 words, stage 9 has 360 and the final stage covers 49 ranked words and all 52 additional entries. Course progress is separate from progress in the topic dictionary and its games.

Each headword is taught in one useful sense. The comparison can be a synonym, an opposite, a grammatical alternative or a commonly confused word. In particular, an article or preposition is often best learned by comparing two uses. Every headword has a phrase and a complete example containing the phrase, with an English gloss and Chinese and Japanese help. Each reading uses all the target words across one or two original paragraphs.

## Attribution and changes

The **New General Service List 1.2** by Charles Browne, Brent Culligan and Joseph Phillips is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). TypeBook used the ranked and supplementary headwords, normalized capitalization and added original contextual definitions, related-word contrasts, phrases, example sentences, translations and short readings. The adapted course data, including the editorial source rows, is available under the same [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) license. Credit the list authors and TypeBook, identify your changes, provide links to the source and license, and share adapted data under the same terms. This applies to the learning material. The TypeBook application code keeps its own license.

## Rebuilding the release

The five UTF-8 source files in `tools/ngsl/` are ordered by lesson number. Each lesson begins with `@number|English title|Chinese title|Japanese title`. A word row is delimited by vertical bars and contains the headword, three localizations of the meaning, comparison word, three localizations of its contrasting meaning, phrase, and three localizations of the example sentence. The locale order is English, simplified Chinese and Japanese. A line beginning with `>` is an English paragraph. Use a new line for each paragraph.

Run these commands from the resource repository.

```sh
python3 tools/rebuild_first_readers.py --write
python3 tools/rebuild_first_readers.py --check
python3 tools/verify.py
python3 -m unittest discover -s tests
```

The compiler checks source identities, order, translations, example uniqueness, phrase boundaries, paragraph coverage and stage order. It emits a single learning pack in `courses/ngsl-core/lessons.json` and a smaller index with lesson titles, search terms, attribution, a first lesson preview and the verified pack reference. Consumers must pin the published revision and verify the pack against its recorded byte count and SHA-256 digest.
