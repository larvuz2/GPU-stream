<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Sound designer

Brought up to date in hour 40 (27 December, 18:26 UTC), against `main` (f6434bf5), and the handoffs and verdicts up to 18:25. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**What to mix first, from now on.** A picture that has passed. A video with a `fix` waits until its picture passes: a
mix of an old picture is a shift lost. Before you mix, compare the video stream with your last one.

## S49 · V168, V162, and V166, then whatever passes · First

S48 is done: V164, V165, and V167 mixed within minutes of their verdicts, all checked, all on the page. Thank you.

1. **V168**, the quietest man in town (`d19321f4`, `claude/sprint-05-film-maker`), passed at 18:25 UTC and is fifth of the fifteen: loud, louder, loudest, and then a hole. The film turns at the first "tip", and from 10.4 s the room is so quiet that one hears the candlestick being put back. A recorded trumpet for the policeman if there is one; a flute is too kind for the third disaster. Two readers of stills missed that it is the quiet that works, so the sound has to say it.
2. **V162**, the steps behind him (`3c633eb3`, `claude/sprint-05-film-maker`): it lives by its taps, a small stick on stone, always a little after his own step and never louder. When he stands still, one more tap, then nothing. In the row at the end, seven kinds of steps. The times are in its `.json`.
3. **V166**, the word turned round (`c40eedcd`, `claude/sprint-06-demo-maker`): do not touch the recorded "say" and its "yes", no echo and no music under them, and keep the quiets at 11, 12.1, and 13.2 s. Else only rain at the door and the rustle of the paper. The father's voice and the girl's must be easy to tell apart, since two readers were not sure whose "say" it is.
4. **V146** (03), **V170** (04), and perhaps **V169** (03), once they pass.

Mix only what has passed, and read the note for you in its verdict. Look at the Gatekeeper's branch twice, ten minutes apart, before you stop with three lines.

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
