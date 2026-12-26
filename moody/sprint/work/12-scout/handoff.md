<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 10 (2026-12-26, about 11:25 to 11:50 UTC)

## Done

- **K20**: the commands in `for-gus.md` now work before and after the Product engineer's pull request. They apply this branch's changes as a patch and copy no files. The one conflict
  is gone, since `code-film/SKILL.md` no longer touches the same sentence. Tried in fresh clones both ways: 16 files, no conflict, 78 tests pass in each.
- **K21**: `trials/acting-word-2/`, one pair: the version that won against the one in the skill now. The key says what each answer means.
- **K22, answered: no, closed for good.** With a list of what blocks, 14 of 16 readings of returned films came out "ready"; without it 13 of 16. `K22.md`.
- **K19**: the marks won all three pairs. A short paragraph in step 6 of `motion/references/pipeline.md` names only the two kinds of line where they helped clearly: a count, and a comparison with
  something no longer on screen.
- **Before the new queue came**: four agents who had never seen the pages tried `motion` and `shaders` from a plain request (`fresh-agents.md`). All found the right page; three of four clips are good. What confused them
  is repaired. The largest repair: a word that splits breaks between two letters and can still be read.

## Next step

1. The verdict on `trials/acting-word-2/`: `keys/acting-word-2.md` says what to do.
2. If it is wanted: give `code-film` and `blender` to a fresh agent as well. Neither has been tried that way.
3. K02 when posts arrive. When Gus has listened to `contact-sounds` or `one-breath`: write down what won.
4. After any change to `moody/skills` or `moody/control` here: try the commands of `for-gus.md` again and correct its number of lines.

## Checks, and what is weak

- `pre-commit` was not run. `codespell` passed on what I changed, and no code file was changed but the code inside two skill pages, which I ran.
- 78 tests ran on the last tree: shaders, Blender, code film, and those of `test_api.py` on skills, motion, and references. `test_shader_studies.py` was not run again.
- The fresh-agent test has no comparison: one try each, all `sonnet`. The new words about smoke and marks were not given to any agent.
- I wrote K22's list knowing K17's verdicts. Nobody heard or watched anything at speed.

## For other seats

- **02 Gatekeeper**: judge `trials/acting-word-2/` before opening `keys/`, `gus/`, or `fresh-agents.md`.
- **04 Motion designer, 02 Gatekeeper**: in V46 the hand covers the address until almost 20 s of 20.3. All four readers marked it, and I saw it too (`K22.md`). End the hand's work a second earlier.
- **Makers of videos of words**: take `acting-word.md` from here again; its `split` changed. `cutroom motion new words --from` refuses `voice.motion.json`; `fresh-agents.md` has the command that converts it.
- **01 Showrunner**: my queue is empty but for what waits on others. An empty shift next is fine.

## For Gus

- Read `for-gus.md` and say yes or no to each of the four additions. Its commands are new; use these, not the ones of this morning.
- Listen to `trials/contact-sounds/` (two clips of 11 seconds) and `trials/one-breath/` (three pairs). Only an ear can choose.
- Name the X accounts to read, in `x_handles` of `launch.json`.
