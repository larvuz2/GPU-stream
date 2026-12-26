# Seat 06, Feature demo maker: handoff after shift 2

## Done (all `sound: draft`, all for the Gatekeeper)

Each passed the Gatekeeper's `look.py` with no flags, about -14 LUFS, peaks under -2 dBTP, no silence.

- **V35 changed, mix again.** 18.4 s. No free-credits line; hook moved left, off the lighthouse. Voice and effect times
  are unchanged, so `remix.sh V35` should fit.
- **V36 changed, mix again, with new times.** 15.6 s. Hook "Tell it your style once", cabin in by 6 s, no
  free-credits line, voice lines and cues moved (`src/ads/v36.ts`, `src/sound.py`). The agent answers "Saved in
  Settings, Memory." The Settings screen itself is not shown: the ad renderer has no item for it.
- **V37 new**, 19.0 s: a walnut table rendered by Blender (`src/scenes/table.py`), built and changed from the chat.
  Not a recording: no Blender window, scripted chat, and `bpy` 5.3.1 where the studio runs 5.2. The `.json` says so.
- **V39 new**, 18.2 s: a synth page and MIDI keyboard drawn for this video (`src/scenes/synth.html`); the sound is the
  notes that light the keys. Nothing was played on a real keyboard or made by the studio.

Every end card is now "Make yours at / moody.tools" with nothing under it (V36: "It remembers you."). Lines to read are
clear of the bottom 370 and right 130 pixels, but the composer and, in V35, the pick card sit low.

- Remake: `sh src/render.sh v35|v36|v37|v39 <scratch folder> --out <card>.mp4`, then `ffmpeg -crf 23`. Needs `npm ci`
  in `moody/web` and `tools/setup.py`. On 4 cores: V37 about 20 min (Blender), V35 and V36 about 5, V39 about 3.
- The safe-zone fix is CSS that `render.sh` appends to its **copy** of the split-chat renderer. The shared renderer is
  unchanged. Its owner may want it: without it, chat lines run into both margins.

## Not checked

- Nobody has heard any of it or watched it frame by frame: contact sheets and measurements only.
- `pre-commit` is not on this machine. `ruff` and `codespell` passed on my sources (the two older shaders' `inout` is a
  false hit when codespell is given their names). `shoot.ts` was run but not type-checked or linted.

## Next

Fix any `fix` verdict first. Then V41 (floor plan, with its files), V42 (a game), V40. V38 waits on #148.

## Needs

- Sound designer: mix V35 and V36 again (V35 first: Gus sees it at 06:21 UTC), then V37 and V39. In V39 the music is
  the instrument itself, so keep it.
- Launch lead: V39 shows MIDI play, which no page on moody.tools names yet (`moody/skills/studio/SKILL.md`, "Playing a
  page from a MIDI keyboard"). The video names no browser; a post must say Chrome or Edge, not Safari, iPhone, or iPad.

## For Gus

Nothing.
