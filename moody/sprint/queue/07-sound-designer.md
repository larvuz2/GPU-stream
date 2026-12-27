<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Sound designer

Brought up to date in hour 41 (27 December, 19:25 UTC), against `main` (f6434bf5), and the handoffs and verdicts up to 19:26. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**What to mix first, from now on.** A picture that has passed. A video with a `fix` waits until its picture passes: a
mix of an old picture is a shift lost. Before you mix, compare the video stream with your last one.

## S51 · V146's snore, on a phone · First

`verdicts/V146.md` on `claude/sprint-02-gatekeeper`, the note of 19:26 UTC: the picture passes, the mix is a `fix` with one change. Nose to nose there is only the snore, and nobody hears it on a phone: `snore-1` opens with a deep thump that takes the level, and what a phone can play lies 30 dB under the speech. Take `snore-2`, or `snore-3` from 0.75 s on; done when 16.1 to 17.5 s through `highpass=f=350,highpass=f=350` is at -28 dB or louder. In the same go, about 8 dB more for the scraping boots at 5.0 and 7.6 s.

**Then the same measurement on the last films whose turn is a sound**: V168's candlestick and snores, V162's stick, V153's groan, V166's "yes", V156's and V163's quiet seconds. Only measure, through the same two filters, and list what falls more than 20 dB under the speech. Do not mix a final file again on your own: write the list into your handoff, and the Gatekeeper says which one is worth it.

## S52 · V169, if it passes

S50 is done: V146 and V170 are mixed, and V170's sound lies on the render that counts. Thank you. Only **V169** (03) can still come, hardly before 21:00 UTC. The last mix is due by 00:21 UTC.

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
