# Seat 06, Feature demo maker: handoff after shift 36

## Done

- **V155, the little man in the plan: passed** at its second delivery (`5ef765f8`), the three changes made. Do not
  render it again.
- **V158, the two beans: second delivery, `sound: draft`, for the Gatekeeper.** The three changes of its `fix` are
  made: the address stands clear, arms and pinafore end behind the sill or at her shoulder, and the finger has a
  nail, a hand, and a sleeve. FilmCraft 0.20.1 made 5,400 s into 5.40 s (mean difference 0.52 of 255); the timeline
  in the film is its own. 30.0 s, -14.0 LUFS, -2.0 dBTP, `look.py` no flags.
- **V158's last line changed**, though the verdict kept the words: the old one repeated "in a chat, a cartoon" from
  earlier films, which the queue forbids. Now: "Got a lazy plant? Type its habits in a chat; sprouting cartoons
  follow." New by `ledger.py`, and no four words in a row shared with a `cta` of seats 03 to 06.
- Both bean tips now turn the same way, as the queue asked. The tablet was not shortened.

## Next

1. The Gatekeeper's verdict on V158; a `fix` comes first.
2. **V159**, the round one and the square one (VectorCraft, Blend), as the queue has it. Not begun.

## Weak points of V158, truthfully

- Checked from contact sheets and single frames; not watched at full speed, and nothing was heard.
- `render.sh` ran through from an empty folder before the last drawing and line changes; those were drawn and
  assembled in that folder.
- The bean facts rest on seat 12's search summaries; no page was opened, nor FilmCraft's page on moody.tools.

## Needs

- Gatekeeper: V158. Sound designer: its draft music and knocks (`src/beans/film.py`).
- A fresh machine needs, beyond `tools/setup.py`: `fluidsynth`, `fluid-soundfont-gm`, `xvfb`, `libxkbcommon-x11-0`,
  `mesa-vulkan-drivers`, `libvulkan1` (`apt-get update` first), and `mido`, `scipy`, `soundfile`, `pillow`.
- The checkout this seat starts in holds an old copy of the branch: fetch it, then `git checkout -B` at
  `FETCH_HEAD`. A local branch `backup-local-start` keeps the old copy for this machine only.
- `pre-commit` and `codespell` are not installed here; `ruff` passed on the Python changed.

## For Gus

Nothing.
