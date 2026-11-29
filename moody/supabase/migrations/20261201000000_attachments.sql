-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The files a message attaches, as the turn's first event keeps them.
--
-- A person attaches files to a message: the page keeps each as an entry of the
-- project's library first, and the message names them by their entries' IDs
-- (`p_attachments`, a JSON array of them), which the control plane has checked
-- are entries of the project (`Sessions.attached`). The turn's `user_message`
-- keeps them as `attachments`, in the order given, so the agent's turn and
-- every later reading of the log find the same files. Otherwise as the function
-- it replaces.
--
-- The rule of the first migration holds: only the control plane reaches the
-- function, with the service role.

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

revoke execute on function public.moody_begin_turn(uuid, uuid, text, integer, jsonb, jsonb) from public, anon, authenticated;
grant execute on function public.moody_begin_turn(uuid, uuid, text, integer, jsonb, jsonb) to service_role;
