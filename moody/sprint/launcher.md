<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The launcher

Every hour the scheduled task "Moody sprint clock" wakes one standing session, which starts a fresh session titled
`Sprint launcher · <n>` with these steps and does nothing else. (A session a schedule starts by itself has no tools to
start others, so the standing one does.) The launcher decides nothing about the work, and it never reads what a seat or a
post wrote: it runs where keys are kept, and the seats do not. It stays on a branch made from `main`, since this branch's
`.claude/settings.json` takes away the tools that start sessions, and reads these files with `git show`.

1. **The switch.** Read `moody/sprint/launch.json` from the newest `origin/claude/epic-wozniak-o4tvfa`. If `enabled` is
   not `true`, or `starts` or `ends` is null, or it is before `starts`, say so and stop. If it is past
   `ends`, turn the scheduled task `clock_trigger_id` off (`update_trigger`, `enabled: false`), say the sprint is over,
   and stop.
2. **The ledger.** On branch `claude/sprint-launcher` (from `origin/main` the first time), `moody/sprint/ledger.json`
   maps each shift's session id to its seat and `cost_usd`. List this account's sessions whose titles begin `Sprint ` and
   refresh the cost of each unfinished one with `get_session` (`external_metadata.usage.cost_usd`). The launchers
   and the standing session count too. The cost is a record, not a cap: the sprint runs on Gus's Claude subscription and
   on nothing else. So read `external_metadata.rate_limit_info` of the sprint session updated last, and of this one: if
   `isUsingOverage` is true, or `status` is neither `allowed` nor `allowed_warning`, start nothing this hour, push the
   ledger, and say the subscription's limit was reached and when it resets (`resetsAt`). Leave the scheduled task on:
   the sprint goes on by itself after the reset, until `ends`.
3. **The seats.** For each seat, in order: if its last session is still running, skip it. Otherwise archive that last
   session and start the next with `create_session`:
   - `title`: `Sprint <seat> · <n>`, `n` counting that seat's shifts; `tags`: `["moody-sprint"]`
   - `environment_id`, `model` (the seat's), and `source_url` (`repository`) from `launch.json`
   - `source_revision`: `claude/sprint-<seat>` if that branch exists, else `base_branch`; `outcome_branch`:
     `claude/sprint-<seat>`
   - `prompt`: exactly `You are seat <seat> of the Moody sprint. First run git fetch
     origin claude/epic-wozniak-o4tvfa and read Gus's answers: git show FETCH_HEAD:moody/sprint/answers.md. They win over
     everything else. Then read moody/sprint/README.md and moody/sprint/briefs/<seat>.md, and work one shift as they say.`
   A seat whose last two sessions failed within five minutes is not started again: name it.
4. **The posts.** If `x_handles` is not empty and the newest file in `moody/sprint/x/` on `claude/sprint-launcher` is
   `x_every_hours` old, save the base branch's `moody/sprint/tools/read_x.sh` outside the checkout and run
   `sh read_x.sh moody/sprint/x <handles>` in it. Do not open what it wrote.
5. Commit and push `claude/sprint-launcher`, and end with one line: started, skipped, spent so far, hours left.
