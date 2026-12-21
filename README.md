# TypeBook Resources

Standalone official resource catalog extracted from TypeBook.fun on November 2,
2026. This independent public repository contains resources, catalogs and validation tools;
the application source remains in its existing repository.

## Contents

| Resource | Included |
| --- | --- |
| Demo anthology | 3 original articles |
| Additional starter articles | 3 original articles retained in the official catalog |
| Books | 117 entries, including 17 course books and 100 library books (96 English originals for young readers, 3 retained books and one 64-story anthology). 3,167 public reading sections. 100 standalone records retained for compatibility |
| Dictionaries | 49 dictionaries, 85,295 entries including 2,448 words, chunks and sentences from the learning series and 1,728 exercises from 576 short exchanges |
| Courses | 22 courses with 1,392 lessons across 17 reading pairs, 4 dialogue collections and a 288-lesson adult speaking course |
| Study skills | 3 packages with 11 activities for English, typing and creative work, with English, Chinese and Japanese controls |
| Learning prompts | 3 built-in modes and 18 task templates, including four practical conversation scenarios, with titles and prompts in English, Chinese and Japanese |
| Live2D models | 8 models, 158 files |
| Browser support assets | Existing speech model, WASM/runtime files, Live2D core and other public assets |

Original books:

- A Christmas Carol, Charles Dickens: 5 stored chapters.
- A Study in Scarlet, Arthur Conan Doyle: 14 stored chapters.
- The Wind in the Willows, Kenneth Grahame: 7 stored chapters.

The November 2026 reader addition contains 100 short English children’s stories
from Hugging Face’s GlotStoryBook dataset, individually verified as CC BY 3.0
or CC BY 4.0. The public **Children's Short Stories / 儿童短故事合集** anthology presents 64 of these stories, one complete story per chapter. The three original
long-form readers remain independent. Old standalone IDs, source files and covers
are preserved in a compatibility catalog, not repeated in the default book picker.
See [the anthology structure and import notes](docs/childrens-short-stories.md) and
[the reading list and reproducible importer](docs/huggingface-readers.md).

For the original three books, chapter boundaries and content are preserved as currently stored. This export
does not assert that every edition's original chapter structure is represented.
Dictionary JSON, chapter text, images and model binaries retain their original
bytes. Git attributes disable newline conversion for payload files.

## Courses

