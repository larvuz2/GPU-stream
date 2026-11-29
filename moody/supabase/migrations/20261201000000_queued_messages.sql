-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Messages the person sends while the agent works.
--
-- A message sent while a turn of the project runs does not wait for it to end
-- (`moody_send_message`): it is a `user_message` of the running turn, marked
-- `queued`, with how soon the person wants it read (`priority`: `next`, at the
-- agent's next step, or `now`, cutting short what the agent is writing). The
-- turn's worker looks for such messages as it works, hands each to the model,
-- and records that with a `message_read` naming the message's event
-- (`moody/control/turn.py`). Events are appended and never changed, so a
-- queued message stays as it was sent. A message that locks in an interactive
-- card is never queued: a card that waits ends its turn, so one still running
-- has no card to lock in, and the message is refused as before.
--
-- A message the turn never read starts the next turn. The worker ends its turn
-- with `moody_next_turn` in place of `moody_end_turn`, which looks for unread
-- messages under the lock of the project's row that a message is queued under,
-- so a message either is queued before that look and starts the next turn, or
-- arrives once the turn has ended and starts a turn of its own: none is left
-- between the two. The next turn opens with them as one message: their words,
-- a blank line apart, and the events they were (`messages`), which that turn
-- records as read once it hands them to the model, so the page shows each where
-- it was sent rather than twice. A turn the person stopped hands on only what
-- they sent after asking it to stop (`after_stop`); what they had queued before
-- that is not read, which is what stopping it meant. A turn whose worker died
-- is closed by the next message as before, and what it left unread stays so.
--
-- The rule of the first migration holds: only the control plane reaches the
-- table and the functions, with the service role.

alter table public.project_events drop constraint project_events_kind_check;
alter table public.project_events add constraint project_events_kind_check check (kind in (
    'user_message', 'text', 'thinking', 'tool_start', 'tool_end', 'ask', 'plan', 'library', 'engine', 'screen',
    'preview', 'agent', 'approval', 'approval_result', 'ui', 'usage', 'turn_end', 'error',
    'browser_request', 'browser_claim', 'browser_result', 'browser_state', 'message_read'
));

-- The person's message: queued under the turn that is running and alive, or
-- the start of a turn (`moody_begin_turn`, whose refusals it keeps). Returns
-- `{turn_id, queued}`. A message that locks in a card is never queued, so one
-- sent while a turn runs is refused with `turn_running`.
create function public.moody_send_message(
    p_project uuid, p_user uuid, p_text text, p_stale_seconds integer, p_ui jsonb default null,
    p_priority text default 'next'
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    project public.projects;
begin
    select * into project from projects where id = p_project and user_id = p_user for update;
    if not found then
        raise exception 'no_project' using errcode = 'P0001';
    end if;
    if p_ui is null and project.turn_id is not null
        and project.turn_seen_at > now() - make_interval(secs => p_stale_seconds) then
        insert into project_events (project_id, turn_id, kind, data)
        values (p_project, project.turn_id, 'user_message',
                jsonb_build_object('text', p_text, 'queued', true, 'priority', p_priority)
                || case when project.stop_requested then '{"after_stop": true}'::jsonb else '{}'::jsonb end);
        return jsonb_build_object('turn_id', project.turn_id, 'queued', true);
    end if;
    return jsonb_build_object(
        'turn_id', moody_begin_turn(p_project, p_user, p_text, p_stale_seconds, p_ui), 'queued', false
    );
end;
$$;

-- Ends a turn as `moody_end_turn` does, and starts the next one where the turn
-- leaves messages it never read, opening with them; returns that turn's ID,
-- or null where none starts. Ending a turn that is no longer the project's
-- starts nothing.
create function public.moody_next_turn(p_project uuid, p_turn uuid)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
    project public.projects;
    waiting bigint[];
    words text;
    turn uuid;
begin
    select * into project from projects where id = p_project for update;
    if not found or project.turn_id is distinct from p_turn then
        return null;
    end if;
    select array_agg(e.id order by e.id), string_agg(e.data ->> 'text', E'\n\n' order by e.id)
    into waiting, words
    from project_events e
    where e.project_id = p_project and e.turn_id = p_turn and e.kind = 'user_message'
        and coalesce((e.data ->> 'queued')::boolean, false)
        and (not project.stop_requested or coalesce((e.data ->> 'after_stop')::boolean, false))
        and not exists (
            select 1 from project_events r
            where r.project_id = p_project and r.turn_id = p_turn and r.kind = 'message_read'
                and r.data ->> 'event_id' = e.id::text
        );
    perform moody_end_turn(p_project, p_turn);
    if waiting is null then
        return null;
    end if;
    turn := gen_random_uuid();
    update projects
    set turn_id = turn, turn_seen_at = now(), stop_requested = false, updated_at = now()
    where id = p_project;
    insert into project_events (project_id, turn_id, kind, data)
    values (p_project, turn, 'user_message', jsonb_build_object('text', words, 'messages', to_jsonb(waiting)));
    return turn;
end;
$$;

revoke execute on function public.moody_send_message(uuid, uuid, text, integer, jsonb, text) from public, anon, authenticated;
grant execute on function public.moody_send_message(uuid, uuid, text, integer, jsonb, text) to service_role;
revoke execute on function public.moody_next_turn(uuid, uuid) from public, anon, authenticated;
grant execute on function public.moody_next_turn(uuid, uuid) to service_role;
