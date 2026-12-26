# English classics for general readers

The 60 books in this collection add 1,438 reading sections and 4,503,579 words
to the [reading library](../catalogs/books.json). All chapters are in English.
The localized titles and introductions help readers choose a book.

Try *The Canterville Ghost* for a seven-chapter comedy, the second story in
*The Four Million* for “The Gift of the Magi”, or *The Time Machine* for a
novella with a separate epilogue. The longer novels include *Pride and Prejudice*,
*Jane Eyre* and *Great Expectations*.

## Choosing a book

Every entry carries `source.import_id = gutenberg-english-classics-v1`, a
`genre`, `title_i18n` and `description_i18n` in English, Simplified Chinese
and Japanese, a word count, section list, and `practice.content_notes`.
Read the catalog first and fetch only the chapter a reader opens. The source
audit files are excluded from the default bundle.

The three `practice.reading_level` values express relative difficulty within
this collection. Short sections, direct dialogue and clear plots favour
`accessible`. Longer sentences, changing viewpoints and historical vocabulary
tend toward `intermediate` or `advanced`. This is an editorial guide. None of the
books has been rewritten for a specific CEFR level or certified for children.
Several portray abuse, violence, suicide, racism or colonial stereotypes.
Read the content notes before selecting material for a younger audience.

## Sources and publication

