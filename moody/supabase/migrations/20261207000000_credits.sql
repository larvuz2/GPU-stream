-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Credits in fractions, and every charge as what a thing cost plus its margin.
--
-- A balance, a ledger row, and what a session used are `numeric` to three
-- decimals, so a charge of a few tenths of a credit is taken exactly rather
-- than rounded to a whole one; a machine's rate is to four, since it is an
-- hourly price in whole credits divided by sixty.
--
-- Whatever Moody pays for on an account's behalf (a model's turn, a picture,
-- a connector's call) is charged by `moody_charge`: the credits the control
-- plane worked out from the cost and the item's margin, written to the ledger
-- under the item's id with the cost beside them and the project they were
-- spent in. A machine's minutes are charged as before, by the session
-- (`moody_charge_session`), under the item `compute`, which the ledger's
-- earlier `usage` rows become. As every debit is, a charge takes no more than
-- the balance holds: what could not be paid is not owed, and the control plane
-- refuses the next spend once the balance is gone. A charge that names a
-- reference already in the ledger takes nothing, so a call retried after a
-- lost answer is charged once.
--
-- The margin of each item is the catalog's default (`catalog.json`,
-- `margins`) unless a row of `margins` says otherwise; the admin's page writes
-- that row, and the control plane reads it. Like every table here, only the
-- control plane reaches it, with the service role.

alter table public.profiles alter column credits type numeric(14, 3);
alter table public.sessions alter column credits_used type numeric(14, 3);
alter table public.sessions alter column credits_per_minute type numeric(10, 4);
alter table public.credit_ledger alter column delta type numeric(14, 3);

alter table public.credit_ledger
    -- What the thing charged for cost Moody, in US dollars; none for a grant or a machine's minutes
    add column cost_usd numeric(12, 6),
    add column project_id uuid references public.projects (id) on delete set null;

-- A charge's reason is its margin item, and a plan's monthly credits are a reason of their own
alter table public.credit_ledger drop constraint credit_ledger_reason_check;
update public.credit_ledger set reason = 'compute' where reason = 'usage';
alter table public.credit_ledger add constraint credit_ledger_reason_check check (reason in (
    'signup', 'purchase', 'plan', 'refund', 'grant', 'agent', 'images', 'videos', 'sound', 'connectors', 'compute'
));

create table public.margins (
    -- A margin item of the catalog (`margins`)
    item text primary key,
    percent numeric(5, 2) not null check (percent between 0 and 100),
    updated_at timestamptz not null default now()
);

alter table public.margins enable row level security;

-- Charges an account `p_credits` (rounded to three decimals) for something
-- that cost Moody `p_cost_usd`, under the margin item `p_reason`, in the
-- project `p_project` where one is named. Takes no more than the balance
-- holds, and writes the debit it made to the ledger, even one of nothing,
-- so the cost is on record; nothing at all for a charge of nothing. Where
-- `p_reference` is already in the ledger it charges nothing. Returns the
-- credits the account has left.
create function public.moody_charge(
    p_user uuid, p_credits numeric, p_reason text, p_cost_usd numeric, p_project uuid, p_reference text
)
returns numeric
language plpgsql
security definer
set search_path = public
as $$
declare
    balance numeric;
    due numeric;
begin
    select credits into balance from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
    if p_credits is null or p_credits <= 0 then
        return balance;
    end if;
    due := least(round(p_credits, 3), balance);
    begin
        insert into credit_ledger (user_id, delta, reason, cost_usd, project_id, reference)
        values (p_user, -due, p_reason, p_cost_usd, p_project, p_reference);
    exception when unique_violation then
        return balance;
    end;
    update profiles set credits = credits - due where id = p_user returning credits into balance;
    return balance;
end;
$$;

-- A new session, as before, at a rate of credits a minute that may be a
-- fraction of one.
drop function public.moody_request_session(uuid, text, text, text, integer, integer, uuid, integer, integer, uuid);

create function public.moody_request_session(
    p_user uuid, p_app text, p_tier text, p_region text, p_credits_per_minute numeric, p_capacity integer,
    p_project uuid default null, p_app_seats integer default null, p_account_seats integer default null,
    p_id uuid default null
)
returns public.sessions
language plpgsql
security definer
set search_path = public
as $$
declare
    profile public.profiles;
    session public.sessions;
    workspace boolean := p_app = 'workspace';
    open_sessions integer;
    committed numeric;
    running integer;
    seated integer;
