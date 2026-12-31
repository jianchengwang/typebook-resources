# 威威的 GPT 单词本 / Weiwei’s GPT Wordbook

**Author / 作者：Ceelog.** Original title: **威威的 GPT 单词本**.
[Original project and README](https://github.com/Ceelog/DictionaryByGPT4/tree/8c9b050b653108145a94a559c816e0e499ef1627) · [original JSON lines](https://github.com/Ceelog/DictionaryByGPT4/blob/8c9b050b653108145a94a559c816e0e499ef1627/gptwords.json).
Upstream edition: `8c9b050b653108145a94a559c816e0e499ef1627` (SHA-256 of the 17,077,970-byte JSONL file: `51bc73affec742690d9683f282f8944e7a191e94592ca9c7c2a317e5f92fb5d0`).

## License / 授权

Both the original dictionary and the **TypeBook adaptation** in `dictionaries/weiwei-gpt-wordbook.json` are distributed under **Creative Commons Attribution–ShareAlike 4.0 International (CC BY-SA 4.0)**. Redistribution and adaptations must comply with that license. [License](https://creativecommons.org/licenses/by-sa/4.0/) · [full license text distributed with this edition](licenses/DictionaryByGPT4-CC-BY-SA-4.0.txt) · [upstream license](https://github.com/Ceelog/DictionaryByGPT4/blob/8c9b050b653108145a94a559c816e0e499ef1627/LICENSE). These terms concern this dataset, not unrelated TypeBook content. Ceelog has not endorsed this adaptation.

## About this edition / 整理说明

- This is one optional English–Chinese reference dictionary. The entries were generated with GPT-4, **not** checked by professional lexicographers. Examples, explanations and etymologies can be inaccurate; vocabulary ranges from everyday terms to names, abbreviations and adult topics. It is not an age-graded children's dictionary or a new default game source.
- Converted the upstream UTF-8 NDJSON fields to TypeBook entries. The case-sensitive spelling is kept as `name`. The original Markdown explanations, usage examples, word parts, mnemonics and small stories remain in `notes_markdown`; not every entry has every section, and some original final sentences are incomplete.
- Deduplicated exact headwords, not lowercased search keys. `May/may`, `March/march`, `US/us` and `IT/it` remain separate. Identical notes are kept once; the nonempty `assistance` entry is retained and both distinct `blueprint` notes are separated by a horizontal rule.
- Compact translations in `trans` are short excerpts found in the original entries. 3,658 entries have a short sourced gloss. If no clear compact sense can be extracted, the field is empty instead of substituting an invented translation. Word games that require a clue can skip such entries. We did not add pronunciation, frequency ranks, exam levels or generated replacement definitions.
- The upstream contains 8,714 rows and 8,027 distinct exact spellings. 8,014 entries remain. Four server errors (`firefighter`, `sensor`, `ozone`, `zoom`), two empty-answer explanations (`Bahmad`, `gy`) and seven wrong-headword notes (`AluminumAl`, `PhosphorusP`, `Rusia`, `a.`, `behavious`, `hur`, `reservior`) were excluded. For the latter seven the actual headwords already occur separately. See `EXCLUDED` in [the converter](../tools/ceelog_wordbook.py). No claim of an exhaustive lexical review.
- Original data SHA-256 is checked before conversion. To reproduce from the pinned `gptwords.json` run `python3 tools/ceelog_wordbook.py /path/to/gptwords.json --check`; use `--write` only for an intentional resource update. The MP3, MDX, PDF and whole source archives are not redistributed.
