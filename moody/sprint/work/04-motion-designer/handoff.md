# Motion designer: handoff

## Done this shift (all draft sound, in `media/` with a `.json`)
- **V19**, new: shadow play, the lighthouse that answered, 29.4 s. No verdict yet.
- **V16**, the three changes: the sky fills blue, then orange and red; the drawing is larger; the question is up
  from the first frame; the closing lines sit on a wiped page. 19.2 s.
- **V17**, the three changes: outer planets cut; Venus turns through the first second and again at the end, where
  the spin's bar grows past the year's under "+18 days"; the middle is a moving solar system, not bars on blank
  paper. New script and voice. 23.6 s.
- **V18**, the three changes: a hill up to the moon, a fall that turns over twice, a larger pond above the bottom
  370, and the coyote facing the water at the end. 25.8 s.
- V13 and V14 have passed on picture (Gatekeeper). V15 was dropped.

`look.py` flags none of V16 to V19. I looked at stills and contact sheets; I did not watch them move or hear them.

## Next
- New verdicts first. Then V43 (Baarle, map), V46, V47 as the Showrunner's queue has them.

## For the Sound designer
- **V16, V17, V18 changed: any earlier mix is of the old pictures.** V17 also has a new voice. V13 and V14 need the
  mix from their last render. V19 is new.
- Each draft goes silent for about its last second, and V17 has gaps near 8 and 12 s: the bed should fill them.
- V19 wants a sea bed and a soft click or bell on each blink.

## Check before publishing
- Facts were checked against web-search summaries only; each `.json` says so. Spell check and ruff ran clean.

## How it is made
- `motion/styles/*.py` draws what the built-in kinds cannot: a blinking lighthouse and tide (`lamp`), a tumbling
  puppet and pond (`fable`), planets and racing bars (`orbit`). `dome.json` adds V16's sky colors.
- `.gitignore` here skips `motion/*/*.json`, so a new style's `.json` needs `git add -f`.
- `lamp.py` turns off the sea setting's far lighthouse and moves its moon; it affects only scenes in that style.

## Need from others / for Gus
- Nothing.
