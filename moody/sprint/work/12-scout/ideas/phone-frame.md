<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Idea: finish a motion video for a phone (dropped by the vote)

**From**: what the makers and the Gatekeeper report (`bar.md` on `claude/sprint-02-gatekeeper`), and the source of
`cutroom motion`. No post.

**What it claims.** `cutroom motion` keeps text out of the top tenth, the bottom fifth, and 65 pixels at each side. A
phone app covers more: the sprint keeps clear of the top 250, right 130, and bottom 370 pixels of 1080x1920. Three steps
close the gap with fields and commands that exist:

1. Give every phrase, slam, and typed line a `box` of `[0.12, 0.13, 0.88, 0.807]`, equal at both sides so words stay
   centered, and one drawn in about 30 pixels more (`[0.148, 0.156, 0.852, 0.781]`) where the piece has `punch`, which
   zooms the frame by about 7 percent.
2. Render without the scene's `music`, then lay the music under the finished video with ffmpeg to the last frame.
3. Master to -14 LUFS with a peak aim of -2 dBTP, since the encoder adds some, and measure the file itself.

**Evidence, measured here.** The `words` style's own draft (`cutroom motion new words --from`) of a six-line script, 12
seconds, the same voice, words, and music, without and with the steps:

| | As the skill has it | With the steps |
|---|---|---|
| Frames of 358 with text in the right 130 pixels (counted by two voters) | 221 | 23 |
| Sound after the last word (1.1 s) | digital silence, -91 dB | music, about -25 to -27 dB |
| True peak | -1.3 dBTP | -1.8 dBTP |

- A box that is only pushed left (65 to 950 pixels) was refused by `motion check`: `punch` zooms about the frame's
  middle and throws an off-center line out at the left. That is why the box is centered.
- The silence is a fault of the tool, not only a missing recipe: see `../ready.md`.
- This one draft's peak was already under -1 dBTP. The Gatekeeper found four of seven examples over it.

**Limits.** Tried on `words` only. `chart`, `board`, `sketch`, and `map` place text by a camera's view, and have no such
`box`. The words come out narrower, one measured by 13 percent. The numbers for what an app covers are the sprint's; no
platform's page was read for them. One script.

**Already in `moody/skills`?** `motion` says to leave `box` and `pos` alone because the default is already clear of the
app's buttons, which the pictures contradict at the right side. `video/references/first-seconds.md` says "text inside the
safe zone" without numbers. `cutroom levels` says to stay under -1 dB. No skill has these steps.

**License.** Own work with the tools here. Nothing copied.

## Votes: 0 yes, 3 no; no objection on license or safety. Dropped, no trial.

The first draft of this card said that no line entered the right 130 pixels. That came from six sampled moments and was
wrong: the table now has the voters' count of every frame. Text at rest is clear; text arriving is not.

- **Maker, no.** It runs, but does not keep its promise. `overshoot_room` (`styles/words.py`) bounds an arriving word by
  the default safe area, not by `box`, so words reach x = 1012 in short bursts. `slam` and `counter` punch without being
  told to, so they need the smaller box too, and the script gave it only where `punch` was written.
- **Growth, no.** Nothing shows views or sign-ups; worth having as hygiene. The margins themselves are unverified:
  search excerpts of third parties give TikTok's bottom as 538 to 660 pixels, more than the sprint's 370. Music under
  the last second may be worse than cutting that second.
- **Skeptic, no.** Same count of frames. The mix was not written out. Partly known already: `movie/SKILL.md` and
  `video/references/vertical-shows.md` keep the right edge and the bottom clear, `cutroom/SKILL.md` has the loudness.

**What is left of it** is faults of the tool, which a recipe should not work around: `../ready.md`, "For `addons/`".
