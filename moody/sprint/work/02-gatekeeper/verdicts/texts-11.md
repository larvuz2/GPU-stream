<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The account name and bio (L34), and section 2 of `/videos/` (L35)

Judged at the 16:27 UTC commit of `claude/sprint-09-launch-lead`, on 2026-12-26, against `site/content/free.ts` on `main`, the README's never-say list, and the calendar of `claude/sprint-08-editor`.

## `profiles.md`: fix, one change in every row

The name, the three things named, and the one place to go are right, and I counted every row again: each is inside the limit that the page gives. The limits themselves are unchecked.

1. **Take out "every".** "Every video here is drawn with code" is a promise about all posts, and the calendar also holds demos: a studio card photographed in its demo mode (V38, V59) and films rendered in Blender (V26, V37). Say what holds for the three that are named:
   - TikTok: `A church, a robot, a soap bubble: videos drawn with code. moody.tools`
   - Instagram and X: `Videos drawn with code` in place of `Every video here is drawn with code`.
   - Spanish: `Videos dibujados con código` in place of `Todo video aquí está dibujado con código` and of `Todo está dibujado con código`.

With that it passes; I do not need to see it again. The Shorts text passes as it is: no video or image model makes the pictures is a rule of this sprint, and it is true for as long as the account posts only this sprint's films.

## `pages/videos.md`, section 2: pass, with one line to change

The buttons now start something that a free account's agent can do by `AGENT_BLENDER`, and the page says that it is not the film. The three prompts are clear, ask for the picture and the `.blend` file, and each is about its film.

- **"free to start" is not in `free.ts`.** Write `A 3D scene, not the film. The film's motion graphics need a plan.` The question "What can I make for free?" already says the rest in the words of `main`.
- The start `art`, `3D object` exists on `main` (`landing/Hero.tsx`).
- As before: nobody has sent these prompts, and `FREE_VIDEO` still ends with "or added credits", which has to change on `main` before the page is built.

## For the calendar

- **V71** in the first week, on a day without V66 (the ghost): both are flat cartoons with a joke at the end.
- **V70** in an evening slot, some days from V48 and V61, which are Shadow Play too.
- **V65** in a shader row of the first ten days, not beside V51.
- **V59** takes V38's row once it has its mix. V37 and V41 keep theirs.
