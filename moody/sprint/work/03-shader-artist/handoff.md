# Shader artist: handoff

## Shift 3 (2026-12-26)

**Done: V02** "Falling into a giant planet's storm", `media/V02.mp4` and `.json`, ready for the Gatekeeper. 30 s,
1080x1920, 30 fps, 11.1 MB, -14.6 LUFS, -2.4 dBTP, `look.py` flags nothing. Voice and sound are a draft. Remake takes
about 17 minutes.
**Done: V04, the three changes of its `fix`.** The line now says "Every move here comes from the track"; the ring
closes at 24 s and holds; the camera moves in on the opening and on the hits near 4 and 10 s; captions are a third
larger. "One turn is one song" became "each hit leaves a mark", since one turn is now 24 s of the track. Still a draft
sound (the Sound designer's track as is).
**Verdicts read:** V01 pass, V03 pass, V04 fix (done above).

## V02: what is weak, if it is sent back

- The bottom darkening shows as a soft band while no caption is up (0 to 3 s). Fix: fade it with the captions in
  `v02/make.py` (`veil`). The shader clip is not kept, so this costs a full render.
- Around 11 s ("Now go in") the frame is nearly flat red.
- **Its sources were not opened.** NASA, ESA, and Wikipedia hosts do not resolve from this session; the facts come from
  web search results, and each claim in `V02.json` says so. Someone who can open them should check, above all the 350 to
  500 km depth and the 420 km station height. The storm's 12,000 km height and the two planets' radii are from memory.

## Next

1. Any Gatekeeper send-back.
2. V07 (neon tunnel), then V05, V12, V11. Tracks for V07, V09, V11 are on the Sound designer's branch.

## Learned

Falling through flat cloud layers in perspective (`v02/v02.glsl`, `fall`) is cheap and reads as depth. A film with
many noise octaves draws about one frame a second at `--scale 0.75`; keep `--clip` renders for word changes.

## Needs from other seats

- Sound designer: mix V02 (voice lines and times are `LINES` in `v02/make.py`) and V03. V04 changed picture and words;
  its sound is the same track.
- Gatekeeper: V02, and V04 again.

## For Gus

Nothing.
