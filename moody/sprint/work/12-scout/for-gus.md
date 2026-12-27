<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: four additions to what Moody knows

Each was made with and without the addition and shown to the Gatekeeper without saying which was which. The Gatekeeper is an agent, judges
stills, and cannot watch at full speed. A yes from you puts them in Moody.

**1. Shader clips: fast things flow, and smoke loops without a fade.** Today a fast flight flickers, its bars jumping from place to place. With this they stretch
as in a camera. Smoke or ink that repeats keeps its color where today it pales before it starts again. *Trial: clearly better in the
tunnel, slightly for flying balls, modestly for the ink loop.* Left is today, right is with it; `trials/fast-motion/` has it moving.

![Two frames of a neon tunnel](gus/shaders.jpg)

**2. Blender: a clip where little moves is ready sooner.** The still part is drawn once and only what moves is drawn again. In the trial that took about a
sixth of the time, and about a third when an agent that had never seen it made a clip with it. *Trial: no difference a viewer would see*, which is the point. It is for a still camera only, on a full render; a new, simpler
script came out of the trial, tested on small scenes and never on a graphics card.

![The same frame made both ways](gus/blender.jpg)

**3. Code films: a story of the person's own, drawn upright.** Today Moody says these films are wide only and offers to crop them. With this it draws a phone-shaped
film with a character that acts. *Trial: about two to one better, for the face you see while it waits.* It is one film of each kind, and the agent without the
page also found out how to draw upright.

![Five moments of the robot at a red light](gus/code-film.jpg)

**4. Videos of words: a word that does what it means.** "Shrinks" shrinks, "half" splits, "fall" falls, where today every word slams in and stays. *Trial: clearly better in both pairs, two and three to one.* It hid nothing, since anyone sees
which version acts. The limits the Gatekeeper asked for are in. A word that splits now breaks between two letters, since it could not be read before; the Gatekeeper then preferred that newer version by about four to one. `gus/acting-word.mp4` has it moving, with sound. Two small rules come along, for told stories: what the ending needs is in the picture from the start, and a count or a comparison is drawn, such as last year's height left on the door (better in three pairs of three, from three to two up to four to one).

![Three words that act](gus/acting-word.jpg)

**Tried by agents that had never seen them, all four additions**: nine agents got only the skills and a request, and made ten clips. All nine found the right page by themselves. Seven clips are good, two are fair, and one failed: smoke that looked like rock. A later agent's smoke is smoke.
The paper boat and the snail below are the best. What confused them is repaired. `fresh-agents.md` has it all.

![Ten moments of a paper boat stuck in a gutter at night](trials/fresh-agents/c1.jpg)

![Ten moments of a clay snail that wants a strawberry](trials/fresh-agents/c2.jpg)

**Not known**: whether a person using Moody gets better films from them. Nobody has tried them in the live product.

## To make one pull request of the four

These commands were run in a fresh clone of today's `main` (8c523b82, 27 December, 01:30 UTC), up to the commit, and pushed nowhere. #156, #159, and #160 are in that `main`: no conflict, for the four together or for each one alone. The page on clips where
little moves was also run on a model made with #159's new asset kit, in Blender 5.3.1: it matches whole frames to under 1 of 255, also when only the model's own name is given.

```sh
git clone --filter=blob:none https://github.com/larvuz2/gpu-stream moody-four && cd moody-four
git switch -c moody-four-recipes origin/main
git diff --binary origin/main...origin/claude/sprint-12-scout -- moody/skills moody/control | git apply --3way --index
git diff --cached --stat | tail -1
git commit -m "Moody skills: fast motion and loops, a quicker still-camera clip, a vertical story of your own, and words that act"
git push -u origin moody-four-recipes
```

*You should see* "16 files changed, 759 insertions(+), 12 deletions(-)" after the fourth line. If the third line says "with conflicts", `main` has moved: stop, and this seat brings the branch up to date.

The third and fourth lines were run again at 18:25 UTC on `main` f6434bf5, which has #161 and #162: still no conflict, and the same 16 files. The tests below were not.

**To take only some**, put these in place of `moody/skills moody/control` in the third line, for each one you want:

1. `moody/skills/shaders moody/control/test_shaders.py`
2. `moody/skills/blender moody/control/test_blender_moving_parts.py`
3. `moody/skills/code-film`
4. `moody/skills/motion moody/control/test_api.py`

All of `moody/control` ran on that clone with the four together, a shader compiler and graphics libraries installed: 3973 passed, none skipped, none failed.
The tests of #159's own Blender tools were not run.
