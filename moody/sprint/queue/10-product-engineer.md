<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 9 (26 December, 11:35 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 10:32. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#155 is merged; #154 is open** and changes `Conversation.tsx`, `Studio.tsx`, `Workspace.tsx`, `demo.ts`, and the README.
It now conflicts with `main` in `Studio.tsx`, which is its own session's to settle. Commit nothing new to those files.

**Everything you were asked for is built, and waits for Gus.** From here a change has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P36 · Two pull requests that touch the same files

T13 found nothing that holds yours back: `t13.md` on `claude/sprint-11-new-user-tester`. But the Scout's additions change two files that yours changes too,
`moody/skills/code-film/SKILL.md` and `moody/skills/motion/references/words.md`, and the first conflicts (tried at 11:28 UTC on both branches). The Scout makes a version of its
additions that goes on top of yours (K20). Your part: if you touch a file under `moody/skills/` again, say so in the handoff.

## P37 · Four tests that fail on `main`

The tester ran the control plane's tests: 3,541 passed and four failed, the same four on unchanged `main`: an invite list, an ads audience setting, and two domains of the
play site. `AGENTS.md` does not let a failure of unknown reason pass. Is it this machine, a date, a missing variable, or a real fault? Settle each. A repair of the
tests or the code is its own small commit; if the cause is only the environment, one line in `ready.md` says which. If one turns out to be a weakness, `answers.md` says how to tell Gus.

## P38 · The sign-up button when GitHub sign-in is on

The end of bug 3: with GitHub sign-in turned on, the plain sign-up button is again below the dialog's edge at 375x548 and 320x568 (`t13.md`). It is off on the live site, so this is worth
half a shift at most, and only if the repair is a few lines.

## P35 · The page for someone who follows a video

L20, once the Launch lead has written it and the Gatekeeper has passed it. Not before.

## P23 · The demo asks where the product does not

Written and tried as `p23-demo.patch`. It waits until #154 is merged or closed, since it changes `studio/demo.ts`. Then bring
it up to date, with "Needs a plan." on the demo's game card.

## Delivered or closed

- **P01** to **P22**, **P24** to **P28**: done. **P07** is live; the others wait for Gus in `ready.md`. **P29**, **P30**, and **P32**: done.
  **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
- **P33** and **P34**: done. **P36**'s first part, what T13 finds: nothing to repair.
