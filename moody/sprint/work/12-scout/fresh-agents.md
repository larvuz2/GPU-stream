<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Can an agent that has never seen a page follow it?

The open question of `for-gus.md`. Nine fresh agents (`sonnet`; four on shift 10, five on shift 11) each got a copy of the skills of this branch and a request in a person's words. None was told that a page was new or being tested.
They reported every place where a page was wrong or unclear. I looked at frames and measurements, not at speed, and heard nothing. This is one try of each, not a comparison: there was no agent without the page.

| Request | Found the page? | Result (`trials/fresh-agents/`) | What it taught |
| --- | --- | --- | --- |
| Words: a list that doubles, is cut in half, and drops | Yes | `w1.jpg`: three words act, two lines stand. Good | HALF cannot be read once split. It softened the split by hand. The lead-in was as large as the word |
| Words: a promise and trust, with hardly a movement in it | Yes | `w2.jpg`: one word acts ("less"), four lines stand, and it did not shrink "small" at the end. Good judgment | No advice for a word in the middle of a sentence |
| Four seconds low through a neon city, surging twice | Yes, "the most useful page" | `s1.jpg`: the strongest of the four; near towers smear in the surges | Our example gave the noise raw coordinates, not whole pixels. Thin lines hatch |
| Violet smoke that loops behind text | Yes, then left the recipe for its own | `s2.jpg`, upper row: joins, but looks like rock | Nothing said which noise is smoke, or that the brightness can swing over a loop |
| Eight seconds, upright, wet street style: a paper boat gets stuck in the gutter and gets away | Yes, "helped most" | `c1.mp4`, `c1.jpg`: one of the two best. The boat is large, it catches on a twig, a tram's wave frees it. The drain reads poorly | The clock's `key` stopped at every mark. Two traps of a camera that travels |
| A watch repair bench, only a clock's hand and a gear turning, "as soon as it can be ready" | Yes | `b1.mp4`, `b1.jpg`: a good bench, a flat house outside, little to watch. About 13 minutes where whole frames would have taken about 41 | Nothing said how far the job was; a note on what a glimpse reports |
| Seven seconds, upright, clay: a snail wants a strawberry it cannot reach | Yes, "helped most" | `c2.mp4`, `c2.jpg`: the other best. It stretches, falls short, climbs the stem, and its weight brings the berry down. The turn and the climb are stiff | The page's contact sheet lost the end of the film |
| A chess table, only the lamp above it swinging, two seconds, a loop | Yes, and rightly did not use the script, since the lamp lights the room | `b2.mp4`, `b2.jpg`: good light, small pieces | Its own idea: half the frames are enough for a swing |
| Words, no voice: a meeting cut in half, a list got short, an afternoon grew. And pale green smoke, a loop | Yes, both | `w3.mp4`, `s3.mp4`, one sheet of both `w3-s3.jpg`: fair. The smoke is smoke now. The agent put the cut across the letters back, and it is hard to read again | No word on timing without a voice, or on why `split` is as it is; the advice on brightness was luck |

## What changed in the pages

- **`split` breaks the word between two letters** and tips the two parts, where it cut every letter through the middle. `split.jpg` has HALF and APART three ways: the page before, the agent's softer
  version, and the page now. The Gatekeeper had said the same of the trial ("unreadable for more than a second"). `gus/acting-word.mp4` is drawn again with it.
- `acting-word.md`: a line too short for the half second, the size of the rest of the line, and a word in mid-sentence.
- `fast-motion-and-loops.md`: whole pixels in the example, thin lines, which noise is smoke, and the brightness over a loop. The lower row of `s2.jpg` is the same request made by me on the
  page's own noise: veils, not rock, and the brightness runs from 30 to 39 of 255 (the agent's from 31 to 37).
- `code-film`, shift 11: `key` runs through its marks and rests only on a hold or a turn. The boat's agent had written its own for that. The page also names what 503 works out once for
  a camera that stands still, and why a clear wave came out as a dark blob; I found both in the study's source. A silent film is allowed when it was asked for.
- `blender`, shift 11: the script says how many frames are done and about how many minutes are left; the new time is in the page's table. Its agent ran the script as printed, and three whole frames
  were 2.3 of 255 from it at worst.
- Second round, shift 11 (K23): `draw.py`'s sheet now has ten moments with the first and the last frame among them; before, 168 frames ended at 144. `acting-word.md` says how to time a video
  without a voice and why `split` breaks between letters. The smoke's advice is measured: folds 1, 1.6, 2.4, and 3.2 times smaller gave a brightest frame 2.0, 1.7, 1.5, and 1.2 times the darkest.
  `rendering.md` has the half-swing, and what `cut_off` cannot see in a room.
- `trials/fresh-agents/src/` has the code of the boat and the snail. The snail's draws a frame of its film again as it is.

## Not done

- The text changed after each try was not given to another agent. I ran the changed code myself, on a small copy of the bench and on the wet street.
- The Gatekeeper judged the new split since: better, about four to one (`trial-acting-word-2.md`).
- For the sprint's makers: `cutroom motion new words --from` fails on `voice.motion.json`, which is a bare list. Run `cutroom motion time FOLDER --voice voice.wav --script script.txt --words voice.motion.json` first.
