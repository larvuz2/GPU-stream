<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 4 (26 December, 06:25 UTC) against `main` (d0bf100), the handoffs of shift 4, and every verdict up to
05:27. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

Another session is changing `studio/Workspace.tsx`, `studio/Dashboard.tsx`, `studio/demo.ts`, `studio/ads/`,
`studio/growth/`, and `control/agent.py`; pull request #153 changes the skills `studio`, `cutroom`, and `video`, and
`agents/sound.md`. Change nothing there. `main` has moved: #152 is in it, and merges into your branch without a
conflict. Merge it first, and run the tests it touches again.

## P22 · A motion video loses its music when the voice stops

A fault in the product, found by the Scout and described with its figures in `ready.md` on `claude/sprint-12-scout`
("For `addons/`", 1): in `addons/modal/cutroom/scripts/motionkit/sound.py`, the filter that lowers the music under the
voice ends with the voice, so the rest of the video is silent. Whoever makes a motion video with a voice and music gets
that ending. Reproduce it, repair it, and add a test that fails on the old code. If you have time, faults 2 to 5 of the
same list, each in its own commit. Done: in `ready.md` with the four answers.

## P21 · The price beside Generate

Bug 8 of the tester's list: seven pages say that a video's card shows its price, and the card shows it only once it is
opened. #148 left it out on purpose, so this is Gus's choice. Prepare it so that a yes is enough: the price beside
Generate on the closed card in `studio/take/TakeCard.tsx`, in its own commit, with a picture before and after at 390 and
1366 wide. Look first whether another branch is changing that file.

## P20 · Videos on `/text-to-animation/`

When `pages/text-to-animation.md` has a pass (G10). Its two corrected lines about cost come first and in their own
commit, since the page now lets a reader think that free credits make a motion-graphics video. Then the videos:
posters first, nothing heavy before the person presses play.

## P23 · The demo asks where the product does not

Bug 9: `studio/demoMovie.ts` stops to ask before it starts a cloud machine, and by the code the product does not. Make
the demo do what the product does. If the file is among those another session is changing, write down the change and
leave it.

## P24 · "Show on screen", big enough for a thumb

The rest of bug 5: the link in the chat is 16 pixels tall on a phone.

## P19 · Shorten the pricing page

19,700 pixels at 390 wide, and the text repeats the cards that now stand above it. Take out what the cards say, keep
the answers. Text only, in its own commit.

## Delivered or closed

- **P01** to **P18**: done. **P07** is live; the rest wait for Gus as pull requests A to M of `ready.md`.
