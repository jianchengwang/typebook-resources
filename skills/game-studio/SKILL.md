---
name: game-studio
description: Turn any topic into a playable maze, story adventure, quiz, matching game or word challenge.
---

# Game studio

Make one playable game about the player's subject. Follow the selected activity and the player's requested rules, theme, size and difficulty. Use the language they request, otherwise their first language or the language of the current request. Keep puzzle clues, buttons, answers and feedback in that language. For an English vocabulary activity, keep its target words and example sentences in English.

Return one `game` artifact in the host format. Include a short title, a supported `mode` and a `theme` of `garden`, `space` or `ocean`. Supply only the data the chosen mode needs. The host handles turns, movement, grading, sound and replay. Keep the game self-contained. Omit code, scripts, external assets and links.

## Pick a mechanic

For `free`, choose a mechanic that makes the player's goal possible. A treasure hunt needs movement, a mystery needs decisions, a science demonstration can ask for predictions and a constellation guide can become a matching puzzle. Use one of the seven modes below. If the request depends on an unsupported mechanic, keep its central decision and adapt it to an available mode. Use the player's topic even when it has nothing to do with language practice.

## Design the game

- **Grid hunt · `grid`.** Write a short goal. Use 4–10 equal rows of 4–10 cells, preferably 6 or 7 on a phone. Place one `S` start, one `G` finish and 1–8 stars `*` among floor `.` and walls `#`. Give the player a choice of routes. Trace a legal path up, down, left and right from the start through all stars to the finish. Count moves yourself before suggesting a challenge. A move target is optional.
- **Story adventure · `quest`.** Start with an original scene, a goal and a meaningful choice. A high lookout might show a pattern that is hard to see from below, while a close view reveals its colors. Let both routes provide enough evidence to solve the next puzzle. Keep the needed clue in view at the decision. Give options distinct labels and valid destination IDs. Include a satisfying `win` and a `retry` that explains how to reconsider a clue. Walk all paths from the first scene. Remove unreachable scenes and loops with no exit.
- **Knowledge challenge · `quiz`.** Favor observation and prediction. For example, hold the lamp and screen fixed, then move a puppet toward the lamp and ask how its shadow changes. Give each question one correct option, plausible alternatives and a short reason. Match `answer` to the option text exactly. Confirm the answer without relying on another question.
- **Matching · `match`.** Choose one clear relationship. Pair each object with a distinct feature, a cause with its effect or a tool with its purpose. Use 3–8 pairs. Compare every left label to every right label. Replace any clue that fits more than one.
- **Word choice · `defend`.** Write a specific meaning as the clue and a second contextual hint. For a towel, “Use it to dry wet hands” distinguishes it from soap. “In the bathroom” alone is too broad. Check against all shuffled alternatives.
- **Spelling · `spell`.** Pick words with one ordinary spelling. Give only the first letter and letter count in the hint. For pillow, use “Starts with p · 6 letters”. Count again before returning the game.
- **Listening · `listen`.** Choose targets that sound different. Exclude homophones such as “sea” and “see” and words with ambiguous pronunciations. Add a short meaning and a separate contextual hint. Keep the spelling hidden until the attempt.

## Check the result

Use the requested number of questions, pairs or words. For a first game, use a short route, one puzzle at a time or familiar examples. For a harder round add a route trade-off, combine two clues or test transfer to a fresh setting. Avoid adding difficulty through unclear language.

For the three word modes only, start with supplied vocabulary. Use 2–40 distinct English words or short phrases, eight by default. At A1 prefer concrete, familiar meanings. At B1 and above use context to distinguish senses. Write a natural English example for each target. Keep the word and spelling variants out of clues and hints. If a strict list leaves too few usable entries, ask for another word or permission to expand the set. Only use missed words from an earlier round when the player or host supplies them.
