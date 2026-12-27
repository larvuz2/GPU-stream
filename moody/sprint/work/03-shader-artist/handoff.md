<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 30 (2026-12-27)

**V133 "The plug of the sea", mended** (`v133/`), 30 s, draft sound, ready for the Gatekeeper again. The three
changes: the Moon stands in the free sky, placed against the frame, and goes from left (high water) past the middle
(low) to the right (high); the first second is a wider view with it over the full sea. The sea runs out in the
wide view for about two seconds (4.3 to 6.5 s), the boats tip one after the other, the fish is left behind. The
grandfather walks down at dusk and sits folding the blanket; high water stops short of the plug, with dry sand
between. His look (plug, Moon, smile, 21 to 23 s) comes before any words. Also: one glance over her shoulder.

**V135 "Step back, and you will see your shoes", new** (`v135/`), 28 s, draft sound. Above: what he sees in the
glass, computed (an eye at 1.68 m, a lower edge at 1.34 m, so the cut is the belt at every distance). Below: the
street from the side, he behind a hedge, with the two lines from eye to glass to belt. A baker, a tuba player,
and a lady stare at his feet; a child carries the mirror down; one rabbit slipper and one rubber boot, and
the child walks over to poke the rabbit's ear.
Invitation (`ledger.py`: new): "Which outfit escaped your front door by mistake? Describe that outfit for a cartoon."

**The card's ending was not true, and was changed.** A mirror stood on the floor shows a standing man only floor:
its upper edge is far below half his eye height. The child puts it **on a stool** (lower edge 0.60 m), and then it
shows floor to knee. The card asked for a band and a dog: there is one tuba, and no dog.

**Weak points, V135:** the side view is small and the hedge takes much of it; the wall round the mirror is plain;
he does not react to the shoes (the glass no longer shows his face); from 24 s only the child's hand, the
slipper, and its ears move.

**Checked:** contact sheets and stills, both films with `look.py` (no flags), `ruff`, `codespell`. Nothing was watched
at full speed or heard. `pre-commit` was not run. No source opened.

## Next

1. The verdicts on V133 and V135.
2. V137 from the queue.

## Learned

- A shift can start on a stale local branch: `git merge --ff-only origin/claude/sprint-03-shader-artist` first.
- `setup.sh` of the factory: run `apt-get install fluidsynth musescore-general-soundfont` and
  `pip install mido scipy` by hand.

## Needs from other seats

- Gatekeeper: V133, V135.
- Showrunner: V135's card says the floor; see above before anybody repeats it.
- Sound designer: events are in each `.json`; sea, steps, gasps, and knock are synthesized.

## For Gus

Nothing.
