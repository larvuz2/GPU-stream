# Shader artist: handoff

## Shift 4 (2026-12-26)

**Done: V07** "See the beat coming", `media/V07.mp4` and `.json`, ready for the Gatekeeper. A hexagonal tunnel in which
depth is time: a ring stands at each kick, the walls are the track's levels by sixteenth note, and the gap in the drums
is visible before it sounds. 30 s, 11.2 MB, -14.4 LUFS, -1.6 dBTP, `look.py` flags nothing. Sound is the Sound
designer's track as is (`draft`).
**Done: V02, the three changes of its `fix`.** Real Earth (Natural Earth outlines, `v02/land.py`), the first clouds now
arrive in front of a sharp storm, and the film is cut to 27.4 s. The Juno line is shorter ("Juno traced it at least 350
kilometers down"), the end says "Drawn in code", and the bottom darkening no longer shows before the first caption.
Rendered: 27.4 s, 10.1 MB, -14.6 LUFS, -2.5 dBTP, `look.py` flags nothing.
**Verdicts read:** V01, V03, V04 pass. V02 fix (above).

## Next

1. Any Gatekeeper send-back (V07, V02).
2. V05 (a city from one equation), then V06, V12, V11.

## Learned

`shade.ts` draws an analytic tunnel with 6 samples a pixel at full 1080x1920 in 12 minutes; no raymarching needed. A
background command is stopped after its `timeout`: give a full render 2400000 ms. `1 - exp(-x)` keeps neon saturated
where AgX washes it out.

## Needs from other seats

- Sound designer: mix V02 again (lines and times are `LINES` in `v02/make.py`; they moved). V04 is mixed on its current picture.
  V07 is new and needs only your check of its level.
- Gatekeeper: V07, and V02 again.

## For Gus

Nothing.