The [course index](catalogs/courses.json) is discoverable via `manifest.catalogs.courses`. The adult course *Everyday English in Action* covers 8 stages of 36 lessons, with 1,152 learner turns and 288 new situations for independent replies. Each lesson highlights two common words and an expression from the conversation. See [the syllabus and vocabulary audit](docs/learning-series.md#everyday-english-in-action). Its payloads are separate from all book and dictionary entries. Append-only updates keep published lesson IDs, original texts and unit checksums stable.

## Learning series

[Seventeen paired books and dictionaries](docs/learning-series.md) offer suggested paths for children, teens, college students and adults. Each course contains 48 texts. The 816 readings include 912 comprehension checks. All reading and dialogue courses include stage goals and a total of 96 original challenges with example answers. Each chapter has a word, phrase and sentence for typing practice.

[First Readers](docs/first-readers.md) is the first children's course. Its 48 stories each
have three comprehension checks and three typing exercises. The reading library lists
the separate 64-story anthology and other general reading, with no duplicate course stories.

## English-original children and youth readers

The new collection adds **96 complete narrative works** from pinned Project Gutenberg
editions: fantasy, growing-up stories, adventures, animals and genuine story collections.
Examples include *Alice’s Adventures in Wonderland*, *The Wonderful Wizard of Oz*,
*The Secret Garden*, *A Little Princess*, *Anne of Green Gables*, *Little Women*,
*The Railway Children*, *Black Beauty* and *Treasure Island*.
Together the new books provide **2,261 reading sections and 6,304,068 words**.
Sections follow chapters, stories, letters and literary framing as appropriate;
they are not 2,261 independently numbered original chapters. *Little Women* has
both parts and 47 chapters. The prior books and short-story anthology remain intact.

All new entries have English, Chinese and Japanese display titles, editorial age
and content notes, exact source hashes and per-book license notices. The official
sources declare public domain in the USA; this is not a worldwide copyright claim.
Original prose can be challenging for English learners and is not CEFR-certified.
Practice text preserves narrative and framing while omitting navigation, illustrations,
publishing apparatus and some non-narrative prefatory matter. Full downloaded source
HTML remains available for reference. See [the complete reading list, rights and import
workflow](docs/english-original-readers.md).

## Multilingual book titles

All 117 public books and 100 archived standalone records include `title_i18n` with `en`, `zh-CN` and `ja` display titles.
The existing English `title`, chapter text and original credits are unchanged.
See [the field contract and reproducible editing workflow](docs/book-titles.md).
Application integration is separate; this resource update does not deploy the site.

## Learning and typing prompts

The 21-prompt catalog includes 3 built-in modes and 18 task templates.
The six groups cover conversation, vocabulary, reading/writing,
grammar, children's stories, and image prompts. Four conversation templates
provide focused practice at a cafe, asking for directions, checking in at a hotel,
and interviewing for a job. Across all entries, there are 15 English learning
prompts, 1 English passage typing prompt and 5 image generation prompts.

Image tasks cover vocabulary cards, scenes, spatial relationships, four-panel
stories, and a single illustrated storybook page. They request readable English
and Simplified Chinese labels or captions. Image models can still make spelling,
translation or layout mistakes, so review the result before learning from it.
The storybook manuscript is a text task that also supplies bilingual prompts for
individual illustrated pages. Use an image model for the illustrations.

All 21 prompts have revised instructions in three languages. The two conversation
modes respect the selected companion name. Practice tasks wait for an attempt
before giving feedback, and the copy-typing mode returns clean English prose.
The catalog records old text hashes so an importer can recognize unedited
official prompts while keeping a learner’s personal changes intact.

All prompts include `title_i18n` and `prompt_i18n` maps for `en`, `zh-CN` and `ja`,
plus localized descriptions and group labels, output types and placeholder
metadata. The application can import the prompts and route image templates to
the configured image model. For consistent results, fill declared defaults before sending a template.
Learners can change the scenario or difficulty in conversation.
See [task selection, field contracts, current integration limits and local
rendering](docs/prompts.md).

## Study skills

The [skills catalog](catalogs/skills.json) lists three independent packages. [English coach](skills/english-coach/SKILL.md) offers vocabulary cards, sentence correction, sentence analysis and quizzes. [Typing studio](skills/typing-coach/SKILL.md) builds a passage, a focused drill or a dialogue. [Creative studio](skills/creative-studio/SKILL.md) provides storybooks, PowerPoint outlines, whiteboard diagrams and HTML lessons.

Each directory contains a portable `SKILL.md` with a name, description and teaching instructions. A companion `skill.json` declares localized labels, examples, a slash command and activities. Each activity selects one supported response format and may offer a choice of lengths. A skill never installs executable plugins or changes providers. The TypeBook app supplies its own renderers and waits for the learner to send the prepared request.

For changes, update the package revision and run `python3 tools/rebuild_skills.py --write`. The discovery index records separate byte lengths and SHA-256 values for both files. Check the catalog and the complete inventory before publishing.

## Layout

```text
manifest.json                Lightweight v2 discovery index with hashed references
catalogs/files.json          On-demand complete file inventory and SHA-256
provenance.json              Source commit, export scope and exclusions
catalogs/                    Book, dictionary, article, prompt, skill and model metadata
profiles/default.json        Suggested smaller frontend bundle
books/                       Chapter text and covers
collections/demo-anthology/  Original demo articles
articles/starter/            Existing additional starter articles
dictionaries/                Complete official dictionary JSON
prompts/                     Prompt source JSON and localized display metadata
skills/                      SKILL.md instructions and declarative activity metadata
live2d/models/               All eight model directories and their dependencies
paradee/, onnx-runtime/      Existing browser speech assets
tools/verify.py              Offline integrity and dependency checks
tools/import_hf_readers.py   Pinned, license-checked short-reader importer
tools/import_gutenberg_readers.py  Offline full-book importer with pinned sources
tools/gutenberg_readers.json  96 reviewed editions, titles and chapter inventories
tools/hf_readers.json        Curated reading list and upstream checksums
tools/book_titles.json       English, Chinese and Japanese book display titles
tools/story_anthology.py     Shared-body anthology and reversible old/new ID mapping
catalogs/standalone-readers.json  Preserved short-reader records, not public listings
tools/rebuild_prompts.py     Offline prompt validation, rendering and catalog rebuild
tools/rebuild_skills.py      Offline skill and activity checks and catalog generation
tests/                       Offline importer, prompt and skill regression tests
docs/                       Hosting, frontend integration and rights notes
```

All catalog paths are relative to this repository root. Resolve them against
the manifest directory, rather than against the website's origin.
`manifest.json` covers the payloads and supporting files; it excludes itself.
Its v2 file inventory loads separately; optional per-file source audit data lives
in a deduplicated sidecar. The old inline `manifest.files` field is removed. Dictionary titles include English, Chinese and Japanese.
See [compact manifest and dictionary titles](docs/compact-manifest.md).
It contains no API keys, credentials, private user content or user progress.

## Verify locally

Python 3 is sufficient; no npm installation or backend is needed.

```sh
python3 tools/rebuild_first_readers.py --check
python3 tools/import_gutenberg_readers.py --check
python3 tools/rebuild_prompts.py --check
python3 tools/rebuild_skills.py --check
python3 tools/rebuild_metadata.py --check
python3 tools/verify.py
python3 -m unittest discover -s tests -v
```

The validator checks every recorded file's size and SHA-256, dictionary entry
counts, anthology/archive mappings, per-story credits, chapter references,
prompt files, skills, model dependencies and the default profile. This validates a resource repository, not a running TypeBook application.

## Recommended distribution

The full resource set is approximately 352 MiB. Live2D files account for about
211 MiB. The suggested default profile is about 97 MiB. It includes the
browser runtimes, books, dictionaries, prompts, study skills, demo and starter
texts, and Lafei (`live2d:7`). Original Gutenberg HTML audit sources are retained in the full
repository but excluded from the default practice bundle. The other seven models can be loaded on demand.

TypeBook's resource import dialog follows this public repository's `main` by
default, with a pinned commit as a fallback, and verifies downloaded catalogs and
text payloads. A published commit URL provides a reproducible snapshot. New
prompts must be published and explicitly imported before existing users can
select them. The default profile also describes a possible smaller bundled distribution.
Load individual dictionaries, chapters and models only when opened;
shipping static files does not require downloading all of them at startup.

See [the implementation assessment](docs/frontend-resource-strategy.md).
Application integration is maintained in the separate application repository.
Existing Cloudflare R2 objects and D1 rows are retained.

## Repository

Public repository: https://github.com/jianchengwang/typebook-resources

For a new checkout:

```sh
git clone https://github.com/jianchengwang/typebook-resources.git
```

Use the `manifest.json` at a fixed commit or release when
configuring an app. A `main` URL is convenient for browsing, but its contents
can change. See [the hosting contract](docs/resource-hosting.md).

## Rights

Existing notices and attribution are preserved. A resource being configured as
"official" in TypeBook does not assign it a new redistribution license.
Third-party resources without recorded license metadata remain marked
`not-recorded-in-source`; this repository assigns no blanket MIT or other
license to those assets. Review [the resource rights notes](docs/RIGHTS.md)
before public distribution.
