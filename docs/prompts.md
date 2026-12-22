# TypeBook learning skills

The [catalog](../catalogs/prompts.json) contains 21 skills in six groups.
Each task has a stable slug. The three core skills offer everyday conversation,
English-only practice and copy typing. All 18 other tasks are individually selectable.

| Group | What to practise |
| --- | --- |
| Conversation | Talk naturally, use only English, choose a role-play or rehearse a café order, directions, hotel check-in or interview. |
| Vocabulary | Recall words with delayed retries or learn collocations in context. |
| Reading and writing | Generate an English typing passage, read for evidence, paraphrase a claim, or revise an email. |
| Grammar | Repair a deliberate error, explain the change and retry in a new context. |
| Children’s stories | Write a complete manuscript or make one story decision at a time. |
| Image prompts | Illustrate a word, a scene, six prepositions, a four-panel sequence or one storybook page. |

The [activity packages](../catalogs/skills.json) have a separate catalog.
Each package groups several activities behind a slash command. Individual
learning skills do not add commands or install executable code.

## Read a skill

Use [Cafe Conversation](../prompts/learn-cafe-dialogue/SKILL.md) and its
[metadata](../prompts/learn-cafe-dialogue.json) as a working pair.

1. Resolve the manifest against a pinned resource commit. Verify the size and
   SHA-256 of `manifest.catalogs.prompts` before reading its entries.
2. For each selected `id`, fetch the JSON at `path` and the Markdown at
   `skill.path`. Paths are relative to the manifest and must equal
   `prompts/<id>.json` and `prompts/<id>/SKILL.md`. Check the JSON against
   the verified file inventory. Check the raw Markdown bytes against
   `skill.bytes` and `skill.sha256`. A missing or invalid file fails the import.
3. Read the UTF-8 Markdown with LF line endings. Its two-field YAML header
   gives the slug as `name` and the English `description`. Match both with
   the JSON metadata. A blank line separates the header and instructions.
   The body is the only English source. The files use a final newline.
4. For Chinese or Japanese instructions, use `prompt_i18n["zh-CN"]` or
   `prompt_i18n.ja` from JSON. For other languages use the English body.
   Use `title_i18n`, `description_i18n` and `selection_group_i18n` for
   display. The JSON `name` is the English display title.
5. Substitute `{{variable_name}}` once with the selected value or declared
   default. Substitutions are literal. All three languages have the same
   variables and occurrence counts. Never evaluate expressions in a value.

The catalog includes the metadata needed to browse without fetching all the
bodies. `selection_group` and `selection_tier` organize the picker. `tags`
and `cefr_levels` describe the task. `output_type` selects text or image
generation. `display_type` distinguishes a chat response from a reading passage.

## Language and interaction

Instruction language and learner support language are independent. A Japanese
interface can serve an English exercise with French hints. Respect an explicit
language choice first. For `feedback_language=auto`, use the configured first
language or the language of the learner’s request. Provide this context to the
selected model, including the image model where a translation is requested.
English-only practice and copy-typing text stay in English.

The four guided conversations understand `hint`, `feedback`, `pause`, `resume`
and `finish`. The learner makes each decision. Corrections are grounded in the
learner’s own words. When a host provides interactive tasks, a practice skill
can present one question at a time and wait for an attempt.

The manuscript skill returns text, a character sheet, numbered pages,
illustration prompts and a clean reading copy. Use individual page prompts
with an image model. Check spelling, translations and continuity before
sharing the images. For vocabulary cards, choose `word` or `letter-tiles`.
Tiles work best for a single short word.

## Preview and maintain

Render locally with Python 3. These commands do not contact a model.

```sh
python3 tools/rebuild_prompts.py --render learn-cafe-dialogue --locale ja --values '{"order":"an iced tea","level":"A2","feedback_language":"French"}'
python3 tools/rebuild_prompts.py --render image-vocabulary-card --values '{"word":"bell","label_layout":"letter-tiles"}'
```

Edit the Markdown body directly. Edit the two translated bodies, variables
and labels in its paired JSON. Keep the front matter description synchronized.
Use a JSON-style double-quoted YAML value for punctuation such as `: ` or `#`.
The guide must fit in 16 KiB. Run the following checks before publishing.

```sh
python3 tools/rebuild_prompts.py --write
python3 tools/rebuild_prompts.py --check
python3 tools/rebuild_skills.py --check
python3 tools/verify.py
python3 -m unittest discover -s tests -v
```

For an authorized retirement, remove the matching JSON and Markdown together
and pass `--remove-prompt <id>` to the write command. Core skills are protected.
The builder updates metadata, inventory, hashes and the default profile.
It leaves authored Markdown and translations intact.