begin
    select * into profile from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
    if p_project is not null and not exists (select 1 from projects where id = p_project and user_id = p_user) then
        raise exception 'no_project' using errcode = 'P0001';
    end if;
    if workspace then
        if p_project is null then
            raise exception 'no_project' using errcode = 'P0001';
        end if;
        select * into session from sessions
        where project_id = p_project and app = 'workspace' and status in ('queued', 'starting', 'running');
        if found then
            return session;
        end if;
    else
        if profile.credits < greatest(p_credits_per_minute, 1) then
            raise exception 'insufficient_credits' using errcode = 'P0001';
        end if;
        select count(*), coalesce(sum(credits_per_minute), 0) into open_sessions, committed from sessions
        where user_id = p_user and app <> 'workspace' and status in ('queued', 'starting', 'running');
        if profile.credits < committed + greatest(p_credits_per_minute, 1) then
            raise exception 'credits_committed' using errcode = 'P0001';
        end if;
        if profile.max_sessions is not null and open_sessions >= profile.max_sessions then
            raise exception 'session_limit' using errcode = 'P0001';
        end if;
    end if;
    if p_account_seats is not null then
        select count(*) into seated from sessions
        where user_id = p_user and app = p_app and status in ('queued', 'starting', 'running');
        if seated >= p_account_seats then
            raise exception 'account_seats' using errcode = 'P0001';
        end if;
    end if;
    -- One at a time across users, or two requests could both take the last place or seat
    perform pg_advisory_xact_lock(hashtext('moody_capacity'));
    if p_app_seats is not null then
        select count(*) into seated from sessions
        where app = p_app and status in ('queued', 'starting', 'running');
        if seated >= p_app_seats then
            raise exception 'no_seats' using errcode = 'P0001';
        end if;
    end if;
    select count(*) into running from sessions
    where status in ('starting', 'running') and (app = 'workspace') = workspace;
    insert into sessions (id, user_id, app, tier, region, status, claimed_at, credits_per_minute, project_id)
    values (coalesce(p_id, gen_random_uuid()), p_user, p_app, p_tier, p_region,
            case when running < p_capacity then 'starting' else 'queued' end,
            case when running < p_capacity then now() end, p_credits_per_minute, p_project)
    returning * into session;
    insert into session_events (session_id, kind) values (session.id, session.status);
    return session;
end;
$$;

-- Charges a running session for the minutes since it was last charged, as
-- before: whole ones unless `p_final`, which also charges the minute in
-- progress, never below zero, under `compute` and the session's project.
-- Returns the credits the user has left.
drop function public.moody_charge_session(uuid, boolean);

create function public.moody_charge_session(p_session uuid, p_final boolean)
returns numeric
language plpgsql
security definer
set search_path = public
as $$
declare
    session public.sessions;
    elapsed double precision;
    minutes integer;
    due numeric;
    left_over numeric;
begin
    select * into session from sessions where id = p_session for update;
    if not found or session.charged_until is null then
        return null;
    end if;
    elapsed := extract(epoch from now() - session.charged_until) / 60.0;
    minutes := case when p_final then ceil(elapsed) else floor(elapsed) end;
    select credits into left_over from profiles where id = session.user_id for update;
    if minutes <= 0 then
        return left_over;
    end if;
    due := least(round(minutes * session.credits_per_minute, 3), left_over);
    update profiles set credits = credits - due where id = session.user_id returning credits into left_over;
    update sessions
    set credits_used = credits_used + due, charged_until = charged_until + make_interval(mins => minutes)
    where id = p_session;
    if due > 0 then
        insert into credit_ledger (user_id, delta, reason, session_id, project_id)
        values (session.user_id, -due, 'compute', p_session, session.project_id);
    end if;
    return left_over;
end;
$$;

-- Adds credits to a user, once per `p_reference` where one is given, as
-- before, in any fraction of a credit. Returns the credits the user then has.
drop function public.moody_add_credits(uuid, integer, text, text);

create function public.moody_add_credits(p_user uuid, p_delta numeric, p_reason text, p_reference text)
returns numeric
language plpgsql
security definer
set search_path = public
as $$
declare
    balance numeric;
begin
    begin
        insert into credit_ledger (user_id, delta, reason, reference) values (p_user, p_delta, p_reason, p_reference);
    exception when unique_violation then
        select credits into balance from profiles where id = p_user;
        return balance;
    end;
    update profiles set credits = credits + p_delta where id = p_user returning credits into balance;
    return balance;
end;
$$;

revoke execute on function public.moody_charge(uuid, numeric, text, numeric, uuid, text) from public, anon, authenticated;
grant execute on function public.moody_charge(uuid, numeric, text, numeric, uuid, text) to service_role;
revoke execute on function public.moody_request_session(uuid, text, text, text, numeric, integer, uuid, integer, integer, uuid)
    from public, anon, authenticated;
grant execute on function public.moody_request_session(uuid, text, text, text, numeric, integer, uuid, integer, integer, uuid)
    to service_role;
revoke execute on function public.moody_charge_session(uuid, boolean) from public, anon, authenticated;
grant execute on function public.moody_charge_session(uuid, boolean) to service_role;
revoke execute on function public.moody_add_credits(uuid, numeric, text, text) from public, anon, authenticated;
grant execute on function public.moody_add_credits(uuid, numeric, text, text) to service_role;
