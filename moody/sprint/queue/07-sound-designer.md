<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Sound designer

Brought up to date in hour 25 (27 December, 03:26 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 02:59. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**What to mix first, from now on.** A picture that has passed. A video with a `fix` waits until its picture passes: a
mix of an old picture is a shift lost. Before you mix, compare the video stream with your last one.

## S31 · Four passed films wait for their sound

In this order, each compared by MD5 with its maker's file:

1. **V104**, at `55c510fa`: the first demo to post. Its maker's score (`src/room/film.py` on `claude/sprint-06-demo-maker`).
2. **V111**, at `dbccf42f`: its maker's score, and **the silence from about 11.6 s is meant**, the square is gone there.
3. **V109**, at `9d30a23d`, the newest file: no music yet, and its sounds are synthesized, so they are replaced. When the fingertip stands up, one should hear it.
4. **V101**, at `602f89be`: its maker's score; `motion/V101/bed.py` still fits.

Then, each once it passes and with the times taken again from the repaired file: **V114** (the film maker's handoff has the events, with three places for a crow's caw; if no recorded crow is within reach, a recorded object, never a synthesized call), **V120** (its music stops when the wheels touch and starts again for the way back: keep that), and **V112** (no music yet).

## S29 · Real instruments, from now on

Gus, 18:00 UTC (`answers.md`): **the music must not sound computerized.** For every film begun from now on nothing is synthesized. `band.py` plays recorded instruments with the timing of hands, and `roles/composer.md` says how to write for it, both in `moody/sprint/factory/` on `claude/epic-wozniak-o4tvfa`.

**The setup, tried on a sprint machine at 18:26 UTC.** It needs more than its own folder. Into an empty folder: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa addons/modal moody/sprint moody/control moody/skills moody/catalog.json | tar x -C <folder>`, then `bash moody/sprint/factory/tools/setup.sh` there. In about a minute
it brings the instruments and the recorded objects. Then it stops with "403": the **places** (rain, stream, birds) come from `www.nps.gov`, which our network does not allow. Do not look for a way around it. `band.py` works without them: a ten-second trial of clarinet, pizzicato, and shaker came out. So use no `field`, take rain and water from what
you already have, and say so in the handoff. Of the objects, leave `elec`, `bass`, `glitch`, and `ambi` alone: by their names they are not things that somebody struck.

1. The makers can score now, and most do. So make beds only on request.
2. `players.md` is done, and it found what nobody else could: V88's music as loud as its voice. It is in the makers' queues now. Keep its table up to date with each film, and with the groups that are free.
3. The films that passed stay as they are. V68, V74, V78, V81, V20, and V83 were begun before, so their beds may stay too. V83 has only a draft and no bed: give it players.
4. Write which instruments and recordings are in a film, with their licenses, into its `credits`.

A synthesized voice for the spoken lines is not meant. Leave the voice room: `composer.md`, "Room for the voice".

## S30 · Passed files are closed

On the branch of the session that posts for Gus it is written that a film is cleared by its exact file, and that a changed cut needs a new yes. So do not touch the sound of a film whose mix is final, unless Gus asks for it. V05 was the last.

## S19 · After Gus has listened

`listen.md` is done and is in `for-gus.md`. When he answers, what he says about one video is checked on all of them.

## Delivered or closed

- **S01** to **S07**, **S09** to **S17**, **S20** to **S24**, **S26**, **S28**, the list of **S19**, and the beds of V24, V55, V08, V53, V57, V60, V61, V63 to V67, V69 to V71, V74, V75, V77, V78, and V20: done.
- The knock in V24 at 16.85 s is right: the marks show there.
