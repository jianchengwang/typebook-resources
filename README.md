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
| Learning prompts | 21 individual skills with English instructions and Chinese and Japanese translations |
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

## Learning skills

The [prompt catalog](catalogs/prompts.json) lists 21 individual skills. Each
has a required `prompts/<id>/SKILL.md` containing its English instructions.
The paired JSON supplies Chinese and Japanese translations, localized labels,
input variables and output settings. The catalog records a path, byte count
and SHA-256 for each Markdown file. See [the skill format and rendering
examples](docs/prompts.md).

Pick a conversation partner, rehearse a specific situation, practise vocabulary
or grammar, revise a text, or build a story. The five image skills produce
illustration instructions for an image model. The typing skill supplies clean
English prose. The learner’s first language guides hints and translations.
English-only mode keeps every visible response in English.

## Activity packages

The [package catalog](catalogs/skills.json) offers three guided workflows with
11 activities. Each package has a portable `SKILL.md` and a `skill.json`
containing labels, examples, a slash command and a choice of activities.

| Package | Command | Activities |
| --- | --- | --- |
| [English coach](skills/english-coach/SKILL.md) | `/english` | Vocabulary cards, sentence correction, sentence analysis and quizzes |
| [Typing studio](skills/typing-coach/SKILL.md) | `/typing` | Passages, focused drills and dialogues |
| [Creative studio](skills/creative-studio/SKILL.md) | `/create` | Storybooks, slides, editable whiteboards and interactive HTML lessons |

TypeBook supplies the renderers. A page can offer pronunciation, typing,
saving, follow-up prompts, illustration prompts and immediate quiz feedback.
The learner confirms model requests. For a playable word game, the host
provides `/play`. These packages contain only instructions and metadata.

After changing a package, increment its revision and run
`python3 tools/rebuild_skills.py --write`. The catalog records separate
byte lengths and hashes for its guide and activity definitions.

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
prompts/                     Individual SKILL.md files, translations and metadata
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
tools/rebuild_prompts.py     Validate individual skills, render instructions and rebuild the catalog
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
