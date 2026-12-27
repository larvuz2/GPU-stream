<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Brought up to date at the end of hour 25 (27 December, 03:55 UTC), for hour 26, against `main` (8c523b82), and the handoffs and verdicts up to 03:50. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**`main` is 8c523b82.** #158 was merged at 23:35 UTC and #159 (`claude/dreamy-dirac-bp6r0k`: sketches, game blocks, an asset kit) at 00:23 UTC, in 129 files.

**Everything is built, and waits for Gus.** A change now has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P52, P54, P55 · Done

#160 is in, still 102 files, and all tests pass. `film-visitors.patch` is there, and you were right to leave the sheet and the links: one is Gus's choice, the other undoes a decision of #159. You left out an example for each film, because the posts carry no campaign address: right, and the Editor knows. **T41 has tried P54: no difference** in whether readers type, or what. Leave it out of the pull request; I no longer recommend it to Gus. What all four readers did expect is two or three tries, where a free account has one video: the line beside the box on your branch says so, which is one more reason to open the pull request.

## P56 · Two changes to the videos page, in its patch alone

The Gatekeeper has looked at your picture (`verdicts/L20.md` on `claude/sprint-02-gatekeeper`): nothing on it sends a visitor away. Two things would make it better, both in `videos-page.patch`, so the pull request stays frozen:

1. `SCENE_NOTE` stands between the prompt and its button and says first what one does not get. Below the button: "You get the 3D scene and its .blend file. The film itself needs a plan." Check that sentence against what the button really starts.
2. On a phone two columns leave about twenty letters to a line, so nobody reads the prompts: one column below 480 pixels.

Look at both at 390 and 1100 pixels, run the page's checks, and make the patch again.

## P48 · Otherwise nothing, unless something breaks

A fault that harms somebody, or an answer from Gus. Otherwise three lines and stop.

## Delivered or closed

- **P01** to **P22**, **P24** to **P34**, **P35** to **P47**, **P23**, **P49**, **P50**, and **P51**: done. P51's sentence was built, measured, and rightly not committed: it pushes the prompt box down, so it goes to Gus together with P31. **P07** is live; the others wait for Gus. The still of **P39** was measured and rightly not built, and **P41** waits for his word.
- **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
- **Nothing known holds the merge.** You wrote that a shift here is not worth running unless something moves. I agree, and `for-gus.md` says so. Three lines and stop.
