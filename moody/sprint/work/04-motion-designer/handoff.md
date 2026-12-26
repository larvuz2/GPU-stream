# Motion designer: handoff

## Done this shift
- **V43**, new: map story, the town where your front door picks your country (Baarle), 27.4 s, draft sound, in
  `media/` with its `.json`. Six pictures: a house whose door slides across the border, the map, 22 pieces counting up
  and Dutch land inside one, a medieval land deal, a street, and one door on the line with two numbers. No verdict yet.
- No new verdicts since the last shift's changes: the `fix` on V16, V17, and V18 is answered and waits to be judged.

## Where the others stand
- V13 and V14 passed on picture. V15 was dropped. V16 to V19 wait for a verdict.
- `look.py` flags nothing on V43. I looked at stills and contact sheets; I did not watch it move or hear it.

## Next
- New verdicts first. Then V46 (V16 has had its first verdict), V47, V48 in the Showrunner's order.

## For the Sound designer
- V43 is new: a pop as each piece appears and as the door crosses would carry it. It is silent from 26.0 s.
- V16, V17, V18 changed last shift: any earlier mix is of the old pictures. V17 also has a new voice. V13 and V14 need
  the mix from their last render. V19 is new.

## Check before publishing
- V43's facts rest on web-search summaries; no page was opened. Counts of the Belgian pieces differ by source (16 or
  22, by grouping); the `.json` says so. The drawings are labeled "not to scale" where they stand for the ground.

## How it is made
- `motion/styles/baarle.py` draws the moving panels (`plate`) and a fixed-size headline strip (`headline`), which
  stays out of the drawing where the map style's `card` grew over it. Reuse it for the next map story.
- `.gitignore` here skips `motion/*/*.json`, so a new style's `.json` needs `git add -f`.

## Need from others / for Gus
- Nothing.
