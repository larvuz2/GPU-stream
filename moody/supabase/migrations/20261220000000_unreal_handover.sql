-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- An Unreal project's switch of machines, or null until its first: `{state,
-- to, from_engine_id, engine_id, tier, started, ended, error}`, written by the
-- control plane alone (`Sessions.request_handover`, `Sessions.run_handover`).
--
-- A project has one open Unreal engine. It runs on a machine without a GPU,
-- where the editor has no picture, unless the person opens the Unreal Editor,
-- which replaces that machine with one that has a GPU; closing the editor
-- replaces it back. `to` is the picture the switch is toward (`stream`, the
-- editor's, or `board`, none), and `state` is `saving`, `stopping`,
-- `starting`, `opening`, and then `done` or `failed` with the sentence the
-- person reads in `error`. `started` stamps the switch, and only the job
-- holding it writes its steps, so of two at once one runs, as `web_build`'s
-- publish does. Only the service role reads or writes it: row-level security
-- keeps every browser key out of `projects`, as before.
--
-- Each step is also an `unreal_handover` event in the project's log, with
-- the record whole, which is how the page follows a switch.

alter table public.projects add column unreal_handover jsonb
    check (
        unreal_handover is null
        or (
            jsonb_typeof(unreal_handover) = 'object'
            and unreal_handover ? 'state'
            and unreal_handover ? 'to'
            and unreal_handover->>'state' in ('saving', 'stopping', 'starting', 'opening', 'done', 'failed')
            and unreal_handover->>'to' in ('stream', 'board')
        )
    );

alter table public.project_events drop constraint project_events_kind_check;
alter table public.project_events add constraint project_events_kind_check check (kind in (
    'user_message', 'text', 'thinking', 'tool_start', 'tool_end', 'ask', 'plan', 'library', 'engine', 'screen',
    'preview', 'agent', 'approval', 'approval_result', 'ui', 'usage', 'turn_end', 'error',
    'browser_request', 'browser_claim', 'browser_result', 'browser_state', 'message_read', 'artifact', 'game',
    'unreal_handover'
));
