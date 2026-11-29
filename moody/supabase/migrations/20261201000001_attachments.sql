-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The files a message attaches, as the person's messages keep them.
--
-- A person attaches files to a message: the page keeps each as an entry of the
-- project's library first, and the message names them by their entries' IDs
-- (`p_attachments`, a JSON array of them), which the control plane has checked
-- are entries of the project (`Sessions.attached`). The message's
-- `user_message` keeps them as `attachments`, in the order given, whether it
-- starts a turn (`moody_begin_turn`) or is queued under the turn that runs
-- (`moody_send_message`), so the agent's turn and every later reading of the
-- log find the same files. A turn that opens with messages an earlier turn
-- left unread (`moody_next_turn`) keeps all their attachments, each once, in
-- the order the messages and their attachments were sent. An empty list is
-- kept as none. Otherwise each function is as the one it replaces, its lock of
-- the project's row included.
--
-- `moody_begin_turn` takes a new argument, so the function it replaces is
-- dropped, and the two that call it are written again here to call this one:
-- PL/pgSQL resolves a call when it runs, and they would otherwise send no
-- attachments.
--
-- The rule of the first migration holds: only the control plane reaches the
-- functions, with the service role.

drop function public.moody_begin_turn(uuid, uuid, text, integer, jsonb);

create function public.moody_begin_turn(
    p_project uuid, p_user uuid, p_text text, p_stale_seconds integer, p_ui jsonb default null,
    p_attachments jsonb default null
)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
    project public.projects;
    turn uuid;
begin
    select * into project from projects where id = p_project and user_id = p_user for update;
    if not found then
        raise exception 'no_project' using errcode = 'P0001';
    end if;
    if project.turn_id is not null then
        if project.turn_seen_at > now() - make_interval(secs => p_stale_seconds) then
            raise exception 'turn_running' using errcode = 'P0001';
        end if;
        insert into project_events (project_id, turn_id, kind, data) values
            (p_project, project.turn_id, 'error', jsonb_build_object('message', 'The previous turn stopped answering.')),
            (p_project, project.turn_id, 'turn_end', '{}'::jsonb);
    end if;
    turn := gen_random_uuid();
    update projects
    set turn_id = turn, turn_seen_at = now(), stop_requested = false, updated_at = now()
    where id = p_project;
    insert into project_events (project_id, turn_id, kind, data)
    values (p_project, turn, 'user_message',
            jsonb_build_object('text', p_text)
            || case when p_ui is null then '{}'::jsonb else jsonb_build_object('ui', p_ui) end
            || case when p_attachments is null or jsonb_array_length(p_attachments) = 0 then '{}'::jsonb
                    else jsonb_build_object('attachments', p_attachments) end);
    return turn;
end;
$$;

drop function public.moody_send_message(uuid, uuid, text, integer, jsonb, text);

create function public.moody_send_message(
    p_project uuid, p_user uuid, p_text text, p_stale_seconds integer, p_ui jsonb default null,
    p_priority text default 'next', p_attachments jsonb default null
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
                || case when project.stop_requested then '{"after_stop": true}'::jsonb else '{}'::jsonb end
                || case when p_attachments is null or jsonb_array_length(p_attachments) = 0 then '{}'::jsonb
                        else jsonb_build_object('attachments', p_attachments) end);
        return jsonb_build_object('turn_id', project.turn_id, 'queued', true);
    end if;
    return jsonb_build_object(
        'turn_id', moody_begin_turn(p_project, p_user, p_text, p_stale_seconds, p_ui, p_attachments), 'queued', false
    );
end;
$$;

-- As the function it replaces, and the turn it starts keeps the attachments of
-- the messages it opens with: each entry once, where it was first attached.
create or replace function public.moody_next_turn(p_project uuid, p_turn uuid)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
    project public.projects;
    waiting bigint[];
    words text;
    attached jsonb;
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
    select jsonb_agg(firsts.value order by firsts.at)
    into attached
    from (
        select a.value, min(array[e.id, a.place]) as at
        from project_events e
        cross join lateral jsonb_array_elements(coalesce(e.data -> 'attachments', '[]'::jsonb)) with ordinality as a(value, place)
        where e.project_id = p_project and e.id = any(waiting)
        group by a.value
    ) firsts;
    turn := gen_random_uuid();
    update projects
    set turn_id = turn, turn_seen_at = now(), stop_requested = false, updated_at = now()
    where id = p_project;
    insert into project_events (project_id, turn_id, kind, data)
    values (p_project, turn, 'user_message',
            jsonb_build_object('text', words, 'messages', to_jsonb(waiting))
            || case when attached is null then '{}'::jsonb else jsonb_build_object('attachments', attached) end);
    return turn;
end;
$$;

revoke execute on function public.moody_begin_turn(uuid, uuid, text, integer, jsonb, jsonb) from public, anon, authenticated;
grant execute on function public.moody_begin_turn(uuid, uuid, text, integer, jsonb, jsonb) to service_role;
revoke execute on function public.moody_send_message(uuid, uuid, text, integer, jsonb, text, jsonb) from public, anon, authenticated;
grant execute on function public.moody_send_message(uuid, uuid, text, integer, jsonb, text, jsonb) to service_role;
revoke execute on function public.moody_next_turn(uuid, uuid) from public, anon, authenticated;
grant execute on function public.moody_next_turn(uuid, uuid) to service_role;
