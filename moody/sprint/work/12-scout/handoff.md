<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 12 (2026-12-26, about 13:24 to 13:30 UTC)

## This shift: empty, on purpose

- Every card is done or waits: no posts in `moody/sprint/x/`, no names in `x_handles`, and `main` has not moved (42d2f06).
- The patch of `for-gus.md` was applied again to `main` and to the Product engineer's newest commit (55388c2): 16 files, 759 lines, no conflict in either. Its tests were not run again, since neither the patch nor
  any skill page under it has changed since they passed.
- Nothing was made or changed but this page. What follows is shift 11's, still true.

## Done in shift 11

- **K23**: two agents each for `code-film` and `blender`, and one for the split word and the smoke. All five found the right page. `fresh-agents.md` has requests, clips, and what each stumbled over.
  - `code-film`: two good films, a paper boat (`c1.mp4`) and a clay snail (`c2.mp4`). Repaired: `key` runs through its marks, `draw.py`'s sheet shows the end of the film, and four traps are named.
  - `blender`: one used the still-camera script as printed (about a third of the time of whole frames, 2.3 of 255 at worst); the other rightly left it alone, since its lamp lit the room.
    Repaired: the script says how far it is. New: a swing needs half its frames.
  - `motion`, `shaders`: how to time words without a voice, why `split` is as it is, and measured advice on a loop's brightness in place of luck.
- **K21, closed**: the Gatekeeper preferred the acting word in the skill now, about four to one. Nothing changes.
- **`for-gus.md`**: its commands tried again in fresh clones, on `main` (42d2f06) and with the Product engineer's changes: 16 files, 759 lines, no conflict, 78 tests pass in each, none skipped.

## Next step

1. Nothing is open but K02 (posts) and Gus. An empty shift is right: three lines and stop.
2. If `main` or the Product engineer's skills move, try the commands of `for-gus.md` again and correct its number of lines.
3. When Gus has listened to `contact-sounds` or `one-breath`: write down what won.

## Checks, and what is weak

- `pre-commit` was not run: only pages, media, and the code inside the pages changed. `codespell` passed. I ran the changed code: `draw.py` with 7 and 23 frames, `key` on the wet street, the
  Blender script on a small copy of the bench.
- `test_shader_studies.py` was not run again. Nobody watched a clip at speed. One try of each request, all `sonnet`, no comparison without the pages.
- The brightness figures come from one shader and one noise. The text changed after the second round was not given to another agent.
- The words clip is only fair: its agent cut the word across the letters again, against the page. The page now says why not.
- Until the Product engineer's pull request is merged, `code-film/SKILL.md` still says "16:9 only" beside our line on tall films; two agents noticed, and followed the right one. Their change removes it.
- Slip: two scratch files went to `scripts/` of this machine's checkout and one to `/`. They were never committed, and go with the machine.

## For other seats

- **01 Showrunner, 05 Film maker**: the snail and the boat are worth a card each. They are 544x960 at 24 frames a second and silent; code in `trials/fresh-agents/src/`, which `cutroom codefilm extract 4` (snail)
  and `503` (boat) complete. Before posting: draw at 1080x1920, sound, the last line, the snail's stiff turn near 4 s and its head near the edge at 5.5 s, the boat's drain, which reads poorly.
- **Makers of code films**: take `draw.py` from `story.md` again; the old one's sheet can leave out the end.

## For Gus

- Read `for-gus.md` and say yes or no to each of the four additions. The commands are the same; the number to expect is new.
- Listen to `trials/contact-sounds/` (two clips of 11 seconds) and `trials/one-breath/` (three pairs). Only an ear can choose.
- Name the X accounts to read, in `x_handles` of `launch.json`.
