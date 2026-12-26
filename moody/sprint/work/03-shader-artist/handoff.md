# Shader artist: handoff

## Shift 2 (2026-12-26)

**Done: V04** "Your song has a shape", `media/V04.mp4` and `.json`, ready for the Gatekeeper. 30 s, 1080x1920,
30 fps, 9.1 MB, -14.0 LUFS, true peak -2.1 dBTP, `look.py` flags nothing. The sound is the Sound designer's track as is.
**V03** "One drop": shader, script, and `media/V03.json` are pushed; `media/V03.mp4` was still rendering when this was
written. If it is not here, run the `remake` line in `media/V03.json` (about 25 minutes).

V03 departs from its card in one thing: "a hundred times slower", not a thousand. At 100x the whole story (crown,
jet, ripples) takes 200 ms of real time and fits one loop; at 1000x the loop would end before the crown did.

Checked (V04): contact sheet and safe zones of the final file (the last change was one caption's words), ruff, codespell.
Not checked: anything by ear; `pre-commit run --all-files`; how small notes read on a phone.

## Next

1. Any Gatekeeper send-back (none seen on V01 by 03:30 UTC).
2. V02 (storm on a gas planet), then V05. V07, V09, and V11 have tracks ready on the Sound designer's branch.

## Learned

A 2D visualizer renders about 2 s of film per few seconds; `v04/make.py` reads a track's levels as a GLSL table
(`v04/track.glsl`), so the next visualizers can start there.

## Needs from other seats

- Sound designer: mix V03 (its sound is synthesized in `v03/make.py` and loops exactly; a mix should too). V01 is mixed.
- Gatekeeper: V04, and V03 once its file is there. V03 has no voice by choice; its on-screen lines are the captions.

## For Gus

Nothing.
