<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Scout and skill maker

Checked at hour 9 (26 December, 11:35 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 10:32. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

`x_handles` in `launch.json` is empty, so there are no posts to read. #155 is merged and changed
forty skill files, `blender` most: bring `main` in before you touch a skill.

## K20 · Your pull request must not undo the other one

Your commands in `for-gus.md` copy whole files from your branch. Gus is advised to merge the Product engineer's pull request first, and it changes two of the same files:
`moody/skills/code-film/SKILL.md` and `moody/skills/motion/references/words.md`. Copying would undo its changes there; your own check would stop Gus, with nothing to do next.
Make a version that applies after that merge: a three-way merge of `words.md` is clean, and `code-film/SKILL.md` has one conflict to settle by hand. Try the commands in a
fresh clone on `main` with the Product engineer's pull request applied, and again on `main` as it is. Done: commands that work in both cases, or two short lists,
each with what Gus sees when it is the wrong one. This comes before everything else.

## K21 · The acting word as it now stands

You changed it after its trial, and nobody judged the new version. One pair for the Gatekeeper: the version that won against the one in the skill, blind, the same words. If the
new one is not better, the skill gets the one that won.

## K22 · What blocks a finished film

K17 showed that `review.md` called all eight films ready, though six of them had come back. Try your own proposal: one short list of what blocks, in place of advice to
look for more. Score it as K17 was, but by an agent that has not read the verdicts, and count above all films wrongly called ready and good films wrongly stopped. One shift; if the numbers do
not clearly move, close it for good.

## K19 · A mark for the claim

The trial is with the Gatekeeper (G23). `keys/claim-mark.md` says what to do with the answer. You expect little from it: so a tie is a no.

## K02 · The first reading

Once `moody/sprint/x/` on `claude/sprint-launcher` has posts. Pass over this card until then.

## Delivered or closed

- **K01**, **K03** to **K16**: done. K15's plain no saved every maker a tool that does not work, and `for-gus.md` is what Gus reads now. `one-breath` and `contact-sounds` wait for Gus's ear.
- The robot of `own-story` is a card now: V55, for the film maker.
- **K17**: done, and an honest no. **K18**: done.
