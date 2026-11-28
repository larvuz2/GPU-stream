-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Engines that run in the person's own browser tab, as the event log carries them.
--
-- An app with a build for the browser runs inside the project's page, with no
-- session, no Sandbox, and no credits, so nothing of it is a row of
-- `sessions`. The agent's tools run on the server and reach it through the
-- log the page already polls: a tool writes a `browser_request`, a page takes
-- it with a `browser_claim` and answers it with a `browser_result`, and a page
-- says what its engine is with a `browser_state`, whose newest per app is what
-- the agent knows of that engine (`moody/control/browser.py`).
--
-- A project may be open in several tabs, each reading the same log, and a
-- request must run in one of them and be answered once. The control plane
-- checks before it writes either event, and two requests that both passed the
-- check are decided here: one claim and one result per request of a project,
-- by a unique index each, so the insert that lands second is refused and its
-- sender reads who was first. The same index is what a waiting tool's two
-- reads a second are answered from. The agent claims a request no page took
-- in time under a name of its own, through the same index, which is what
-- keeps a page that arrives late from running it.
--
-- The newest state of an app's engine is read at the start of every turn, so
-- those events have an index of their own, by project and app, newest last.
--
-- The rule of the first migration holds: only the control plane reaches the
-- table, with the service role.

alter table public.project_events drop constraint project_events_kind_check;
alter table public.project_events add constraint project_events_kind_check check (kind in (
    'user_message', 'text', 'thinking', 'tool_start', 'tool_end', 'ask', 'plan', 'library', 'engine', 'screen',
    'preview', 'agent', 'approval', 'approval_result', 'ui', 'usage', 'turn_end', 'error',
    'browser_request', 'browser_claim', 'browser_result', 'browser_state'
));

create unique index project_events_browser_claim on public.project_events (project_id, (data ->> 'request'))
    where kind = 'browser_claim';
create unique index project_events_browser_result on public.project_events (project_id, (data ->> 'request'))
    where kind = 'browser_result';
create index project_events_browser_state on public.project_events (project_id, (data ->> 'app'), id)
    where kind = 'browser_state';
