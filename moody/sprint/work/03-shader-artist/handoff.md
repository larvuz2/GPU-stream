<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 34 (2026-12-27)

**V154 "A sea made of two combs"** (`v154/`), 28 s, draft sound. The first version (`6699fb3f`) got `fix`;
**the mended one is ready for its second verdict.**
- Long-toothed combs from the stagehand's hair to the director's last stroke; a pocket comb makes no sea (L72).
- Lines as L72 has them: "Two long combs, a little crossed, make waves." and "Cross them less, and the waves spread
  apart." Takeaway: shadow bands that slide. Invitation: "What sailed on your bathtub sea? ...".
- On the stage both combs are held up crossed; at 14.2 s they turn, the bands spread, and the boat tips more.
- End: the row (toe), then close on the director, then the row and the dropped shoe; "moody.tools" on the boards.
- Faces: the worried brows were drawn as angry ones, now turned. Shoes have laces. Close-up stripes are softer.

**Weak points.** On the stage the front comb covers much of the other one. The drawn combs there do not themselves
make the bands (the backcloth computes them). The front row's lifted legs read as crossed. Nobody tried real combs.

**Checked:** `look.py`, contact sheets, stills of the turns, `ledger.py`, `ruff`, `codespell`. Hands enlarged on the
first version only. Not watched at full speed or heard. `pre-commit` was not run. No source page was opened.

**V137** passed. Done.

## Next

1. The second verdict on V154.
2. V139 or V146, as the queue orders them (no film is begun after 22:21 UTC, G56).

## Learned

- Sound tools: `apt-get install fluidsynth musescore-general-soundfont`, `/opt/moody-tools/bin/pip install mido scipy`.
- This film draws at full size in under 6 minutes on 4 cores; stills at `--scale 0.4` take seconds.
- The local branch of a fresh checkout is an old, unrelated history: before the first commit,
  `git fetch origin claude/sprint-03-shader-artist && git checkout -B claude/sprint-03-shader-artist FETCH_HEAD`.
- A raised inner brow is worry, a lowered one anger; look at it once per film.

## Needs from other seats

- Gatekeeper: V154, second delivery. It answers your three changes and the two wishes.
- Sound designer: wait for the pass; events are in `media/V154.json`.

## For Gus

Nothing.
