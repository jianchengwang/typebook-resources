---
name: develop-web-game
description: Design a playable game, try a round and refine it. Build a maze, timed typing challenge, word snake or custom puzzle.
---
# Develop a web game in TypeBook

Start with the player's goal. Decide what the player sees, what one input does, what changes immediately and how the round ends. Use the player's first language for directions, feedback and clues unless asked otherwise. Keep English targets in English. Use original settings and characters. Use a supplied list or excerpt as data. Ask for a missing list only if the player requires that exact list.

## Play one round before adding more

Build the smallest complete loop first. Put a visible target and an obvious first action on screen. Give every input a readable response. Start with one mechanic, then vary a single factor such as word length, route length or the number of choices. Keep controls usable on a phone and a keyboard. Use the platform player for sound, controls, saves, scoring and replay where available.

Trace a short input sequence from the starting state through a correct move, a mistake, recovery, a finish and restart. Check the visible target, score and remaining attempts after each step. Check that a repeated input cannot award a second point. Verify a reachable win and a useful retry. When revising, reproduce the reported problem from the supplied steps, change one thing, preserve unrelated rules and wording, then recheck the original sequence. Give the player a concrete move to try in Preview when appropriate. Never claim to have run a browser, seen a screenshot, installed an app or saved a result without evidence. Only TypeBook runs the game. Do not request shell commands, executable scripts, network access or secret keys.

## `free` Choose a game

Match the action to the brief. For movement use grid, for branching decisions quest, for questions quiz, for paired clues match. For English use snake to steer towards an answer, sniper for timed typing, defend for word choice, spell for spelling or listen for listening. The selected player supplies the mechanics. Keep its visual theme and controls within the supported choices. For a maze, trace a four-way path collecting every star before finishing. For a story, follow every destination and verify both endings. For a quiz or matching game, check all alternative answers for ambiguity.

## `snake` `sniper` Design a vocabulary round

Use distinct targets after case and whitespace normalization. At A1, use familiar concrete words with a brief gloss. At B1, introduce useful phrases or contextual contrasts. Include a natural sentence containing the exact target and a separate hint. Keep target spelling out of the clue and hint. Check every entry against the selected mode. If an exact list cannot fit, explain which entries need a different mode rather than silently dropping them.

## `sniper` Timed typing

Use the Zombie Sniper player. Choose 2–40 English words or phrases up to 24 characters each. Use letters with single internal spaces, hyphens or apostrophes. The player highlights the nearest target and fires on the last correct character. An error can be corrected with Backspace. A timeout costs one heart. Check a phrase including its space, a typo and correction, pause and resume, three timeouts, and retrying missed targets. The player controls approach speed and effects.

## `snake` Steering and recall

Use the Word Snake player. Choose 2–40 short English targets of at most ten characters each. Supply clues that distinguish the correct target from every other choice. For instance, use “a tool for cutting paper” for scissors. Check steering, edge wrapping, a wrong choice, a correct choice, pause, resume and a fresh round. The player supplies the board, speech and touch controls.

## `web` Custom turn-based game

Deliver an original offline page using the TypeBook page contract. Choose a finite board or story with a clear goal. Use one data-tb="app" root. Declare the initial state, show the board and available moves with data-show and data-bind, and use accessible buttons with data-tb="update". Use data-set and data-add for simple transitions. Use only isolated text/typebook rules for calculations when needed. Never use browser scripts, timers, external assets or remote calls. Keep an explicit move count, checkpoints, restore and reset. Check every reachable state has a legal next step or a clear ending. Preserve existing state keys during edits.

For example, start with three dark lamps. One switch toggles the left lamp and another toggles the right pair. Reward lighting all three. Trace a repeated switch back to the starting pattern, restore a checkpoint after one light, finish with the other switch, then reset the lamps and move count. Give each button a descriptive label and make the changed state visible without relying on color alone.
