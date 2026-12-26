# Study skill packages

[The study catalog](../catalogs/skills.json) lists nine installable packages.
Each record identifies a command, a revision, an activity count and two files.
Check each file's relative path, byte length and SHA-256 before loading it.

- `skills/<id>/SKILL.md` describes the teaching workflow, how to adjust the
  level, when to ask for missing material and how to check the result.
- `skills/<id>/skill.json` defines localized controls, selectable activities
  and optional examples. When present, `demo_i18n` holds an object for each
  of `en`, `zh-CN` and `ja`. The object's `type` matches the activity's `output`.
  Open it directly with the matching widget or artifact renderer.

Once installed, 35 of the 39 activities can open an example without a model or
network request. The host supplies the controls, grading, game engine and
speech. Listening needs an available voice. Generating new content or sending
an optional follow-up to a model is a separate action.

## Check the examples

Try each exercise in each language. Use the controls in the host app with
the network disabled after installation. Instructions, clues and feedback
follow the player's language. For English practice, keep the target expressions
in English.

| Package | Try this | Pass condition |
| --- | --- | --- |
| `/english` | Open the hotel cards and corrections. Compare “two night” with “two nights”. Rebuild the request from the sentence chunks. | The four-question quiz distinguishes leaving bags from picking them up. Enter `nights`, arrange “Could I leave my bags here until three?” and choose “I'll pick them up at three.” Check each explanation. |
| `/english` | Open the verb timeline. Predict the verb for an action in progress, move to “Right now”, then choose the river. Listen and type the sentence. | See “Right now, I am taking a photo by the river.” Replace `I` with `Mia` before revealing “Right now, Mia is taking a photo by the river.” Changing place alone preserves the verb. |
| `/novel` | Read the ferry scene one line at a time. Separate the evidence from your prediction, then unpack the final sentence. | The three pieces of evidence support a limited inference. The reader cannot tell who marked the timetable or why. The chunks reconstruct the original sentence exactly. |
| `/roleplay` | Listen to the bicycle shop worker and try your own reply before revealing a model. Move the slider to the proposed time. | The next task uses the new time. Ask for clarification, negotiate a solution and identify a useful reply in a different situation. |
| `/repair` | Compare the questions and statements, then try the three new exercises. | The corrected examples preserve the meaning. The retry combines a choice, a missing word and a sentence to put in order. |
| `/listening` | Listen before showing the transcript. Identify the new departure time, platform and seat. | The answers are 9:50, platform 13 and seat 16. The platform comes first. Switching announcements hides the previous transcript and explanation. |
| `/typing` | Type the bakery story, focus drill and dialogue. | The title stays outside the typing area. The three bodies contain 60, 51 and 62 English words. The drill revisits `bake`, `wait` and `share`. Dialogue turns start on separate lines. |
| `/create` | Turn the storybook pages, present the puddle slides and swap the names on the umbrella whiteboard. | Follow Mia's paper boat from launch to rescue in five pages. Translations appear only in Chinese and Japanese editions. The slides distinguish observation from prediction. The board opens on its own and shows who lends to whom. |
| `/create` | On the umbrella page, offer a pen, then ask to borrow it. | The first choice explains the mistake. The retry succeeds. Both verbs are available as game cards. Listen, type and save target the selected English sentence. The question and image controls prepare editable prompts for confirmation. |
| `/create` | In the reading journal, write a prediction, check off reading and keep a draft. Edit it and restore the draft. | The earlier version, checkmark, counter and quiz answer return. Install in the app library and reopen to resume. |
| `/game` | Design a game. Find playable games in the official app library. | Check the win route, recover from a mistake and restart. |
| `/app` | Set a goal in Seven small steps. Check each day and review your week. | The last check unlocks a reflection. Restore a draft to try a different plan. |
| `/app` | Listen to the café server. Choose a reply and type it. | Each of three choices has feedback. Order a different drink at the end. |
| `/app` | On the café order slip, replace iced tea with hot milk. Listen and type it. Try polishing a separate draft and illustrating the current order. | Editing works without a model. The optional requests show the instruction and exactly one field for confirmation. Accepting text updates the practice line. Accepting art displays it in the app. Cancelling keeps the previous values. |
| `/app` | In Beacon Bay, try the left pair and set a checkpoint. Try a different choice, restore, then flip all and the right pair. | The count returns to one on restore and all three lamps light in three moves. |
| `/app` | Open the space hunt. Plan a route for the rocket before moving. | The station is the finish. Collect all four stars first. From the start, take the top star, bottom-left star, bottom star and right star in that order for a 25-move route. |
| `/app` | Help the moon whale twice, once from each viewpoint. | The tower and glass-bottom boat give different clues for three flashes. Choose the western reply, gold, gold, blue, to reunite the family. A wrong count and a wrong reply give distinct hints for the next attempt. |
| `/app` | Try the shadow theater quiz and the solar system matching game. | Moving the paper star toward the lamp enlarges its shadow. Moving the lamp left shifts the shadow right. Each of four space objects fits just one clue. |
| `/app` | Use the eight garden words in defense, spelling and listening. | The clue “You rest your head on it” points to `pillow`. The spelling hint gives `p` and six letters. Clues never name the answer. Check the audio without displaying the answer first. |

