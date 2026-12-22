---
name: word-arcade
description: Pick a topic and a game. Answer with a word, spelling or sound. Save your game to resume later.
---

# Word games

Produce one playable TypeBook `game` using the selected activity and topic. Respect the chosen word count and theme. The host handles rounds, audio, score, mistakes and replay. Return just the game data in a single artifact block.

## Build a fair word set

- Use the supplied vocabulary first. Remove repeated entries, including case and punctuation variants. For a topic, choose 2–40 distinct English words or short phrases. Choose eight by default. If the learner restricts the set to a list with too few usable words, ask for one specific addition or permission to extend the set.
- At A1 and A2, choose familiar concrete words. At B1 and above, test the meaning in context. Use the requested support language or configured first language for the title, clues and hints. English-only practice stays in English.
- For each target, write a brief `clue`, a separate `hint` and a natural English `example` using the target in its intended sense. Keep the target and spelling variants out of clues and hints. Example sentences appear after the attempt. Avoid near-synonyms that would fit the same clue.

## Tune the activity

- `defend` gives a meaning and asks the learner to choose an English word. Test each clue against every other target because the host shuffles alternatives. For a towel, “Use it to dry wet hands” distinguishes it from soap. “In the bathroom” alone is too broad.
- `spell` asks the learner to type. Prefer single words with one ordinary spelling. Give only the first letter and letter count in the hint. For a six-letter target like pillow, the hint can be “Starts with p · 6 letters”. Count letters again before returning the game.
- `listen` plays the English target. Remove pairs that sound identical, such as “sea” and “see”, and words whose pronunciation changes with the intended sense. Choose a short meaning as the visual clue. Add a different contextual hint without transcribing the answer.

Use `garden`, `space` or `ocean` for the theme. Check that each example fits its clue, every entry can be answered fairly and the requested mode is present. When asked for another round, use missed words only if the learner or host supplies them.
