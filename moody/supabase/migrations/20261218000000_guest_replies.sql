-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A signed-out visitor's first reply, kept for an hour until a new account claims it.
--
-- The site answers the first prompt a visitor types before they sign in: one
-- short reply, with no tools, written by the deployment's default model
-- (`moody/control/guest.py`). The reply is kept here, under an id and the hash
-- of a secret only the visitor's page holds, so that a sign-in that leaves the
-- page (Google's, or an email link opened later) still finds it. Signing in
-- claims it: the new project's log starts with the visitor's words and the
-- reply, and the row is gone.
--
-- What bounds it is decided here, in one transaction, so every container of
-- the control plane shares the counts: replies per network an hour and a day,
-- and dollars a day across everyone (`moody_guest_admit`). A network is the
-- control plane's keyed hash of the visitor's address (an IPv6 address by its
-- /64), never the address itself. An admission is reserved at the most the
-- reply can cost and settled to what it did cost (`moody_guest_spent`), so
-- replies being written at once can never together pass the dollar cap.
-- Admissions outlive their replies, which last an hour, so a day's counts hold
-- after the replies are claimed or gone; both are deleted by the control
-- plane's upkeep (`moody_guest_purge`).
--
-- The rule of the first migration holds: only the control plane reaches these
-- tables and functions, with the service role.

create table public.guest_replies (
    id uuid primary key default gen_random_uuid(),
    -- SHA-256 of the secret the visitor's page holds, hex
    secret_hash text not null,
    prompt text not null check (char_length(prompt) between 1 and 2000),
    discipline text not null default '',
    format text not null default '',
    reply text not null default '',
    status text not null default 'writing' check (status in ('writing', 'done', 'failed')),
    created_at timestamptz not null default now(),
    expires_at timestamptz not null default now() + interval '1 hour'
);

create table public.guest_admissions (
    -- The reply's id, which outlives the reply
    id uuid primary key,
    -- The control plane's keyed hash of the visitor's network
    network text not null,
    -- Reserved at the most the reply can cost, then what it did cost
    cost_usd numeric(12, 6) not null default 0 check (cost_usd >= 0),
    admitted_at timestamptz not null default now()
);

create index guest_admissions_network on public.guest_admissions (network, admitted_at);
create index guest_admissions_admitted on public.guest_admissions (admitted_at);

alter table public.guest_replies enable row level security;
alter table public.guest_admissions enable row level security;

-- Admit one guest reply, or refuse it at a cap: `guest_network_hour`,
-- `guest_network_day` (replies from the network in the last hour and day), or
-- `guest_day_spend` (dollars across everyone in the last day, the reserve of
-- this reply included). Admissions are taken one at a time, so two at once
-- cannot both fit under a cap that has room for one.
create function public.moody_guest_admit(
    p_network text, p_secret_hash text, p_prompt text, p_discipline text, p_format text,
    p_hour_cap integer, p_day_cap integer, p_day_usd numeric, p_reserve_usd numeric
)
returns public.guest_replies
language plpgsql
security definer
set search_path = public
as $$
declare
    made public.guest_replies;
begin
    perform pg_advisory_xact_lock(hashtext('moody_guest_admit'));
    if (select count(*) from guest_admissions
        where network = p_network and admitted_at > now() - interval '1 hour') >= p_hour_cap then
        raise exception 'guest_network_hour';
    end if;
    if (select count(*) from guest_admissions
        where network = p_network and admitted_at > now() - interval '1 day') >= p_day_cap then
        raise exception 'guest_network_day';
    end if;
    if (select coalesce(sum(cost_usd), 0) from guest_admissions
        where admitted_at > now() - interval '1 day') + p_reserve_usd > p_day_usd then
        raise exception 'guest_day_spend';
    end if;
    insert into guest_replies (secret_hash, prompt, discipline, format)
    values (p_secret_hash, p_prompt, coalesce(p_discipline, ''), coalesce(p_format, ''))
    returning * into made;
    insert into guest_admissions (id, network, cost_usd) values (made.id, p_network, p_reserve_usd);
    return made;
end;
$$;

-- Settle an admission to what its reply cost.
create function public.moody_guest_spent(p_id uuid, p_usd numeric)
returns void
language sql
security definer
set search_path = public
as $$
    update guest_admissions set cost_usd = greatest(p_usd, 0) where id = p_id;
$$;

-- Claim a finished guest reply into a project of the account that claims it:
-- the visitor's words and the reply become the project's first two events,
-- with no turn, and the reply is deleted, so it is claimed once. Refused with
-- `guest_reply_writing` while it is still being written, and with
-- `guest_reply_gone` for a wrong secret, an expired or failed reply, one
-- already claimed, or a project that is not the account's.
create function public.moody_claim_guest_reply(p_id uuid, p_secret_hash text, p_user uuid, p_project uuid)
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
    values (p_project, null, 'user_message', jsonb_build_object('text', claimed.prompt)),
           (p_project, null, 'text', jsonb_build_object('text', claimed.reply));
    return claimed;
end;
$$;

-- Delete the replies past their hour and the admissions past the day they count in.
create function public.moody_guest_purge()
returns integer
language plpgsql
security definer
set search_path = public
as $$
declare
    replies integer;
    admissions integer;
begin
    delete from guest_replies where expires_at <= now();
    get diagnostics replies = row_count;
    delete from guest_admissions where admitted_at <= now() - interval '2 days';
    get diagnostics admissions = row_count;
    return replies + admissions;
end;
$$;

revoke execute on function public.moody_guest_admit(text, text, text, text, text, integer, integer, numeric, numeric)
    from public, anon, authenticated;
revoke execute on function public.moody_guest_spent(uuid, numeric) from public, anon, authenticated;
revoke execute on function public.moody_claim_guest_reply(uuid, text, uuid, uuid) from public, anon, authenticated;
revoke execute on function public.moody_guest_purge() from public, anon, authenticated;
grant execute on function public.moody_guest_admit(text, text, text, text, text, integer, integer, numeric, numeric)
    to service_role;
grant execute on function public.moody_guest_spent(uuid, numeric) to service_role;
grant execute on function public.moody_claim_guest_reply(uuid, text, uuid, uuid) to service_role;
grant execute on function public.moody_guest_purge() to service_role;
