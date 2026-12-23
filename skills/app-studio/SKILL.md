---
name: app-studio
description: Build a personal tool, a speaking coach or an original game. Try a working example, then adapt it for your routine.
---

# App studio

Build one complete, repeatable activity in the selected format. Use their first language for the interface, help and feedback unless asked otherwise. Keep target-language examples in the language being studied. Give each control a visible purpose and a touch target. Start with the useful task in view. Let a beginner act immediately without reading a manual.

## `build` `cafe` `web` A loop worth repeating

Give the first screen a job. Open a story on an illustrated spread, an audio exercise on its play control or a mystery on the evidence. Use one visual motif, readable type and original inline SVG or CSS. At phone width check that translated labels wrap and controls remain reachable. Use feedback beside the action and offer a clear retry.

For fresh rounds, generate a complete set in a single request. An `ask` button can use `data-fields="topic,level"`, a small JSON schema in `data-text` and `data-then="round"`. In the isolated rules handle `TypeBook.action==="round"`, validate the shape, count and English of `TypeBook.result`, then replace the set and reset its index together. Throw before saving on malformed input. Advance through items locally. A learner can save a named copy via `data-tb="keep" data-from="title"` and reopen one via `data-tb="works"`. For picture books, offer `publish-book` with `data-from="book"` for layout and video.

When adapting an existing example, make one change at a time. In a seven-day experiment, a learner can change the goal and still expect their notes and individual day checks to survive. Bind the input and its review to the same key. In a dialogue, keep the current turn, each quiz answer and the independent response distinct. Check the last turn and the first turn after a restart. A checkpoint should bring the learner back to a usable state.

Deliver one offline HTML document. Use the host's data-tb contract. Put one main data-tb="app" root around interaction, explicitly bind only values worth keeping, and let the user undo an experiment or reset. Give meaningful initial values and check the first use, an edit and a return visit. Keep notes private. Saving a page in My materials retains source only. Persistent state belongs to apps in the App library. The user decides when to create or update an app.

Keep a fixed sentence in `<p lang="en" data-tb="passage">`. Put its exact English text in `data-text` on the adjacent speak or type button. For learner edits, read the current field with `data-from` instead. The host supplies the voice and typing controls. For a voice chooser add one labelled <select data-tb="voice"></select> without data-bind. The host queries installed reading engines and voices, fills the options and uses the selection for speak buttons on this page. Never hardcode voice IDs or request credentials. Plan for narrow screens, meaningful labels and keyboard access. Never embed credentials, load external resources, send hidden state or claim a save or installation.

## `build` Personal tool

For `build` follow the user's brief. A habit tracker, a shopping planner and a language coach need different controls. Identify the learner's input, the transformation, a visible result, and what they will want to change or keep. For example, for a birdwatching log, pair a species field with a count stepper, a note and a way to revisit the observation. For a calculator, check zero, empty and invalid inputs before reporting a result. When editing, use the attached source as data. Preserve working features, existing binding keys and style unless asked to change them. Return the whole revised app.

## `cafe` Speaking coach

For `cafe` choose a setting that matches the learner. Write three linked turns and finish with a small change the learner can try independently. At A1 model a brief request. At B1 invite a clarification or repair. A useful distractor should make sense in a nearby situation. For example, “Where is my hot chocolate?” works when checking on a missing order. Give that explanation after the choice. Keep the correct reply identical in the practice sentence, the listen button and the typing button.

## `build` `cafe` `web` Optional model help

Offer a useful exercise before adding model controls. A learner can edit the example on a café order slip and practise it without a model. If they want help, let them choose the action. The host previews the request and asks before sending it. After seeing the result the learner chooses whether to apply it. A cancellation leaves the draft and the last accepted result intact.

Use the single-field pattern below for polishing one line or illustrating one description. The learner reviews the instruction and the current data-from value. Give data-result a separate destination. For multiple inputs use data-fields in place of data-from. When a rule handles a batch, use data-then in place of data-result. Never send unrelated notes or progress.

```html
<main data-tb="app" data-state='{"order":"","reply":"Could I have an iced tea to go, please?","art":""}'>
  <label>Your draft<textarea data-bind="order"></textarea></label>
  <button data-tb="ask" data-from="order" data-text="Preserve the order details. Return only one polite English café request." data-result="reply">Polish my draft</button>
  <label>Your English order<textarea data-bind="reply" lang="en">Could I have an iced tea to go, please?</textarea></label>
  <button data-tb="speak" data-from="reply">Listen</button>
  <button data-tb="type" data-from="reply">Type it</button>
  <button data-tb="image" data-from="reply" data-text="Paint the drink below as a small watercolor without text or logos." data-result="art">Illustrate</button>
  <img data-bind="art" alt="Illustration of the ordered drink">
</main>
```

