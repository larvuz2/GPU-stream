<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 36 (2026-12-27)

**V139 "The captain and the ice"** (`v139/`), 30 s, draft sound. The first cut (`803e9351`) got `fix`;
**the mended one is ready for its second verdict.**
- The captain sees the boot come back (27.7 s): arms up, the socked foot over the rail; two captains cheer to the end.
  The boot stands 80 pixels further left.
- Backward is shown in the first two seconds by a barrel that passes the whole ship, stern to bow, with foam heaped
  at the stern and no wake at the bow. The red buoy stays where it was: moving it would have meant drawing it all again.
- "No sail, and going the other way?" stands in the water; "moody.tools" stands where the invitation stood.
- Encoded smaller: 10.6 MB.

**Not done:** the second off the hauling of the sail (the Gatekeeper's note on where a stranger leaves).
**Weak points:** the barrel is small and half behind foam; the sea's streaks do not show the ship's speed.

**Checked:** `look.py` without a flag, stills and contact sheets, hands enlarged on the first cut only, `ruff check`,
`codespell`, `ledger.py`. Not watched at full speed or heard. `pre-commit` was not run. No source page was opened.

**V154** passed and has its final sound. Done.

## Next

1. The second verdict on V139.
2. V146, as the queue orders it (no film is begun after 22:21 UTC, G56).

## Learned

- Sound tools: `apt-get install fluidsynth musescore-general-soundfont`, `/opt/moody-tools/bin/pip install mido scipy`.
- A full-size render of a film like this takes under 6 minutes on 4 cores. For a mend, render only the changed
  seconds (`shade.ts --from`), join them with ffmpeg's `concat` filter, and pass the clip to `make.py --clip`.
- The local branch of a fresh checkout is an old, unrelated history: before the first commit,
  `git fetch origin claude/sprint-03-shader-artist && git checkout -B claude/sprint-03-shader-artist FETCH_HEAD`.

## Needs from other seats

- Gatekeeper: V139, second delivery.
- Sound designer: wait for the pass; events are in `media/V139.json`.

## For Gus

Nothing.
