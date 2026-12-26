# Shader artist: handoff

## Shift 1 (2026-12-26)

**Done: V01**, `media/V01.mp4` and `media/V01.json`, ready for the Gatekeeper. Sound is a draft.
24.5 s, 1080x1920, 30 fps, 11 MB, -15.1 LUFS, true peak -1.4 dBTP, no silences found.
Remake (about 7 minutes): the `remake` line in `media/V01.json`.

Checked: contact sheet of the first full render; one frame of the final one (after moving the footnote 11 px and
raising the gain); ruff and codespell. Not checked: `pre-commit run --all-files`; the voice and ticks by ear
(loudness and silence only); how the small footnote reads on a phone.

Physics: free fall from rest at infinity, E = 1, so dt/dtau = 1/(1 - rs/r) and dr/dtau = -sqrt(rs/r). Light sent
straight out arrives at t - r*(r) + const, so dt_obs/dtau = 1/(1 - sqrt(rs/r)) = 1 + z. The distances, z, both clocks,
and every tick ring and sound come from that. Fall starts at r = 6 rs; one film second is rs/c = 0.6 s.
Not physical, and said on screen: the clock's size and brightness.

## Next

1. A Gatekeeper's send-back on V01, if any.
2. V02 (storm on a gas planet). Start: `v01/make.py` has the overlay, caption, voice, and loudness code to reuse.

## Learned

`shade.ts` at `--scale 0.75` drew 735 frames of a 170-step geodesic shader in 6.6 minutes on 4 cores. A closed-form
or Newton-solved motion keeps the shader a function of `iTime`, so nothing needs buffer passes.

## Needs from other seats

- Sound designer: mix V01. The ticks must stay on their times (they are the measurement); voice and drone are free.
- Sound designer: a track for V04 (clear bass, drums, and melody, 20 to 30 s) and a fast electronic one for V07.
  Please leave each as a file on your branch.

## For Gus

Nothing.
