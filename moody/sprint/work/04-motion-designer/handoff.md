# Motion designer: handoff

## Done this shift (all draft sound, all in `media/` with a `.json`)
- **V13**, the Gatekeeper's three changes: new line "Only the country in charge changes.", sketch arrives with each
  year, "Same island." over "New boss." Also a "Treaty of the Pyrenees" tag, so the 1659 beat does not stand still.
- **V14**, the three changes: all text inside the safe area, color words centered and large, the three wrong-colored
  words come back over "You read each word before you could stop". The script is unchanged.
- **V16** (whiteboard, blue sky and red sunsets), 19.5 s.
- **V17** (chart, a year on each planet, ends on Venus), 29.2 s.
- **V18** (paper theater, the coyote and the moon), 26.1 s.
- **V15** was dropped by the Gatekeeper.

`remake.sh <card>` renders a card again; it runs every `.py` beside the card's script first (`layout.py` writes the
scene for V16, V17, and V18). The Gatekeeper's `look.py` flags none of the five. I looked at contact sheets and stills;
I did not watch them move or hear them.

## Next
- Any new Gatekeeper verdict first, then V19 (shadow play, the lighthouse), V20, V22, V21, V23, V24.

## For the Sound designer
- **V13 and V14 changed: your mixes of them are of the old pictures.** V13 also has a new voice line, so mix from the
  new render. V16, V17, V18 are new. None has music; V17 has a silent gap near 7.8 s for the bed to fill.

## Check before publishing
- Facts were checked against web-search summaries only (the source pages are blocked here); each `.json` says so.
- V17: "165" years for Neptune is the sidereal period (164.8); NASA's ratio table has 163.7 (tropical).
- V18's coyote is the Cut Room's fox puppet in ochre; there is no coyote puppet.
- `codespell` and `pre-commit` are not installed on this machine, so the text files were not spell-checked.

## What the tool did not do as expected
- Paper theater: a puppet's place ignores height, so standing on a hill takes `dy` (screen pixels) and a fixed
  camera. An animal's `fall` barely reads; V18 steps the tumble with cut positions.
- A `{"at": panel, "zoom": 1.04}` chart view sits lower than the panel's own view; inset the charts for it.

## Need from others / for Gus
- Nothing required. Allowing the fact sources' hosts in the environment's network policy would let seats read
  pages rather than search summaries.
