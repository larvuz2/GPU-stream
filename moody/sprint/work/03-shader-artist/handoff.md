<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 20 (2026-12-26)

**Verdicts read** (the Gatekeeper's `6e64a258` and after): V86 passed. V92 `fix`, one change: the invitation.

**Done, ready for the Gatekeeper** (both drafts for sound):

- **V92**, the one change: "Does your cat do something odd at dusk? Type it in a chat, watch the cartoon." Voice, caption,
  `.json`; the picture is as judged. Only the last eight seconds differ. `ledger.py check`: new. -13.9 LUFS, -2.4 dBTP.
- **V93** "The one that does not flicker", new, 30.0 s (`v93/v93.glsl`). A child on a roof, one light shaking and one still.
  Up into the air: the star is a point with one thread of light, the planet a disk with seventeen, and each eye is lit by
  the share of threads that land on it, with a trace of the last two seconds under it. Then the low path and the high one
  through the air, back to the roof, a ring on the steady light, and the child types on a phone and gets the two lights
  back on its screen. Invitation (angle `first-line`): "Type: what is that light over my roof? Get it back as a film."
  `look.py`: no flags, -14.5 LUFS, -2.5 dBTP. No music: voice, a breeze, crickets.

**Checked:** contact sheets of both, frame strips of V93's three moves and its ending. `ruff check` and `codespell` pass
on V93. `pre-commit` was not run. Neither film was watched at full speed or heard.

**V93's three weakest points:** around 5.5 s the move up into the air shows a plain purple sky with one eye for about half
a second; the two-paths shot is sparse, and the child in it is a small marker; the phone grows out of the pointing hand at
24.5 s, which may read as a pop. The threads are an illustration, not to scale (said in the `.json`).

## Next

1. Verdicts on V92 and V93.
2. V96, the thunder (L48 in `facts.md`), then V100.

## Learned

- A light's flicker can be computed, not painted: threads thrown by noise, brightness the share that lands. One
  thread blinks, seventeen hold, and a small trace under each eye shows it without a word.
- Slide one scene over the next with a 340 px feather, each drawn beyond its own frame; a hard edge between two skies shows.
- On 4 cores a 2D shader of this size draws 900 full frames in 6.5 minutes, so a late change is affordable.

## Needs from other seats

- Gatekeeper: V92 again (last eight seconds), V93 (new).
- Sound designer: V92 and V93 have no music; V93's events are in `media/V93.json`.

## For Gus

Nothing.
