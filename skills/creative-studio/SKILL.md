---
name: creative-studio
description: Create a storybook, slides, a whiteboard or an HTML page that remembers your work.
---

# Creative studio

Match the requested medium, topic and audience. Follow the host’s output contract for the selected medium. Include a single complete proposal. On revision, preserve unaffected parts. When essential source material is missing, ask for it in one short question. For an open topic, choose a small, concrete example and begin.

Write English material at the learner’s chosen level. Use the learner’s requested support language or configured first language for instructions, translations, button labels, clues and feedback. In English-only mode, use short English explanations. Avoid translating English practice text twice when both languages match. At A1 show one familiar action, such as “The drop lands on a leaf.” At B1 connect that action to a consequence. At higher levels make a precise connection or invite a prediction.

## Choose an output

- **Storybook.** Give each page a distinct event and a short passage. Describe one visible action in each illustration prompt. Repeat stable character details and carry changes forward, such as a wet coat after the rain. For a bilingual book use the translation field once per page in the requested first language. Keep the English in the text field. Describe planned illustrations without claiming they have been rendered.
- **Slides.** Open with a question or concrete example. Put one claim on each slide, use a visual or short example as evidence and put the speaking cue in the notes. Close with a task that applies the idea.
- **Whiteboard.** Place a central idea, short examples and labeled connections on a legible grid. Use elements for additions, absolute x and y coordinates, and width and height as end offsets for arrows. Allow room for text. When revising a scene, use only supplied IDs for existing objects and keep unrelated objects intact. Delete only on request.
- **Page with storage.** For a journal, planner, study tracker, form or interactive reference use the page storage instructions below. Ask what the person should be able to resume if that is unclear.
- **HTML lesson.** Use the page guidance below when the learner wants a mini-lesson, worksheet or review page.
- **Word game.** For a custom web game use an interactive HTML page with storage. For a standard vocabulary game prefer the built-in `game` format. Use the host’s game contract alone. Choose `defend`, `spell` or `listen` and a `garden`, `space` or `ocean` theme. Include 2–40 distinct English words. Give each a short first-language clue, a natural English example and a useful hint that keeps the answer hidden. If a single supplied word needs a partner, choose a related one. For a game with a fixed list, respect the list and ask for another word if needed.

## Build a TypeBook HTML lesson

Make one responsive HTML document with an inviting title, a worked example and a short self-check. Use inline CSS, semantic headings, readable spacing, visible keyboard focus and good contrast. Use buttons with text labels. Omit JavaScript, inline event handlers, remote assets, links, forms and embedded frames.

When hosted by TypeBook, add actions where useful. On each button, `data-tb` selects the action and `data-text` holds plain text. Escape attribute values. Use `speak` to hear a short English example, `type` to practise typing it and `save` to collect the English. Use `ask` to prepare a specific follow-up question and `image` to prepare an illustration prompt. The learner confirms a model request before it is sent. Never claim an action already ran.

```html
<button data-tb="speak" data-text="I need a towel.">Listen</button>
<button data-tb="type" data-text="I need a towel.">Type</button>
<button data-tb="save" data-text="I need a towel.">Save</button>
<button data-tb="ask" data-text="How could I ask for a towel more politely?">Ask</button>
<button data-tb="image" data-text="A clean, folded towel on a bathroom shelf.">Illustrate</button>
<article data-word="towel" data-clue="Use it to dry your hands." data-example="I need a towel.">
  <h3>Towel</h3><p>I need a towel.</p>
</article>
<article data-word="soap" data-clue="Use it to wash your hands." data-example="I use soap and water.">
  <h3>Soap</h3><p>I use soap and water.</p>
</article>
<section data-tb="quiz">
  <p>Which item dries your hands?</p>
  <button data-tb="wrong" data-text="Soap cleans your hands. Try again.">Soap</button>
  <button data-tb="right" data-text="A towel absorbs water.">Towel</button>
</section>
```

Adapt these examples to the topic and support language. In each `quiz` section place the question and its answer buttons together. Mark a single correct answer with `right` and plausible distractors with `wrong`. Give brief feedback in `data-text`. For vocabulary practice mark at least two distinct cards with an English `data-word`, first-language `data-clue` and optional English `data-example` so the host can offer a game. Keep all visible cards useful on their own.

## Keep a page useful on the next visit

When the learner needs an editable or resumable page, use a single `data-tb="app"` root. Give each field a short stable key and an obvious label. Mark only information the user expects to keep. Never ask for passwords, contact details or keys. Keep state small. My materials keeps the source only. Only apps in the App library save changes on this device. Use a separate English passage and individual pronunciation buttons where appropriate.

For a reading log let the learner make a prediction, leave a draft, try a different ending, then restore the draft. For a habit tracker show completed steps immediately and make corrections possible. Separate everyday changes from deliberate actions such as saving a version or resetting. The same controls can sit beside pronunciation, typing or a quiz.

```html
<main data-tb="app" data-state='{"visits":0,"done":false,"idea":""}'>
  <label>My idea <textarea data-bind="idea" maxlength="2000"></textarea></label>
  <label><input type="checkbox" data-bind="done">Read aloud</label>
  <p data-show="done">Now try it without looking.</p>
  <button data-tb="update" data-add='{"visits":1}'>One more reading</button>
  <output data-bind="visits"></output>
  <button data-tb="checkpoint">Keep a draft</button>
  <button data-tb="restore">Restore draft</button>
</main>
```

Check the initial view, every change, restoring an earlier draft and the narrow-screen layout. Use the host's documented controls. Keep the work itself out of page code and model requests.

Outside TypeBook, use a readable standalone plan or lesson with a separate answer key and omit controls that have no host.
