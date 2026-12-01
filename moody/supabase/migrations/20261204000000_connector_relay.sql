-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- What the connector relay (`relay.py`) counts and remembers. A machine, and
-- the agent's own `connector_call`, reach a connected service (treg, fal,
-- ElevenLabs) with Moody's credential, never holding it, so every account's
-- requests go to the one account Moody holds with each service. These tables
-- are what keeps that account shared safely between people:
--
-- - `connector_usage` counts one machine's calls and spend on one connector,
--   which its per-machine limits are read against.
-- - `connector_daily` counts one account's calls and spend on one connector in
--   one day (UTC), machines and agent together, which its daily limits are
--   read against.
-- - `connector_resources` names the account that made something durable on a
--   connector (a cloned voice), so another account's requests never reach it.
--
-- Spend is in millionths of a dollar, as a service reports it; a service that
-- reports none counts calls alone. Only the service role reaches any of it.

create table if not exists public.connector_usage (
    session_id uuid not null references public.sessions (id) on delete cascade,
    connector text not null,
    calls integer not null default 0,
    spend_micro bigint not null default 0,
    primary key (session_id, connector)
);

create table if not exists public.connector_daily (
    user_id uuid not null references public.profiles (id) on delete cascade,
    connector text not null,
    day date not null,
    calls integer not null default 0,
    spend_micro bigint not null default 0,
    primary key (user_id, connector, day)
);

create table if not exists public.connector_resources (
    connector text not null,
    resource_id text not null,
    user_id uuid not null references public.profiles (id) on delete cascade,
    project_id uuid references public.projects (id) on delete set null,
    kind text not null default '',
    created_at timestamptz not null default now(),
    primary key (connector, resource_id)
);
create index if not exists connector_resources_user on public.connector_resources (user_id);

alter table public.connector_usage enable row level security;
alter table public.connector_daily enable row level security;
alter table public.connector_resources enable row level security;

-- Counts one call before it is sent, where the limits leave room for it, and
-- returns the totals with whether it was allowed. Taking both rows' locks in
-- one function is what keeps two calls at once from both passing the last
-- place. A null session is the agent's own call, counted against the day
-- alone; a null limit is none.
create or replace function public.moody_connector_reserve(
    p_user uuid,
    p_connector text,
    p_session uuid,
    p_calls_most integer,
    p_spend_most_micro bigint,
    p_day_calls_most integer,
    p_day_spend_most_micro bigint
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    today date := (now() at time zone 'utc')::date;
    daily connector_daily%rowtype;
    used connector_usage%rowtype;
    allowed boolean;
begin
    insert into connector_daily (user_id, connector, day) values (p_user, p_connector, today) on conflict do nothing;
    select * into daily from connector_daily where user_id = p_user and connector = p_connector and day = today for update;
    if p_session is not null then
        insert into connector_usage (session_id, connector) values (p_session, p_connector) on conflict do nothing;
        select * into used from connector_usage where session_id = p_session and connector = p_connector for update;
    end if;
    allowed := (p_day_calls_most is null or daily.calls < p_day_calls_most)
        and (p_day_spend_most_micro is null or daily.spend_micro < p_day_spend_most_micro)
        and (p_session is null or p_calls_most is null or used.calls < p_calls_most)
        and (p_session is null or p_spend_most_micro is null or used.spend_micro < p_spend_most_micro);
    if allowed then
        update connector_daily set calls = calls + 1
        where user_id = p_user and connector = p_connector and day = today
        returning * into daily;
        if p_session is not null then
            update connector_usage set calls = calls + 1
            where session_id = p_session and connector = p_connector
            returning * into used;
        end if;
    end if;
    return jsonb_build_object(
        'allowed', allowed,
        'calls', coalesce(used.calls, 0),
        'spend_micro', coalesce(used.spend_micro, 0),
        'day_calls', daily.calls,
        'day_spend_micro', daily.spend_micro
    );
end;
$$;

-- Adds what a call spent, as its service reported it, to its machine and its
-- account's day. A refund (a negative cost) counts as nothing.
create or replace function public.moody_connector_spent(p_user uuid, p_connector text, p_session uuid, p_micro bigint)
returns void
language plpgsql
security definer
set search_path = public
as $$
declare
    today date := (now() at time zone 'utc')::date;
begin
    insert into connector_daily (user_id, connector, day, spend_micro)
    values (p_user, p_connector, today, greatest(p_micro, 0))
    on conflict (user_id, connector, day) do update set spend_micro = connector_daily.spend_micro + excluded.spend_micro;
    if p_session is not null then
        insert into connector_usage (session_id, connector, spend_micro)
        values (p_session, p_connector, greatest(p_micro, 0))
        on conflict (session_id, connector) do update set spend_micro = connector_usage.spend_micro + excluded.spend_micro;
    end if;
end;
$$;

-- A machine's totals on one connector, and its account's for the day, counting nothing.
create or replace function public.moody_connector_totals(p_user uuid, p_connector text, p_session uuid)
returns jsonb
language sql
stable
security definer
set search_path = public
as $$
    select jsonb_build_object(
        'calls', coalesce((select calls from connector_usage where session_id = p_session and connector = p_connector), 0),
        'spend_micro', coalesce((select spend_micro from connector_usage where session_id = p_session and connector = p_connector), 0),
        'day_calls', coalesce((select calls from connector_daily
            where user_id = p_user and connector = p_connector and day = (now() at time zone 'utc')::date), 0),
        'day_spend_micro', coalesce((select spend_micro from connector_daily
            where user_id = p_user and connector = p_connector and day = (now() at time zone 'utc')::date), 0)
    );
$$;

-- Records that an account made a resource on a connector, and returns the
-- account that owns it: the first to record an id keeps it.
create or replace function public.moody_connector_own(
    p_connector text, p_resource text, p_user uuid, p_project uuid, p_kind text
)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
    owner uuid;
begin
    insert into connector_resources (connector, resource_id, user_id, project_id, kind)
    values (p_connector, p_resource, p_user, p_project, coalesce(p_kind, ''))
    on conflict (connector, resource_id) do nothing;
    select user_id into owner from connector_resources where connector = p_connector and resource_id = p_resource;
    return owner;
end;
$$;

-- The accounts that own any of the given resources of a connector; an id no account made is not listed.
create or replace function public.moody_connector_owners(p_connector text, p_resources text[])
returns table (resource_id text, user_id uuid)
language sql
stable
security definer
set search_path = public
as $$
    select resource_id, user_id from connector_resources
    where connector = p_connector and resource_id = any (p_resources);
$$;

revoke execute on function public.moody_connector_reserve(uuid, text, uuid, integer, bigint, integer, bigint) from public, anon, authenticated;
revoke execute on function public.moody_connector_spent(uuid, text, uuid, bigint) from public, anon, authenticated;
revoke execute on function public.moody_connector_totals(uuid, text, uuid) from public, anon, authenticated;
revoke execute on function public.moody_connector_own(text, text, uuid, uuid, text) from public, anon, authenticated;
revoke execute on function public.moody_connector_owners(text, text[]) from public, anon, authenticated;
grant execute on function public.moody_connector_reserve(uuid, text, uuid, integer, bigint, integer, bigint) to service_role;
grant execute on function public.moody_connector_spent(uuid, text, uuid, bigint) to service_role;
grant execute on function public.moody_connector_totals(uuid, text, uuid) to service_role;
grant execute on function public.moody_connector_own(text, text, uuid, uuid, text) to service_role;
grant execute on function public.moody_connector_owners(text, text[]) to service_role;
