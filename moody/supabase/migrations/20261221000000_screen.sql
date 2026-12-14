-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Where on an edit's timeline the person was looking as they wrote.
--
-- The page sends, beside a message's words, where its Screen's playhead stood
-- on a Cut Room edit's timeline: `{"timeline": <edit>, "at": <seconds>,
-- "shot": <id> | null}` (`p_screen`), which the control plane has checked and
-- bounded (`timeline.screen_of`). The message's `user_message` keeps it as
-- `screen`, whether it starts a turn or is queued under the turn that runs, so
-- the agent's turn and every later reading of the log find the same context. A
-- turn that opens with messages an earlier turn left unread (`moody_next_turn`)
-- keeps the screen of the newest of them that has one, since that is where the
-- person was looking last. Otherwise each function is as the one it replaces,
-- its lock of the project's row included.
--
-- `moody_send_message` takes a new argument, so the function it replaces is
-- dropped. `moody_begin_turn` is left as it is: the screen of a message that
-- starts a turn is added to the event it wrote, as `moody_begin_linked_turn`
-- adds the repository.
--
-- The rule of the first migration holds: only the control plane reaches the
-- functions, with the service role.

drop function public.moody_send_message(uuid, uuid, text, integer, jsonb, text, jsonb);

create function public.moody_send_message(
    p_project uuid, p_user uuid, p_text text, p_stale_seconds integer, p_ui jsonb default null,
    p_priority text default 'next', p_attachments jsonb default null, p_screen jsonb default null
)
returns jsonb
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
    if p_ui is null and project.turn_id is not null
        and project.turn_seen_at > now() - make_interval(secs => p_stale_seconds) then
        insert into project_events (project_id, turn_id, kind, data)
        values (p_project, project.turn_id, 'user_message',
                jsonb_build_object('text', p_text, 'queued', true, 'priority', p_priority)
                || case when project.stop_requested then '{"after_stop": true}'::jsonb else '{}'::jsonb end
                || case when p_attachments is null or jsonb_array_length(p_attachments) = 0 then '{}'::jsonb
                        else jsonb_build_object('attachments', p_attachments) end
                || case when p_screen is null then '{}'::jsonb else jsonb_build_object('screen', p_screen) end);
        return jsonb_build_object('turn_id', project.turn_id, 'queued', true);
    end if;
    turn := moody_begin_turn(p_project, p_user, p_text, p_stale_seconds, p_ui, p_attachments);
    if p_screen is not null then
        update project_events
        set data = data || jsonb_build_object('screen', p_screen)
        where project_id = p_project and turn_id = turn and kind = 'user_message';
    end if;
    return jsonb_build_object('turn_id', turn, 'queued', false);
end;
$$;

-- As the function it replaces, and the turn it starts keeps the screen of the
-- newest of the messages it opens with that has one.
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
    looked jsonb;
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
    select e.data -> 'screen'
    into looked
    from project_events e
    where e.project_id = p_project and e.id = any(waiting) and jsonb_typeof(e.data -> 'screen') = 'object'
    order by e.id desc
    limit 1;
    turn := gen_random_uuid();
    update projects
    set turn_id = turn, turn_seen_at = now(), stop_requested = false, updated_at = now()
    where id = p_project;
    insert into project_events (project_id, turn_id, kind, data)
    values (p_project, turn, 'user_message',
            jsonb_build_object('text', words, 'messages', to_jsonb(waiting))
            || case when attached is null then '{}'::jsonb else jsonb_build_object('attachments', attached) end
            || case when looked is null then '{}'::jsonb else jsonb_build_object('screen', looked) end);
    return turn;
end;
$$;

revoke execute on function public.moody_send_message(uuid, uuid, text, integer, jsonb, text, jsonb, jsonb) from public, anon, authenticated;
grant execute on function public.moody_send_message(uuid, uuid, text, integer, jsonb, text, jsonb, jsonb) to service_role;
revoke execute on function public.moody_next_turn(uuid, uuid) from public, anon, authenticated;
grant execute on function public.moody_next_turn(uuid, uuid) to service_role;
