# TypeBook Resources

TypeBook's public resource catalog began with an export on November 2, 2026.
This repository includes study materials, the official Storybooks package,
editable app templates and tools to verify them. The TypeBook platform has
its own application repository.

## Contents

| Resource | Included |
| --- | --- |
| Demo anthology | 3 original articles |
| Additional starter articles | 3 original articles retained in the official catalog |
| Books | 177 entries, including 17 course books and 160 library books (60 general classics, 96 English originals for young readers, 3 retained books and one 64-story anthology). 4,605 public reading sections. 100 standalone records retained for compatibility |
| Dictionaries | 57 dictionaries, 85,547 entries including 2,448 words, chunks and sentences from the learning series and 1,728 exercises from 576 short exchanges |
| Courses | 23 courses with 1,680 lessons across 17 reading pairs, 4 dialogue collections, 288 adult speaking lessons and 288 NGSL vocabulary lessons |
| Study skills | 9 packages, 39 activities and 105 ready-to-use examples in English, simplified Chinese and Japanese |
| [Site themes](catalogs/themes.json) | Inkwell, Sea salt, Evergreen and Terracotta. Each includes light and dark colors and three localized names. |
| [Featured apps](apps/README.md) | 23 copyable web apps including six reading and typing panels, each with complete English, Chinese and Japanese sources |
| Live2D models | 12 models, 220 files |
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

[NGSL · Words in Context](docs/ngsl-course.md) opens the adult path. The 288 readings cover all 2,809 ranked NGSL 1.2 headwords and 52 supplementary entries with contextual meanings, related words, phrases and translated examples. The first lesson is available as a sample in the course index.

## Learning series

[Seventeen paired books and dictionaries](docs/learning-series.md) offer suggested paths for children, teens, college students and adults. Each course contains 48 texts. The 816 readings include 912 comprehension checks. All reading and dialogue courses include stage goals and a total of 96 original challenges with example answers. Each chapter has a word, phrase and sentence for typing practice.

[First Readers](docs/first-readers.md) is the first children's course. Its 48 stories each
have three comprehension checks and three typing exercises. The reading library lists
the separate 64-story anthology and other general reading, with no duplicate course stories.

## English classics for general readers

[Sixty additional English originals](docs/english-classics.md) include *Pride and
Prejudice*, *The Adventures of Sherlock Holmes*, *The Great Gatsby*, *The Time
Machine*, *Jane Eyre*, *Dubliners* and *The Garden Party and Other Stories*.
The books add 1,438 reading sections and 4,503,579 words. Each has a three-language
introduction, an editorial difficulty estimate, content notes and an original
cover. Check the source and local rights before redistribution.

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

All 177 public books and 100 archived standalone records include `title_i18n` with `en`, `zh-CN` and `ja` display titles.
The existing English `title`, chapter text and original credits are unchanged.
See [the field contract and reproducible editing workflow](docs/book-titles.md).
Application integration is separate; this resource update does not deploy the site.

## Featured apps

