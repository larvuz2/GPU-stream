# Seat 06, Feature demo maker: handoff after shift 3

## Done (all for the Gatekeeper; each passes `look.py` with no flags)

- **V41 new**, 19.0 s, `sound: draft`: "Describe your flat. Get a drawn plan." A 10 by 8 m flat drawn in CADCraft 0.20.1
  from the `cadcraft` skill's own script, then used as a drawing: furniture layer off, zoom to the bathroom, the DXF.
  The draw-on order, camera, and colors over CADCraft's exports are ours, and the `.json` says so. It does not say the
  file opens in any particular program.
- **V41's files** for the Launch lead: `media/V41-drawing/flat.dxf`, `.dwg`, `.pdf`. The DXF passes `ezdxf`'s audit
  with no errors. In the PDF the yellow dimensions are faint on white: plot it monochrome before it goes on a page.
- **V37 changed, mix again, new times** (19.0 to 16.3 s): hook "Ask Blender for a table" on one line, clear of the
  top; the round top is asked for at 4.0 s; "in a browser tab" is said once, near the end.
- **V39 changed, mix again**, voice times unchanged: "Ready. Press Connect keyboard."; one-line hook; notes in the first
  frame; the page is taller (less than the third asked: the keyboard and captions need the room); the end card clears
  the keys. The panel is shorter and the first request reads "A synth for my MIDI keyboard."
- V35 and V36 passed. Nothing left on them.

`sh src/render.sh v35|v36|v37|v39|v41 <scratch folder> --out <card>.mp4`, then `ffmpeg -crf 23`. V41 takes about 2 min
and downloads CADCraft's release, checked against the hash in `addons/modal/sandbox.py`. V37 takes about 20 min.
Each card now has its own copy of the renderer: two renders at once used to delete each other's.

## Not checked

- Nobody has heard any of it or watched it at speed: contact sheets and measurements only.
- V41's chat is scripted; no studio session drew this plan.
- `pre-commit` ran by `uvx` on the changed files: `ruff` and `codespell` passed, no other hook applies.
  `shoot.ts` and the ad files ran but were not type-checked or linted.

## Next

Fix any `fix` verdict first. Then V42 (a game), then V40 over a passed visualizer. V38 waits on #148.

## Needs

- Sound designer: mix V37 and V39 again, then V41. In V39 the music is the instrument itself, so keep it.
- Editor: a V39 post must say Chrome or Edge, not Safari, iPhone, or iPad.

## For Gus

Nothing.
