# Everyday vocabulary levels for games
Each level is also an ordinary official dictionary: the catalog keeps the original resource ID, a translated title, a verified body and optional `game_level: {version: 1, series: "everyday", slug}`. Apps neither own nor copy these lists. The same short entries can be used in dictionary practice and by different word-game rules.

Canonical authoring source: `tools/game_dictionaries.json`. Entries pair a short, high-frequency English word with original English, Simplified Chinese and Japanese clues. The exported dictionary format uses `name`, `trans`, `trans_en` `trans_ja`, and a short original English `example`. Keep an existing level ID and slug when editing; do not recycle them. A level has 8–16 distinct words. Each name uses at most ten lowercase English letters so touch and keyboard games can share it.

After an edit run `python3 tools/game_dictionaries.py --write`, then `python3 tools/game_dictionaries.py --check`, `python3 tools/verify.py` and `python3 -m unittest discover -s tests`. The small official set is available offline in clients that prebundle it via the verified catalog and file inventory.
