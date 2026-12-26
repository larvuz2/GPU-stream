<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 3 (26 December, 05:31 UTC) against `main` (c9e5402), the handoffs of shift 3, and every verdict up to
05:27. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

Another session is changing `studio/Workspace.tsx`, `studio/Dashboard.tsx`, `studio/demo.ts`, `studio/ads/`,
`studio/growth/`, and `control/agent.py`; pull request #152 changes the skills `cinematic`, `movie`, `previs-film`,
`storytelling`, and `video`, and `control/approaches.json`. Change nothing there. If `main` has moved, merge it first.

## P16 · The four pages that passed since

`/ai-film-maker/`, `/blender-ai/`, `/text-to-cad/`, and `/ai-storyboard-generator/`, from the Launch lead's `pages/`
with the exact old and new text, and the second round of `verdicts/L04.md`. Two corrections come from that verdict:
`/blender-ai/` says "a plan or bought credits", and the storyboard page names no image model. "From $20 a month" uses
the constant. With the three you built, seven pages are ready where the sprint asked for six. Done: one commit, in
`ready.md` with the four answers.

## P17 · On a phone, return sends half a message

Bug 7 of the tester's list: `studio/Composer.tsx`, `landing/PromptBox.tsx`, and the hint in `studio/Conversation.tsx`.
On a touch screen, return adds a line, the arrow sends, and the hint says to tap an answer. Ask the browser about the
pointer, not the width: a narrow window on a laptop keeps Enter. The new hint needs its translations if the studio has
any.

## P18 · "Create account" on the smallest phones

What is left of bug 3: at 375x548 the button is still cut. If the form cannot fit, say in the sheet that it scrolls.

## P19 · Shorten the pricing page

19,700 pixels at 390 wide, and the text repeats the cards that now stand above it. Take out what the cards say, keep
the answers. Text only, in its own commit.

## P20 · Videos on `/text-to-animation/`

When the Launch lead's proposal (L13) has a pass (G10): posters first, nothing heavy before the person presses play.

## Delivered or closed

- **P01** to **P15**: done. **P07** is live; the rest wait for Gus as pull requests A to J of `ready.md`.