The editions come from the [Project Gutenberg mirror](https://www.gutenberg.org/MIRRORS.ALL)
at gutenberg.pglaf.org. Each catalog record links to the human-readable book
page. Each book directory contains the full source HTML, the
[official machine-readable RDF metadata](https://www.gutenberg.org/ebooks/offline_catalogs.html),
an attribution and full license transcription in `LICENSE.md`, and extraction
diagnostics in `source.json`. The files are pinned by SHA-256. The importer
checks the edition number in both files, author and death year, English language,
absence of a listed translator, and the RDF declaration of public domain in the USA.
All principal authors in this selection died in 1950 or earlier. Check local
law before distribution. The US declaration does not establish worldwide rights.
See [the source terms](https://www.gutenberg.org/policy/permission.html) and
[the repository rights notes](RIGHTS.md). Covers use new SVG lettering and line
art. No source illustrations or publisher cover art are included in the reading view.

Reading text preserves the narrative and source spelling. Section boundaries
follow stories, letters, chapters and literary frames. Opening and closing material
that belongs to the narrative is retained, including the opening letters in
*Frankenstein*, the fireside introduction in *The Turn of the Screw* and both
framing notes in *Dracula*. Tables of contents, image captions, advertisements,
printer imprints and some prefatory material are omitted. Numbered asides in
*Three Men in a Boat*, *Northanger Abbey* and *A Princess of Mars* can be read
in the original HTML. See the selection file for each boundary and exception.
These are extractions of specific digital editions, without a separate page-by-page
comparison to first printings.

## Offline reproduction

The existing 96 [youth readers](english-original-readers.md) and these 60 books
have independent selections. The importer rebuilds both and preserves all other
public records and archived story IDs.

```sh
python3 tools/import_gutenberg_readers.py --check
python3 tools/verify.py
python3 -m unittest discover -s tests -v
```

For a reviewed addition, edit [the classics selection](../tools/gutenberg_classics.json).
Verify the source, headings, opening, ending, omissions, content notes and localized
metadata. Supply the two pinned files as `<number>.html` and `<number>.rdf` in a
local cache and run the importer with `--source-cache <directory> --write`.
Files absent from the cache are read from the repository. Both paths require exact
checksums. The importer does not fetch material or execute downloaded HTML.
Rebuild the reading list and update the regression counts when extending the selection.

## Accessible · 14 books

| Title | 中文标题 | 日本語タイトル | Genre | Sections | Words |
| --- | --- | --- | --- | ---: | ---: |
| [The Canterville Ghost](../books/pg-14522-the-canterville-ghost/source.json) | 坎特维尔的幽灵 | カンタヴィルの幽霊 | gothic | 7 | 11,294 |
| [Lady Susan](../books/pg-946-lady-susan/source.json) | 苏珊夫人 | レディ・スーザン | romance | 42 | 23,044 |
| [Strange Case of Dr. Jekyll and Mr. Hyde](../books/pg-43-strange-case-of-dr-jekyll-and-mr-hyde/source.json) | 化身博士 | ジキル博士とハイド氏 | gothic | 10 | 25,573 |
| [Rose o’ the River](../books/pg-1033-rose-o-the-river/source.json) | 河畔的罗丝 | 川辺のローズ | romance | 15 | 27,369 |
| [The Time Machine](../books/pg-35-the-time-machine/source.json) | 时间机器 | タイム・マシン | science-fiction | 17 | 32,378 |
| [The Thirty-Nine Steps](../books/pg-558-the-thirty-nine-steps/source.json) | 三十九级台阶 | 三十九階段 | adventure | 10 | 40,780 |
| [The Sign of the Four](../books/pg-2097-the-sign-of-the-four/source.json) | 四签名 | 四つの署名 | mystery | 12 | 43,002 |
| [The Invisible Man](../books/pg-5230-the-invisible-man/source.json) | 隐形人 | 透明人間 | science-fiction | 29 | 48,339 |
| [The Four Million](../books/pg-2776-the-four-million/source.json) | 四百万 | 四百万 | story-collection | 25 | 51,826 |
| [The Prisoner of Zenda](../books/pg-95-the-prisoner-of-zenda/source.json) | 曾达的囚徒 | ゼンダ城の虜 | adventure | 22 | 53,569 |
| [The Hound of the Baskervilles](../books/pg-2852-the-hound-of-the-baskervilles/source.json) | 巴斯克维尔的猎犬 | バスカヴィル家の犬 | mystery | 15 | 59,114 |
| [Three Men in a Boat](../books/pg-308-three-men-in-a-boat/source.json) | 三人同舟 | ボートの三人男 | adventure | 19 | 66,258 |
| [The Lost World](../books/pg-139-the-lost-world/source.json) | 失落的世界 | 失われた世界 | adventure | 17 | 75,602 |
| [The Adventures of Sherlock Holmes](../books/pg-1661-the-adventures-of-sherlock-holmes/source.json) | 福尔摩斯探案集 | シャーロック・ホームズの冒険 | mystery | 12 | 104,424 |

## Intermediate · 29 books

| Title | 中文标题 | 日本語タイトル | Genre | Sections | Words |
| --- | --- | --- | --- | ---: | ---: |
| [Daisy Miller](../books/pg-208-daisy-miller/source.json) | 黛西·米勒 | デイジー・ミラー | romance | 2 | 21,298 |
| [Carmilla](../books/pg-10007-carmilla/source.json) | 卡米拉 | カーミラ | gothic | 17 | 27,903 |
| [The Battle of Life](../books/pg-676-the-battle-of-life/source.json) | 人生的战斗 | 人生の戦い | romance | 3 | 29,447 |
| [A House of Pomegranates](../books/pg-873-a-house-of-pomegranates/source.json) | 石榴之家 | ざくろの家 | story-collection | 4 | 33,090 |
| [Ethan Frome](../books/pg-4517-ethan-frome/source.json) | 伊坦·弗洛美 | イーサン・フロム | society | 10 | 34,708 |
| [The Country of the Pointed Firs](../books/pg-367-the-country-of-the-pointed-firs/source.json) | 尖枞树之乡 | とがったモミの木の国 | society | 21 | 41,970 |
| [The Red Badge of Courage](../books/pg-73-the-red-badge-of-courage/source.json) | 红色英勇勋章 | 赤い武功章 | adventure | 24 | 46,028 |
| [The Great Gatsby](../books/pg-64317-the-great-gatsby/source.json) | 了不起的盖茨比 | グレート・ギャツビー | society | 9 | 48,071 |
| [Old Indian Days](../books/pg-339-old-indian-days/source.json) | 达科他往事 | ダコタの昔語り | story-collection | 15 | 48,121 |
| [Herland](../books/pg-32-herland/source.json) | 她乡 | フェミニジア | science-fiction | 12 | 52,152 |
| [The Garden Party and Other Stories](../books/pg-1429-the-garden-party-and-other-stories/source.json) | 花园茶会及其他故事 | 園遊会とその他の短編 | story-collection | 15 | 57,089 |
| [The Valley of Fear](../books/pg-3289-the-valley-of-fear/source.json) | 恐怖谷 | 恐怖の谷 | mystery | 15 | 57,517 |
| [The Man Who Was Thursday](../books/pg-1695-the-man-who-was-thursday/source.json) | 星期四的男人 | 木曜の男 | mystery | 16 | 57,905 |
| [The War of the Worlds](../books/pg-36-the-war-of-the-worlds/source.json) | 世界大战 | 宇宙戦争 | science-fiction | 27 | 59,882 |
| [Flappers and Philosophers](../books/pg-4368-flappers-and-philosophers/source.json) | 新潮女郎与哲学家 | フラッパーと哲学者 | story-collection | 8 | 60,512 |
| [Beasts and Super-Beasts](../books/pg-269-beasts-and-super-beasts/source.json) | 野兽与超级野兽 | けものと超けもの | story-collection | 36 | 61,673 |
| [The Awakening and Selected Short Stories](../books/pg-160-the-awakening-and-selected-short-stories/source.json) | 觉醒及短篇小说选 | 目覚めと短編集 | society | 47 | 63,950 |
| [A Princess of Mars](../books/pg-62-a-princess-of-mars/source.json) | 火星公主 | 火星のプリンセス | science-fiction | 29 | 67,081 |
| [Agnes Grey](../books/pg-767-agnes-grey/source.json) | 艾格妮丝·格雷 | アグネス・グレイ | society | 25 | 67,711 |
| [Cranford](../books/pg-394-cranford/source.json) | 克兰福德 | クランフォード | society | 16 | 70,487 |
| [Silas Marner](../books/pg-550-silas-marner/source.json) | 织工马南 | サイラス・マーナー | society | 22 | 70,897 |
| [Frankenstein](../books/pg-84-frankenstein/source.json) | 弗兰肯斯坦 | フランケンシュタイン | gothic | 28 | 74,975 |
| [Northanger Abbey](../books/pg-121-northanger-abbey/source.json) | 诺桑觉寺 | ノーサンガー・アビー | romance | 31 | 76,923 |
| [The Innocence of Father Brown](../books/pg-204-the-innocence-of-father-brown/source.json) | 布朗神父的天真 | ブラウン神父の童心 | mystery | 12 | 78,855 |
| [Persuasion](../books/pg-105-persuasion/source.json) | 劝导 | 説得 | romance | 24 | 83,281 |
| [Sense and Sensibility](../books/pg-161-sense-and-sensibility/source.json) | 理智与情感 | 分別と多感 | romance | 50 | 118,751 |
| [Pride and Prejudice](../books/pg-1342-pride-and-prejudice/source.json) | 傲慢与偏见 | 高慢と偏見 | romance | 61 | 121,669 |
| [Emma](../books/pg-158-emma/source.json) | 爱玛 | エマ | romance | 55 | 157,437 |
| [Dracula](../books/pg-345-dracula/source.json) | 德古拉 | 吸血鬼ドラキュラ | gothic | 29 | 160,354 |

## Advanced · 17 books

| Title | 中文标题 | 日本語タイトル | Genre | Sections | Words |
| --- | --- | --- | --- | ---: | ---: |
| [The Secret Sharer](../books/pg-220-the-secret-sharer/source.json) | 秘密分享者 | 秘密の共有者 | adventure | 2 | 16,535 |
| [The Lifted Veil](../books/pg-2165-the-lifted-veil/source.json) | 揭开的面纱 | とばりの彼方 | gothic | 2 | 17,576 |
| [Heart of Darkness](../books/pg-219-heart-of-darkness/source.json) | 黑暗之心 | 闇の奥 | adventure | 3 | 37,907 |
| [The Turn of the Screw](../books/pg-209-the-turn-of-the-screw/source.json) | 螺丝在拧紧 | ねじの回転 | gothic | 25 | 42,239 |
| [Dubliners](../books/pg-2814-dubliners/source.json) | 都柏林人 | ダブリンの市民 | story-collection | 15 | 67,520 |
| [The Picture of Dorian Gray](../books/pg-174-the-picture-of-dorian-gray/source.json) | 道林·格雷的画像 | ドリアン・グレイの肖像 | gothic | 21 | 78,928 |
| [The Secret Agent](../books/pg-974-the-secret-agent/source.json) | 秘密特工 | 密偵 | mystery | 13 | 90,228 |
| [The Age of Innocence](../books/pg-541-the-age-of-innocence/source.json) | 纯真年代 | エイジ・オブ・イノセンス | society | 34 | 101,246 |
| [Wuthering Heights](../books/pg-768-wuthering-heights/source.json) | 呼啸山庄 | 嵐が丘 | gothic | 34 | 115,940 |
| [A Tale of Two Cities](../books/pg-98-a-tale-of-two-cities/source.json) | 双城记 | 二都物語 | society | 45 | 135,636 |
| [Mosses from an Old Manse](../books/pg-512-mosses-from-an-old-manse/source.json) | 古宅青苔 | 古い牧師館の苔 | story-collection | 26 | 156,822 |
| [Oliver Twist](../books/pg-730-oliver-twist/source.json) | 雾都孤儿 | オリヴァー・ツイスト | society | 53 | 157,175 |
| [Mansfield Park](../books/pg-141-mansfield-park/source.json) | 曼斯菲尔德庄园 | マンスフィールド・パーク | romance | 48 | 159,610 |
| [The Tenant of Wildfell Hall](../books/pg-969-the-tenant-of-wildfell-hall/source.json) | 荒野庄园的房客 | ワイルドフェル・ホールの住人 | society | 53 | 164,490 |
| [North and South](../books/pg-4276-north-and-south/source.json) | 南方与北方 | 北と南 | society | 52 | 180,779 |
| [Jane Eyre](../books/pg-1260-jane-eyre/source.json) | 简·爱 | ジェイン・エア | romance | 38 | 184,303 |
| [Great Expectations](../books/pg-1400-great-expectations/source.json) | 远大前程 | 大いなる遺産 | society | 59 | 184,336 |
