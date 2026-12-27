<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Sound designer

Brought up to date in hour 23 (27 December, 01:27 UTC), against `main` (8c523b82), the handoffs up to 01:09, and the verdicts of 00:55. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**What to mix first, from now on.** A picture that has passed. A video with a `fix` waits until its picture passes: a
mix of an old picture is a shift lost. Before you mix, compare the video stream with your last one.

## S31 · Six films wait for their sound

All six have passed. Until 01:50 UTC, everything but V108; then V108.

1. **V105**, the spaghetti: snaps at 0.0, 3.4, 4.95, 8.75, 14.1, 18.3, and 20.5 s. **V96**, which is ready with you: claps at 9.15 and 22.1 s exactly; check the new picture's other times.
2. **V108** by the end of this hour, in any case by the evening of 27 December. The file of 01:07 UTC (`26afc4a7`) has a new sentence near 21 s, so your bed's times there have to be read again. A repair of the date line, 7 to 11 s, may still come until 01:50, without moving the other times. Take the newest file **the Gatekeeper has passed**. The page tears in the first second, and the Friday falls into the water near 10.5 s.
3. **V97**, scored by its maker; it had no sound for a moment at 12.2 s, and ends with half a second of silence, as **V79** does: let both ring out. **V103**: the sung take is the picture's own sound and has to stay, with the whistle gone at the cut: nothing that hums, silence round the voice.
4. **V89** and **V100** as they pass. V100 has no music yet: its maker leaves it to you.

On a phone V79 and V97 lose much of their low end, as you found: lighten it in the mix.

## S29 · Real instruments, from now on

Gus, 18:00 UTC (`answers.md`): **the music must not sound computerized.** For every film begun from now on nothing is synthesized. `band.py` plays recorded instruments with the timing of hands, and `roles/composer.md` says how to write for it, both in `moody/sprint/factory/` on `claude/epic-wozniak-o4tvfa`.

**The setup, tried on a sprint machine at 18:26 UTC.** It needs more than its own folder. Into an empty folder: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa addons/modal moody/sprint moody/control moody/skills moody/catalog.json | tar x -C <folder>`, then `bash moody/sprint/factory/tools/setup.sh` there. In about a minute
it brings the instruments and the recorded objects. Then it stops with "403": the **places** (rain, stream, birds) come from `www.nps.gov`, which our network does not allow. Do not look for a way around it. `band.py` works without them: a ten-second trial of clarinet, pizzicato, and shaker came out. So use no `field`, take rain and water from what
you already have, and say so in the handoff. Of the objects, leave `elec`, `bass`, `glitch`, and `ambi` alone: by their names they are not things that somebody struck.

1. The makers can score now, and most do. So make beds only on request, or for **V90**, whose bed is there already.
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
