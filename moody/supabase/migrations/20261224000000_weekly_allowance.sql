-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A plan's credits as a weekly allowance, spent before the balance.
--
-- A paid-up plan gives its account an allowance each week instead of
-- credits into its balance: `week_credits`, which the control plane derives
-- from the catalog's monthly credits (`billing.week_credits`) and writes on
-- the profile while the subscription is active, trialing, or past due, and
-- sets back to nothing otherwise. A week is seven days counted from
-- `plan_started_at`, when the subscription began (Stripe's `start_date`), or
-- from the profile's `created_at` where that is not known; it is worked out
-- from that moment and the time of the charge (`moody_week_start`), so no job
-- opens a week and the week resets at the same moment for the account.
--
-- `profiles.credits` stays the balance, which is now the extra credits: top-
-- ups, an operator's grants, sign-up and invite credits, and every balance
-- there was before this. A charge (`moody_charge`, `moody_charge_session`)
-- takes what is left of the week's allowance first, then the extra credits,
-- under the profile's lock, and its ledger row says which: `delta` is what it
-- took from the balance, as every row's delta always was, and `allowance` what
-- it took from the week. The week's use is the sum of `allowance` over the
-- ledger's rows since the week began (`moody_week_used`), so nothing counts it
-- apart from the ledger, and unused allowance is simply not there the next
-- week. A refund (`moody_refund`) gives the balance back its part, and the
-- allowance its part only within the week it was charged in.
--
-- Every gate on the balance reads the allowance left beside it
-- (`moody_week_left`): a machine's first minute and the minutes of those
-- already open (`moody_request_session`), and what a charge returns, which
-- the control plane stops a machine or refuses a spend at.
--
-- Applying this adds two columns to `profiles` and one to `credit_ledger`,
-- each with a constant default, so no row is rewritten and every balance
-- stays as it is. The one data change: an account on a plan is given, as when
-- its plan began, its first `plan` ledger row (the grant of its first paid
-- invoice), until the control plane settles its subscription and writes
-- Stripe's own date. Its `week_credits` is written by the control plane the
-- next time it reads the profile.
--
-- The rule of the first migration holds: only the control plane reaches these
-- tables and functions, with the service role.

alter table public.profiles
    -- When the account's current subscription began, which its weeks are counted from
    add column plan_started_at timestamptz,
    -- The credits its plan gives each week, written by the control plane; nothing without a paid-up plan
    add column week_credits numeric(14, 3) not null default 0 check (week_credits >= 0);

alter table public.credit_ledger
    -- What a charge took from the week's allowance, or what a refund gave back to it (negative)
    add column allowance numeric(14, 3) not null default 0;

update public.profiles p
set plan_started_at = first_plan.at
from (select user_id, min(created_at) as at from public.credit_ledger where reason = 'plan' group by user_id) first_plan
where first_plan.user_id = p.id and p.plan is not null and p.plan_started_at is null;

-- The start of the week that `p_at` falls in, of weeks counted from `p_anchor`
-- both ways, so a clock that reads before the anchor still finds its week. A
-- week is 604800 seconds, never seven calendar days, so the answer does not
-- depend on the session's time zone.
create function public.moody_week_start(p_anchor timestamptz, p_at timestamptz)
returns timestamptz
language sql
immutable
set search_path = public
as $$
    select p_anchor + make_interval(
        secs => 604800 * floor(extract(epoch from p_at - p_anchor) / 604800)::double precision
    )
$$;

-- What an account drew from its allowance since `p_since`, less what refunds gave back to it.
create function public.moody_week_used(p_user uuid, p_since timestamptz)
returns numeric
language sql
stable
security definer
set search_path = public
as $$
    select coalesce(sum(allowance), 0) from credit_ledger where user_id = p_user and created_at >= p_since
$$;

-- What is left of a profile's allowance this week, from nothing to the whole of it; nothing without one.
create function public.moody_week_left(p_profile public.profiles)
returns numeric
language sql
stable
security definer
set search_path = public
as $$
    select case when p_profile.week_credits <= 0 then 0 else least(greatest(
        p_profile.week_credits - moody_week_used(
            p_profile.id, moody_week_start(coalesce(p_profile.plan_started_at, p_profile.created_at), now())
        ),
        0
    ), p_profile.week_credits) end
$$;

-- An account's week as the page shows it: when it began, its allowance, what
-- of it is used (never more than the allowance), what is left, and the extra
-- credits. `starts_at` is null for an account without an allowance.
create function public.moody_week(p_user uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = public
as $$
declare
    profile public.profiles;
    starts timestamptz;
    week_left numeric;
begin
    select * into profile from profiles where id = p_user;
    if not found then
        return null;
    end if;
    week_left := moody_week_left(profile);
    if profile.week_credits > 0 then
        starts := moody_week_start(coalesce(profile.plan_started_at, profile.created_at), now());
    end if;
    return jsonb_build_object(
        'starts_at', starts,
        'limit', profile.week_credits,
        'used', profile.week_credits - week_left,
        'left', week_left,
        'extra', profile.credits
    );
end;
$$;

-- Charges an account `p_credits` (rounded to three decimals), as before, from
-- what is left of its week's allowance first and then its balance, taking no
-- more than the two hold. The ledger's row keeps both parts. Returns what the
-- account has left to spend: its allowance left and its balance.
create or replace function public.moody_charge(
    p_user uuid, p_credits numeric, p_reason text, p_cost_usd numeric, p_project uuid, p_reference text
)
returns numeric
language plpgsql
security definer
set search_path = public
as $$
declare
    profile public.profiles;
    week_left numeric;
    due numeric;
    from_week numeric;
    from_extra numeric;
    balance numeric;
begin
    select * into profile from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
    week_left := moody_week_left(profile);
    if p_credits is null or p_credits <= 0 then
        return profile.credits + week_left;
    end if;
    due := round(p_credits, 3);
    from_week := least(due, week_left);
    from_extra := least(due - from_week, profile.credits);
    begin
        insert into credit_ledger (user_id, delta, allowance, reason, cost_usd, project_id, reference)
        values (p_user, -from_extra, from_week, p_reason, p_cost_usd, p_project, p_reference);
    exception when unique_violation then
        return profile.credits + week_left;
    end;
    update profiles set credits = credits - from_extra where id = p_user returning credits into balance;
    return balance + week_left - from_week;
end;
$$;

-- Charges a running session for the minutes since it was last charged, as
-- before, from the week's allowance first and then the balance. Returns what
-- the account has left to spend, which the reconciler stops the machine at.
create or replace function public.moody_charge_session(p_session uuid, p_final boolean)
returns numeric
language plpgsql
security definer
set search_path = public
as $$
declare
    session public.sessions;
    profile public.profiles;
    elapsed double precision;
    minutes integer;
    week_left numeric;
    due numeric;
    from_week numeric;
    from_extra numeric;
begin
    select * into session from sessions where id = p_session for update;
    if not found or session.charged_until is null then
        return null;
    end if;
    elapsed := extract(epoch from now() - session.charged_until) / 60.0;
    minutes := case when p_final then ceil(elapsed) else floor(elapsed) end;
    select * into profile from profiles where id = session.user_id for update;
    week_left := moody_week_left(profile);
    if minutes <= 0 then
        return profile.credits + week_left;
    end if;
    due := round(minutes * session.credits_per_minute, 3);
    from_week := least(due, week_left);
    from_extra := least(due - from_week, profile.credits);
    update profiles set credits = credits - from_extra where id = session.user_id;
    update sessions
    set credits_used = credits_used + from_week + from_extra,
        charged_until = charged_until + make_interval(mins => minutes)
    where id = p_session;
    if from_week + from_extra > 0 then
        insert into credit_ledger (user_id, delta, allowance, reason, session_id, project_id)
        values (session.user_id, -from_extra, from_week, 'compute', p_session, session.project_id);
    end if;
    return profile.credits - from_extra + week_left - from_week;
end;
$$;

-- Gives back what the charge of `p_reference` took, once, under the reason
-- `refund` and the reference `refund:<p_reference>`: its part of the balance,
-- and its part of the allowance where it was charged in the week that is
-- running now, since a week gone is not given back. Returns the credits given
-- back, nothing where the refund was made before.
create function public.moody_refund(p_user uuid, p_reference text)
returns numeric
language plpgsql
security definer
set search_path = public
as $$
declare
    profile public.profiles;
    taken_extra numeric;
    taken_week numeric;
    charged_at timestamptz;
    back_week numeric := 0;
begin
    select * into profile from profiles where id = p_user for update;
    if not found then
        return 0;
    end if;
    select greatest(-coalesce(sum(delta), 0), 0), greatest(coalesce(sum(allowance), 0), 0), min(created_at)
    into taken_extra, taken_week, charged_at
    from credit_ledger where user_id = p_user and reference = p_reference;
    if profile.week_credits > 0
        and charged_at >= moody_week_start(coalesce(profile.plan_started_at, profile.created_at), now()) then
        back_week := taken_week;
    end if;
    if taken_extra <= 0 and back_week <= 0 then
        return 0;
    end if;
    begin
        insert into credit_ledger (user_id, delta, allowance, reason, reference)
        values (p_user, taken_extra, -back_week, 'refund', 'refund:' || p_reference);
    exception when unique_violation then
        return 0;
    end;
    update profiles set credits = credits + taken_extra where id = p_user;
    return taken_extra + back_week;
end;
$$;

-- A new session, as before, with every gate on the credits reading the
-- allowance left this week beside the balance.
create or replace function public.moody_request_session(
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
    spendable numeric;
    open_sessions integer;
    committed numeric;
    running integer;
    seated integer;
begin
    select * into profile from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
    spendable := profile.credits + moody_week_left(profile);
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
        if p_credits_per_minute > 0 and spendable < p_credits_per_minute then
            raise exception 'insufficient_credits' using errcode = 'P0001';
        end if;
    else
        if spendable < greatest(p_credits_per_minute, 1) then
            raise exception 'insufficient_credits' using errcode = 'P0001';
        end if;
        select count(*), coalesce(sum(credits_per_minute), 0) into open_sessions, committed from sessions
        where user_id = p_user and app <> 'workspace' and status in ('queued', 'starting', 'running');
        if spendable < committed + greatest(p_credits_per_minute, 1) then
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

revoke execute on function public.moody_week_start(timestamptz, timestamptz) from public, anon, authenticated;
grant execute on function public.moody_week_start(timestamptz, timestamptz) to service_role;
revoke execute on function public.moody_week_used(uuid, timestamptz) from public, anon, authenticated;
grant execute on function public.moody_week_used(uuid, timestamptz) to service_role;
revoke execute on function public.moody_week_left(public.profiles) from public, anon, authenticated;
grant execute on function public.moody_week_left(public.profiles) to service_role;
revoke execute on function public.moody_week(uuid) from public, anon, authenticated;
grant execute on function public.moody_week(uuid) to service_role;
revoke execute on function public.moody_refund(uuid, text) from public, anon, authenticated;
grant execute on function public.moody_refund(uuid, text) to service_role;
