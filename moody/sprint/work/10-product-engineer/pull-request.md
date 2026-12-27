<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# One pull request, ready to open

All the repairs of this branch in one pull request: 102 files, without the sprint's own. Tried in a separate worktree on `main` at
f6434bf, and pushed nowhere.

**Three things of the sprint stay out**, not one: `moody/sprint/`, `.claude/settings.json` (it forbids tools to these sessions, and would do
so to yours), and `moody/marketing/ads/split-chat/`, an advertisement the sprint's branch started with.

```sh
git clone --filter=blob:none https://github.com/larvuz2/gpu-stream moody-fixes && cd moody-fixes
git switch -c claude/launch-fixes origin/main
git merge --squash origin/claude/sprint-10-product-engineer
git rm -rfq moody/sprint moody/marketing/ads/split-chat
git restore --source=origin/main --staged --worktree .claude
git commit -m "Moody: what the site promises is what a new account gets, and the Cut Room's sound and tall films"
git diff --stat origin/main | tail -1
git push -u origin claude/launch-fixes
git show origin/claude/sprint-10-product-engineer:moody/sprint/work/10-product-engineer/pull-request-body.md > ../body.md
gh pr create --base main --title "Moody: what the site promises is what a new account gets" --body-file ../body.md
```

*You should see* "102 files changed" before the push. A file outside `moody/` and `addons/modal/cutroom/` is a mistake. If `git merge` names
a conflict, `main` has moved: stop, and this seat brings the branch up to date.

#159 (sketches, game blocks) clashed with this branch in one import of `GuestStudio.tsx`; that is settled in the branch, and the commands above meet
no conflict. #160 (engine screens), #161 (the card that asks about a scheduled task), and #162 (a series of posts agreed once) are in the branch too, and met none. 9212e77 (a free
account's glimpse) clashed in three files; that is settled in the branch as well.

Tried on this branch with `main` at f6434bf in it: the site builds, types, lint, and all 45 web test files pass, and so do all of `moody/control` and `moody/catalog`
(3,872 passed, 196 skipped). In the demo's `?demo=schedule-ask` and `?demo=schedule-series`, at 1440x900 and 390x664, the card was answered with "Activate" and the tasks went live.
With `main` at #160 in it, and not run again since `main` changed nothing there: `addons/modal` without the Cut Room (385 passed, 64 skipped, most for want of Blender), and the Cut Room (676 passed, 6 skipped: fonts,
icons, and a library only its image has).
A visitor's page was looked at in Chromium at 390x664, 320x568, and 1366x768 in the demo: the sketch, the reply, then the sign-in with its button in view.

## Before it is merged

1. Do list 5 of `for-gus.md`: the pages will say everywhere that a new account gets a few seconds of video, and that opens only once #155's database step has run.
2. Listen to the two videos on `/text-to-animation/`. Nobody has. To leave them out, delete that page's `films` list in
   `moody/web/src/site/content/film.ts`.
3. Say yes or no to the price on the closed video card (`ready.md`, 16).
4. Say yes or no to the corrected sentence in the terms (`for-gus.md`, 6).

If you took `free-lines.patch` already (as made again on 27 December, 17:55 UTC), nothing changes: the two merge.

## After it is merged

- The site deploys as it does for any merge. Look at the home page on a phone, `/pricing/`, and `/text-to-animation/`.
- The control plane has to be deployed (the paused-account message, the game cards), and the Cut Room's image built again (its sound, the tall films). #160 changed
  that image too, so one build after this merge serves both.
