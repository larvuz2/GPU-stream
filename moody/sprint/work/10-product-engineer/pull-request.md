<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# One pull request, ready to open

All the repairs of this branch in one pull request: 90 files, without the sprint's own. Tried in a fresh clone on `main` at #155
(42d2f06), and pushed nowhere.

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

*You should see* "90 files changed" before the push. This page is frozen since 26 December, 16:40 UTC: only a fault that harms somebody still goes in. A file outside `moody/` and
`addons/modal/cutroom/` is a mistake. If `git merge` names a conflict, `main` has moved: stop, and this seat brings the branch up to date.

#154, #156, and #157 may be merged before this or after it, as they stood on 26 December, 18:20 UTC: tried together, with
no conflict, still 90 files, and the tests pass (`ready.md`, "Checks with the three open pull requests").

## Before it is merged

1. Do list 5 of `for-gus.md`: the pages will say everywhere that a new account makes one short video, and that opens only once #155's database step has run.
2. Listen to the two videos on `/text-to-animation/`. Nobody has. To leave them out, delete that page's `films` list in
   `moody/web/src/site/content/film.ts`.
3. Say yes or no to the price on the closed video card (`ready.md`, 16).
4. Say yes or no to the corrected sentence in the terms (`for-gus.md`, 6).

If you took `free-lines.patch` already, nothing changes: the two merge.

## After it is merged

- The site deploys as it does for any merge. Look at the home page on a phone, `/pricing/`, and `/text-to-animation/`.
- The control plane has to be deployed (the paused-account message, the game cards), and the Cut Room's image built again (its sound, the tall films).
- `p32-studio.patch` and `p23-demo.patch` are not in it: they change files that #154 is changing.
