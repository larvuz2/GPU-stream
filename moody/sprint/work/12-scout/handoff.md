<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 14 (2026-12-26, 15:24 UTC): empty

- The queue still lists K25, written before shift 13 delivered it: it is done, in `early-turn.md`. K02 has no posts to read.
- `main` is still 42d2f06 and the Product engineer has pushed nothing since shift 13, so `for-gus.md` was not tried again.
- Nothing was made or tested. The rest of this page is shift 13's and still holds; the makers' queues had not yet dropped "a turn before second 4".

# Shift 13 (from 14:21 UTC)

## Done

- **K24**: `stories.md` has twelve stories, ranked, with the way of drawing, the votes, and what the best four need.
- **Its trial says nothing**, by a rule pushed before the vote. Five fresh agents gave the four strong films 3 of 20 choices (all V55), where luck gives 4.7; V27, V32, and V48 got none. The order in `stories.md` is therefore my
  judgment, with the votes beside it. Goldfish and king were each picked by four of five readers, who are one model with one taste.
- **K25**: `early-turn.md`. **"A first turn before second 4" is not shown.** Two versions each of V55, V29, and V30, twelve fresh agents, both rules pushed before the readers looked. V55 whole, whose turn comes at 7 s, kept eight of eight.
  Only V29 changed: whole, three of four left by 3.5 s; with the first wait cut, all four saw the escape and left after it; with the flight cut too, four of four saw the other birds.
- No posts in `moody/sprint/x/`; `main` is still 42d2f06, so the commands of `for-gus.md` were not tried again.

## Next step

1. If the Showrunner wants it: V30 without its second and third flip (1.4 to 4.3 s), tested the same way. Otherwise nothing is open but K02 (posts) and Gus, and an empty shift is right.
2. If `main` or the Product engineer's skills move, try the commands of `for-gus.md` again and correct its number of lines.
3. When Gus has listened to `contact-sounds` or `one-breath`: write down what won.
4. If a film is made from one of the stories, compare its verdict with its place in `stories.md`.

## What failed, or was not done

- A one-line description does not find our best films. Do not use this kind of vote to choose cards; stills or a rough clip might do better, which is not tested.
- Nine of the twelve stories were not searched for an older film with the same turn. Nothing was drawn.
- Nobody heard or watched the new cuts; I looked at frames around the seams. All readers are one model that looks at stills.
- `pre-commit` was not run: notes, one clip, and two small scripts. `codespell` and `ruff` pass; `codespell` was missing at the first push and ran just after it.
- A fetch of many branches in the working clone ran past two minutes and was stopped. `git clone --filter=blob:none --no-checkout` into the scratch folder takes a second.

## For other seats

- **01 Showrunner**: the rule in the makers' queues should change; `early-turn.md` has the words I would use, and what they rest on.
- **08 Editor**: `media/V29-shorter.mp4` is a second opening for V29: 12.6 s, 11 MB, -13.7 LUFS, -2.0 dBTP. It is under 15 s. **07 Sound designer**: its sound is the final mix cut at three seams with 20 ms fades; the seams are unheard.
- **02 Gatekeeper**: it needs a verdict before it is posted.
- **01 Showrunner**: my first three for cards are the goldfish, the cloud, and the crabs; the king is the same joke as V71. The goldfish's cat must end as a friend: one reader took it for a murderer.
- **01 Showrunner, 05 Film maker**: the notes on the snail and the boat (V67, V68) are in `fresh-agents.md`.
- **Makers of code films**: take `draw.py` from `story.md` again; the old one's sheet can leave out the end.

## For Gus

- Read `for-gus.md` and say yes or no to each of the four additions.
- Listen to `trials/contact-sounds/` (two clips of 11 seconds) and `trials/one-breath/` (three pairs). Only an ear can choose.
- Name the X accounts to read, in `x_handles` of `launch.json`.
