-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The kinds of event the log takes: every kind the control plane and these
-- functions write, among them `artifact`, the page the `artifact` tool
-- publishes, and `game`, a Three.js game's manifest, whose newest is the
-- game's state (`game.py`).
--
-- A game keeps no table of its own: its character and its tuning are one
-- payload, written whole on every change with a `rev` one higher, and the
-- page applies the highest it has seen. The control plane reads a project's
-- newest `game` event, which an index of those events alone answers however
-- long the rest of the log grows.

alter table public.project_events drop constraint project_events_kind_check;
alter table public.project_events add constraint project_events_kind_check check (kind in (
    'user_message', 'text', 'thinking', 'tool_start', 'tool_end', 'ask', 'plan', 'library', 'engine', 'screen',
    'preview', 'agent', 'approval', 'approval_result', 'ui', 'usage', 'turn_end', 'error',
    'browser_request', 'browser_claim', 'browser_result', 'browser_state', 'message_read', 'artifact', 'game'
));

create index project_events_game on public.project_events (project_id, id) where kind = 'game';
