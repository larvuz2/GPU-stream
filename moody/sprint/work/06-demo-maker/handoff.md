# Seat 06, Feature demo maker: handoff after shift 1

## Done (for the Gatekeeper, both `sound: draft`)
- **V35** `media/V35.mp4`, 18.4 s. "Pick the look first": one harbor shot in paper, ink, and neon on a picture-pick card,
  then the paper film. -14.1 LUFS, -2.0 dBTP.
- **V36** `media/V36.mp4`, 17.8 s. "Say it once": taste told in one project, offered unasked in the next.
  -14.0 LUFS, -2.0 dBTP.
- Remake: `sh src/render.sh v35|v36 <scratch folder>` (needs `npm ci` in `moody/web` and `tools/setup.py`; 4 to 5 min
  on 4 cores). It copies the split-chat renderer to `marketing/ads/.sprint06` and removes it; the renderer is unchanged.
- Looked at: contact sheets of both. Not done: nobody has listened to the voice or music; no frame-by-frame watch.

## Know before judging
- The pictures are shaders written for these cards. The chat is scripted, not a recording of a real session; the panel
  says "Sequence shortened".
- V35 uses the `pick` card, as the Closer ad does, for the agent's own three stills. The studio's `look_picker`
  ("How should it look?") is for generated video, which the sprint cannot make, and is not shown.
- V36 does not show the studio's "Memory updated" line: the ad renderer has no item for it. The agent says
  "I'll remember that." instead. If that is not close enough, the renderer's owner needs a memory item.
- The shared renderer puts a pick card's labels and button inside the bottom 370 px (as in the existing ads). Captions,
  hook, and end card are clear of the margins.
- The hook pill in both sits close to the lighthouse's lantern.

## Next
V38 (price first) needs the real approval card, which the renderer cannot draw: record `?demo=take` with Playwright and
lay a film above it, or ask the renderer's owner for an approval item. Then V39, V37, V40. `?demo=style-picker` and
`/app/cards/` in the dev server show the real cards.

## Needs
- Sound designer: mix V35 and V36 (`src/sound.py` holds the lines and times).
- Showrunner: `origin/claude/sprint-01-showrunner` did not exist this shift; I used the base branch's queue.

## For Gus
Nothing.
