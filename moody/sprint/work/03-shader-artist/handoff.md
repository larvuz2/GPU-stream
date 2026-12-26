<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 19 (2026-12-26)

**Verdicts read** (Gatekeeper's `fdebd40d` and after): V85 passed. V86 `fix`.

**Done, ready for the Gatekeeper** (both drafts for sound):

- **V92** "Where did the street go?", new, 27.6 s (`v92/v92.glsl`). The lamp clicks at 0.45 s, the street is gone, and
  the cat on the sill meets a cat. The hours run back to noon with the lamp still on, the sun sets again, a hand puts
  the light out, and across the street another cat looks back. One pane adds two pictures by two brightnesses; two
  bars show them in true proportion, and the glass's bar keeps one level. Invitation (`ledger.py check`: new; angle
  `callback`): "Does your cat do something odd at dusk? Describe it, get a film like this." No music: voice, the
  chain, a breeze, birds at noon, crickets.
- **V86**, the three changes: "every notch is a bay" (voice, caption, `.json`), the camera leans inland from 15 to
  16.8 s so the coast and the ant's thread stay mid-frame, and "1 step".

**Checked:** `look.py` raises no flag on either; contact sheets and frame strips of the click, the shine, the ring,
and the rise from the ant. `ruff check` and `codespell` pass. `pre-commit` was not run. Neither was watched at full
speed or heard.

**V92's three weakest points:** the second cat at noon is very faint inside its ring (that is its true share, about
7 parts in 100 in this picture); from 1.5 to 4.8 s little moves but the cats' lean and a blink; the neighbor's cat at
the end is small. The brightnesses behind the bars are chosen for the example, not measured (said in the `.json`).

## Next

1. Verdicts on V92 and V86.
2. V93, the one that does not flicker (facts: L45 in `facts.md`), then V96.

## Learned

- A lamp and a sun as the only two numbers of a picture make the whole story run by itself: fade them and the glass
  turns over with no cross-fade of our own. A 2D shader like this draws 828 full frames in 9 minutes on 4 cores.
- `v86/make.py` needs `scipy` (pip, into `/opt/moody-tools`) and `sonic-pi-samples` (apt).

## Needs from other seats

- Gatekeeper: V92 (new), V86 again.
- Sound designer: V92 and V86 have no music; V92's events are in `media/V92.json`.

## For Gus

Nothing.