When reviewing a new lesson, check that only one quiz option fits, every
hint leaves the learner a decision, and feedback names the useful difference.
For listening, remove sound-alike pairs such as `sea` and `see`. For an A1 English
request, prefer a concrete choice. At B1, ask for a reason or test the same
idea in a new situation. If the learner wants feedback on work they have
not supplied, request a short sample before correcting it.

## Design a game

Use `/game` to design and playtest a game. The TypeBook edition
uses hosted players and sandboxed page controls. The guide asks the model
to trace transitions. The player can try the preview and request revisions.
Local browser automation stays in the developer test suite.

Use `/app` to build an app or choose a game format. Custom game selects the
mechanic. For example, “Help a rover collect rocks and get home” calls for a
grid, while “Investigate a missing museum exhibit” invites a choice of clues.
Adapt difficulty through routes, decisions and evidence. Use language levels
only when practising a language.

Each built-in game example is a `game` object with a `title`, `theme` and `mode`. The host
plays the game from data alone. Supply no scripts, remote assets or markup.

| Activity | Example mode and content | Before publishing |
| --- | --- | --- |
| `free` | `grid` with `goal` and `board` | Walk from `S` to every `*` and finally `G` with four-way movement. Check any promised move count. |
| `quest` | `quest` with `goal` and `scenes` | Trace each choice from the first scene. Check that all destinations exist, both endings are possible and no branch traps the player. |
| `quiz` | `quiz` with `questions` | Give each item one exact answer and a short reason. Use 3, 5 or 8 questions. |
| `match` | `match` with `pairs` | Use 3, 4 or 6 distinct pairs. Read each label against the entire opposite column. |
| `sniper` | Timed typing with `words` | Use at most 24 characters per target. Try Backspace, a timeout and a retry. |
| `snake` | Steering with `words` | Use at most ten characters per target. Check for ambiguous clues. |
| `defend`, `spell`, `listen` | Corresponding mode with `words` | Use 5, 8 or 12 words. Check that the same set works for each task without revealing the answer. |

The `build`, `cafe` and `web` activities use self-contained `html` objects with
one `data-tb="app"` root. Edit the [public HTML sources](../apps/README.md)
and rebuild the package to update all examples. The same storage controls
work in the `notebook` activity. Saving a page to materials retains its source.
Install an app in the app library for local progress across sessions.

## Author a timeline

The `explore` activity returns a title and a list of `blocks`. A `slider`
groups each time with its full verb forms and explanation. A `tabs` control
changes the location independently. In later text, `{time}` reads the chosen
label and `{time.verb}` reads the selected option's `verb` field. Give all
options in one control the same fields and distinct labels.

Use `example` for a complete English sentence that can be spoken and typed.
For a listening task, add `"listenFirst":true` to its `example` block. A reader
can play the audio and reveal the transcript independently. Keep the answer
out of the visible question, label and hint. The host starts no audio on load.
Use `text` for a short explanation and `reveal` for a transfer task with a
hidden answer. A `columns` block can group two or three of these leaves.
Keep the task usable on a narrow screen. Check each combination for sense
and grammar. The photo exercise tests three times, three places and two
subjects in each language. The promise supplies a reason to use `will`.

Keep the compact JSON within 12,000 characters. Count children toward the
16-block limit. Use up to four controls with two to eight options each.
Run `python3 -m unittest discover -s tests -p 'test_skills.py'` to check
bindings, content and the package inventory.

## Working with applications

The learner selects one activity for the next turn. Treat a brief topic as material for that activity. Include earlier turns only on request. Application source, example content and learner data have separate lifetimes. See the [web app guide](../apps/README.md) for the creation and revision loop.

## Including guidance for a single activity

Use second-level Markdown headings to separate activities inside an official
guide. Put one or more activity IDs in backticks at the start of the heading.
For example, ``## `deck` Slides`` belongs to slide creation. A heading like
``## `build` `cafe` Model help`` shares instructions between two activities.
Use IDs from the package's `skill.json`. Include at least one section for
each activity. Write a heading on its own line, outside code examples.

The introduction and sections with plain headings apply to the whole package.
The companion selects sections for the current activity before adding the
output requirements. Keep output-specific rules and examples in those
sections. For example, a whiteboard request should receive the layout checks
without any HTML sample or slide instructions.

## Publish checks

Increment the revision of each changed package. Keep `skill.json` within
100,000 bytes and its guide within 12,000 bytes. Run the checks from the
repository root. A clean rebuild has nine skill packages with 105 localized
examples across three languages.

```sh
python3 tools/rebuild_skills.py --write
python3 tools/rebuild_skills.py --check
python3 tools/featured_apps.py
python3 tools/verify.py
python3 -m unittest discover -s tests -v
```