Import a featured app in [TypeBook](https://app.typebook.fun/apps) or download a
[portable edition](apps/README.md). Its editable files live together in a local
workspace. Packages include only published source files, initial data and media.
Your answers, generated work and settings stay in your browser.

Write an illustrated [storybook](apps/storybooks/en.html), compare clues in
[Casebook](apps/casebook/en.html), practise a three-turn conversation in
[Field Trip](apps/field-trip/en.html), or rebuild a broadcast by ear in
[Airwaves](apps/airwaves/en.html). [Listen & Read](https://app.typebook.fun/apps/listen-and-read)
includes 24 original, three-part stories. Open just the hints or the full text,
answer four questions, and replay the evidence before revisiting missed items.
Choose **New practice** to select a book excerpt, paste English text or write
a story with AI. Local gap fills need no model. The two optional AI modes
show the destination before sending the excerpt or topic. Review the exercise
and save it to **My passages** to practise it separately.
The [source guide](apps/README.md) links every package and explains how to edit and verify it.

## Activity packages

Choose a package from the [study catalog](catalogs/skills.json), open an
activity and try an example. Once installed, 35 activities include examples
that open without a model request. The four game design activities provide
creation guides. To make a new exercise,
choose a topic and level, or supply your own material.

| Package | Command | Try it |
| --- | --- | --- |
| [English coach](skills/english-coach/SKILL.md) | `/english` | Explore tenses on a timeline, learn hotel phrases, correct a request, unpack a sentence or try a quiz |
| [Spoiler-free reading](skills/novel-companion/SKILL.md) | `/novel` | Follow a clue, unpack one sentence and test an inference against the lines you have read |
| [Speaking practice](skills/roleplay-studio/SKILL.md) | `/roleplay` | Arrange a replacement bike before a ferry leaves, ask a follow-up question and confirm the plan |
| [Error repair](skills/error-repair/SKILL.md) | `/repair` | Spot a recurring mistake, contrast two forms and try a new sentence |
| [Listening for detail](skills/listening-lab/SKILL.md) | `/listening` | Distinguish similar sounds, hear a changed departure time and practise reading a number back |
| [Typing studio](skills/typing-coach/SKILL.md) | `/typing` | Type a bakery story, practise three recurring words or play out a dialogue |
| [Creative studio](skills/creative-studio/SKILL.md) | `/create` | Read a storybook, present a science lesson, edit a diagram or save drafts in a reading journal |
| [Web game development](skills/develop-web-game/SKILL.md) | `/game` | Design and refine games using TypeBook players. Play existing games in the app library. |
| [App studio](skills/app-studio/SKILL.md) | `/app` | Track a habit, order at a café, solve the beacon puzzle or design your own app |

Each package pairs a `SKILL.md` guide with a `skill.json` file for the
controls and exercises. The host renders the activities and provides speech
and game controls. The selected package supplies instructions for the current turn.
Use the optional history control when a task depends on previous messages.

See [example checks and authoring notes](docs/prompts.md) for what to
test before publishing.

## Layout

```text
manifest.json                Lightweight v2 discovery index with hashed references
catalogs/files.json          On-demand complete file inventory and SHA-256
provenance.json              Source commit, export scope and exclusions
catalogs/                    Book, dictionary, article, skill and model metadata
profiles/default.json        Suggested smaller frontend bundle
books/                       Chapter text and covers
collections/demo-anthology/  Original demo articles
articles/starter/            Existing additional starter articles
dictionaries/                Complete official dictionary JSON
skills/                      Package guides, activity controls and localized offline examples
apps/                        App templates, HTML, editable JSON and local images
catalogs/apps.json           Featured apps, language editions and source checksums
live2d/models/               Model directories and their dependencies
paradee/, onnx-runtime/      Existing browser speech assets
tools/verify.py              Offline integrity and dependency checks
tools/import_hf_readers.py   Pinned, license-checked short-reader importer
tools/import_gutenberg_readers.py  Offline full-book importer with pinned sources
tools/gutenberg_readers.json  96 reviewed editions, titles and chapter inventories
tools/gutenberg_classics.json  60 general readers with multilingual introductions
tools/hf_readers.json        Curated reading list and upstream checksums
tools/book_titles.json       English, Chinese and Japanese book display titles
tools/story_anthology.py     Shared-body anthology and reversible old/new ID mapping
catalogs/standalone-readers.json  Preserved short-reader records, not public listings
tools/rebuild_skills.py      Validate and index activity packages
tools/featured_apps.py       Render and check localized web apps
tools/app_package.py         Package the source, initial data and media of a featured app
tools/skill_examples.py      Check exercise content, grading and offline interactions
tests/                       Offline importer, app and skill regression tests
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
python3 tools/rebuild_skills.py --check
python3 tools/rebuild_metadata.py --check
python3 tools/verify.py
python3 -m unittest discover -s tests -v
```

The validator checks every recorded file's size and SHA-256, dictionary entry
counts, anthology/archive mappings, per-story credits, chapter references,
activity packages, published app sources, offline examples, model dependencies and
the default profile. Application integration needs a separate test.

## Children's Live2D study partners

TypeBook’s original characters are 米栗 (a fox mail carrier), 星芽 (a
storybook librarian) and 豆丁 (a frog nature observer). In [Study companion](https://app.typebook.fun/companion),
open Settings → Learning partners to choose a character for a new chat. They
support subtle idle breathing, blinking, and short preset mouth
animations, not synchronized speech. The companion stage has two optional gestures per character: wave and offer
a letter, point and lift a book page, or raise a magnifier and hold out a hand.
The magnifier and its grip now turn together at the frog’s elbow, without stretching.
Each gesture uses its own Cubism parameter, plays once only on request and returns
to idle; with reduced motion the same control shows a still pose instead.
Two additional facial performances per character use the paired
`TypeBookExpression` and `TypeBookExpressionStill` groups. All three smile
with their eyes, and each has a second expression (a wink, a thoughtful pause,
or a moment of discovery). Their original watercolor textures are unchanged.
The head meshes now have 625 vertices each, with secondary movement at the
ears, hair and sprout. Existing hand actions retain their slots.
A normal TypeBook reload upgrades previously
imported copies of the official characters without reimporting them. These optional profiles do not replace Lafei or change existing choices.

## Site themes

The [appearance settings](https://app.typebook.fun/profile#appearance) use
`manifest.catalogs.themes`. Each row gives a stable ID, three localized names,
light and dark preview colors, and a body path with its byte length and SHA-256.
The default profile contains the catalog and [Inkwell](themes/paper.json).
Load the other bodies only on selection. Existing `paper`, `clean` and `sage`
preferences keep their corresponding IDs.

Each v1 file contains eight six-digit sRGB colors per mode. Themes cannot
supply CSS rules, markup, scripts, fonts or remote URLs. Text, secondary text
and both action colors must have at least 4.5∶1 contrast on the page,
panel and hover background. To add a palette, follow the Inkwell format,
add its slug to `tools/site_themes.py`, run `python3 tools/rebuild_metadata.py --write`
and run the verification commands above. Keep personal overrides in the app.

## Recommended distribution

The full resource set is approximately 415 MiB. Live2D files account for about
211 MiB. The suggested default profile is about 128 MiB. It includes the
browser runtimes, books, dictionaries, study packages, demo and starter
texts, and Lafei (`live2d:7`). Original Gutenberg HTML and RDF audit sources are retained in the full
repository but excluded from the default practice bundle. Other models can be loaded on demand. The three original children’s study partners are not default models.
[Arch-chan](live2d/models/arch-chan/SOURCE.md), a CC0 character by RavioliMavioli, is also available on demand with four paired motions.

TypeBook's resource import dialog follows this public repository's `main` by
default, with a pinned commit as a fallback, and verifies downloaded catalogs and
text payloads. A published commit URL provides a reproducible snapshot. The
default profile defines a smaller distribution for bundled installations.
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