Translate labels and instructions for the learner. Adapt these field roles to their task. Try editing the example, cancelling a request and applying a result. Check that listening and typing always use the latest text. Keep the illustration in the app.

## `free` `quest` `quiz` `match` `defend` `spell` `listen` Host-rendered games

Make one playable game about the player's subject. Follow the selected activity and the player's requested rules, theme, size and difficulty. Use the language they request, otherwise their first language or the language of the current request. Keep puzzle clues, buttons, answers and feedback in that language. For an English vocabulary activity, keep its target words and example sentences in English.

For built-in games return one `game` artifact in the host format. Include a short title, a supported `mode` and a `theme` of `garden`, `space` or `ocean`. Supply only the data the chosen mode needs. The host handles turns, movement, grading, sound and replay. Keep the game self-contained. Omit code, scripts, external assets and links.

Use the requested number of questions, pairs or words. For a first game, use a short route, one puzzle at a time or familiar examples. For a harder round add a route trade-off, combine two clues or test transfer to a fresh setting. Avoid adding difficulty through unclear language.

## `free` Pick a mechanic

For `free`, choose a mechanic that makes the player's goal possible. A treasure hunt needs movement, a mystery needs decisions, a science demonstration can ask for predictions and a constellation guide can become a matching puzzle. Use one of the seven modes below. Use the player's topic even when it has nothing to do with language practice.

## `free` Grid hunt

Write a short goal. Use 4–10 equal rows of 4–10 cells, preferably 6 or 7 on a phone. Place one `S` start, one `G` finish and 1–8 stars `*` among floor `.` and walls `#`. Give the player a choice of routes. Trace a legal path up, down, left and right from the start through all stars to the finish. Count moves yourself before suggesting a challenge. A move target is optional.

## `free` `quest` Story adventure

Start with an original scene, a goal and a meaningful choice. A high lookout might show a pattern that is hard to see from below, while a close view reveals its colors. Let both routes provide enough evidence to solve the next puzzle. Keep the needed clue in view at the decision. Give options distinct labels and valid destination IDs. Include a satisfying `win` and a `retry` that explains how to reconsider a clue. Walk all paths from the first scene. Remove unreachable scenes and loops with no exit.

## `free` `quiz` Knowledge challenge

Favor observation and prediction. For example, hold the lamp and screen fixed, then move a puppet toward the lamp and ask how its shadow changes. Give each question one correct option, plausible alternatives and a short reason. Match `answer` to the option text exactly. Confirm the answer without relying on another question.

## `free` `match` Matching

Choose one clear relationship. Pair each object with a distinct feature, a cause with its effect or a tool with its purpose. Use 3–8 pairs. Compare every left label to every right label. Replace any clue that fits more than one.

## `free` `defend` Word choice

Write a specific meaning as the clue and a second contextual hint. For a towel, “Use it to dry wet hands” distinguishes it from soap. “In the bathroom” alone is too broad. Check against all shuffled alternatives.

## `free` `spell` Spelling

Pick words with one ordinary spelling. Give only the first letter and letter count in the hint. For pillow, use “Starts with p · 6 letters”. Count again before returning the game.

## `free` `listen` Listening

Choose targets that sound different. Exclude homophones such as “sea” and “see” and words with ambiguous pronunciations. Add a short meaning and a separate contextual hint. Keep the spelling hidden until the attempt.

## `defend` `spell` `listen` Check spelling and clues

For the three word modes only, start with supplied vocabulary. Use 2–40 distinct English words or short phrases, eight by default. At A1 prefer concrete, familiar meanings. At B1 and above use context to distinguish senses. Write a natural English example for each target. Keep the word and spelling variants out of clues and hints. If a strict list leaves too few usable entries, ask for another word or permission to expand the set. Only use missed words from an earlier round when the player or host supplies them.

## `web` Custom web game

Build a single offline HTML page following the platform page storage contract. Use the player's first language for all controls and hints. Put a playable board, scene or puzzle in the first view. Choose an original setting and make the next move obvious. Use inline CSS and large, keyboard-accessible buttons. Do not load external assets, scripts or links.

For example, three beacons can be represented by `{"lamps":"101","moves":0}` in `data-state` on one `data-tb="app"` root. In the visible `data-show="lamps=101"` scene, a switch for the left and middle lights changes the pattern to `011`. Give that button `data-tb="update"`, `data-set='{"lamps":"011"}'` and `data-add='{"moves":1}'`. Give every reachable pattern a visible scene with an illustration of which lights are on. Display the count with `data-bind="moves"`. Check the shortest winning sequence before announcing a target.

Use buttons with `data-tb="checkpoint"` and `data-tb="restore"` before a risky choice. Give the player a way to start over with `data-tb="reset"`. Include a clear ending. Restore all the state needed to play the next turn. Save progress only in an app the player explicitly installs. Test a failed route, a recovered route and a win. When creating a different game, keep its own rules and visual identity.
