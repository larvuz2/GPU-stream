-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The instant sketch drawn beside a message's turn (`moody/control/sketching.py`).
--
-- The log takes the event kind `sketch`. `sketches` holds one row for each
-- message that was looked at for one: what it cost Moody, which the operator's
-- reports add to what the account's generations cost, and whether there was
-- anything to draw, which is what counts toward the caps of a project and of an
-- account a day (`moody_sketch_admit`). A signed-out visitor's sketch waits in
-- its reply's row (`guest_replies.sketch`), inside the reply's admission, and
-- opens its frame in the project between their words and the reply when that is
-- claimed (`moody_claim_guest_reply`).
--
-- The rule of the first migration holds: only the control plane reaches these
-- tables and functions, with the service role.

alter table public.project_events drop constraint project_events_kind_check;
alter table public.project_events add constraint project_events_kind_check check (kind in (
    'user_message', 'text', 'thinking', 'tool_start', 'tool_end', 'ask', 'plan', 'library', 'engine', 'screen',
    'preview', 'agent', 'approval', 'approval_result', 'ui', 'usage', 'turn_end', 'error',
    'browser_request', 'browser_claim', 'browser_result', 'browser_state', 'message_read', 'artifact', 'game',
    'unreal_handover', 'memory', 'away', 'schedule', 'sketch'
));

create table public.sketches (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.profiles (id) on delete cascade,
    -- Not a reference: what a deleted project's sketches cost is still the account's
    project_id uuid not null,
    drawn boolean not null default true,
    cost_usd numeric(12, 6) not null default 0 check (cost_usd >= 0),
    created_at timestamptz not null default now()
);

create index sketches_user on public.sketches (user_id, created_at);
create index sketches_project on public.sketches (project_id, created_at);
create index sketches_created on public.sketches (created_at);

alter table public.sketches enable row level security;
revoke all on public.sketches from anon, authenticated;
grant select, insert, update, delete on public.sketches to service_role;

alter table public.guest_replies add column sketch jsonb;

-- Admit the sketch of one message, returning its row's id, or nothing where the
-- project or the account has had its day's sketches. An account's admissions are
-- taken one at a time, so two at once cannot both fit under a cap with room for one.
create function public.moody_sketch_admit(p_user uuid, p_project uuid, p_project_cap integer, p_account_cap integer)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
    made uuid;
begin
    perform pg_advisory_xact_lock(hashtext('moody_sketch:' || p_user::text));
    if (select count(*) from sketches
        where project_id = p_project and drawn and created_at > now() - interval '1 day') >= p_project_cap then
        return null;
    end if;
    if (select count(*) from sketches
        where user_id = p_user and drawn and created_at > now() - interval '1 day') >= p_account_cap then
        return null;
    end if;
    insert into sketches (user_id, project_id) values (p_user, p_project) returning id into made;
    return made;
end;
$$;

revoke execute on function public.moody_sketch_admit(uuid, uuid, integer, integer) from public, anon, authenticated;
grant execute on function public.moody_sketch_admit(uuid, uuid, integer, integer) to service_role;

-- Claim a finished guest reply as the guest replies' migration has it, with the
-- frame of the reply's sketch between the visitor's words and the reply, where
-- the page drew it. The control plane keeps the picture and then says so under
-- the same id, which the page shows at the frame's place.
create or replace function public.moody_claim_guest_reply(p_id uuid, p_secret_hash text, p_user uuid, p_project uuid)
returns public.guest_replies
language plpgsql
security definer
set search_path = public
as $$
declare
    claimed public.guest_replies;
begin
    if not exists (select 1 from projects where id = p_project and user_id = p_user) then
        raise exception 'guest_reply_gone';
    end if;
    select * into claimed from guest_replies
    where id = p_id and secret_hash = p_secret_hash and expires_at > now()
    for update;
    if not found or claimed.status = 'failed' then
        raise exception 'guest_reply_gone';
    end if;
    if claimed.status = 'writing' then
        raise exception 'guest_reply_writing';
    end if;
    delete from guest_replies where id = p_id;
    insert into project_events (project_id, turn_id, kind, data)
    values (p_project, null, 'user_message', jsonb_build_object('text', claimed.prompt));
    if claimed.sketch is not null then
        insert into project_events (project_id, turn_id, kind, data)
        values (p_project, null, 'sketch', (claimed.sketch - 'url') || jsonb_build_object('state', 'drawing'));
    end if;
    insert into project_events (project_id, turn_id, kind, data)
    values (p_project, null, 'text', jsonb_build_object('text', claimed.reply));
    return claimed;
end;
$$;
