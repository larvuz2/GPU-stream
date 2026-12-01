-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The turn the studio starts when a project is linked to a repository.
--
-- Linking a repository (`Sessions.link_repo`) starts a short turn of the
-- agent's, in which it looks at the repository and says briefly what it is
-- (`Sessions.introduce_repo`). The turn begins as any does (`moody_begin_turn`),
-- with the studio's note to the agent as its `user_message`, which also names
-- the repository (`linked`), so the page shows that message as a line saying
-- the repository was linked rather than words the person wrote. Like
-- `moody_begin_turn`, it refuses with `turn_running` while a turn of the
-- project runs, and then no turn starts.
--
-- The rule of the first migration holds: only the control plane reaches the
-- function, with the service role.

create function public.moody_begin_linked_turn(
    p_project uuid, p_user uuid, p_text text, p_repo text, p_stale_seconds integer
)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
    turn uuid;
begin
    turn := moody_begin_turn(p_project, p_user, p_text, p_stale_seconds);
    update project_events
    set data = data || jsonb_build_object('linked', p_repo)
    where project_id = p_project and turn_id = turn and kind = 'user_message';
    return turn;
end;
$$;

revoke execute on function public.moody_begin_linked_turn(uuid, uuid, text, text, integer) from public, anon, authenticated;
grant execute on function public.moody_begin_linked_turn(uuid, uuid, text, text, integer) to service_role;
