-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A plan's credits as a weekly allowance, spent before the balance.
--
-- A paid-up plan gives its account an allowance each week instead of credits
-- into its balance. A plan version's allowance is its own field,
-- `plan_versions.week_credits`, whole credits a week on either interval: the
-- one figure the operator types and the control plane reads. The versions
-- already sold are given `round(credits * 12 / 52)`, the weekly share of the
-- monthly credits they were sold with, so Lite, Plus, and Ultra at version 1
-- give 462, 2,423, and 5,077 a week. From here the version's money freezes
-- its allowance with it (`moody_plan_version_frozen`).
--
-- The control plane writes the allowance of the version an account's
-- subscription is on to `profiles.week_credits` while the subscription is
-- active, trialing, or past due, and sets it back to nothing otherwise. A week
-- is 604800 seconds counted from `plan_started_at`, when the subscription
-- began (Stripe's `start_date`), or from the profile's `created_at` where that
-- is not known; it is worked out from that moment and the time of the charge
-- (`moody_week_start`), so no job opens a week, and a change of plan changes
-- the limit at once while what the week used stays counted.
--
-- `profiles.credits` stays the balance, which is now the extra credits: top-
-- ups, an operator's grants, sign-up and invite credits, and every balance
-- there was before this, plan credits granted by invoices included. A charge
-- (`moody_charge`, `moody_charge_session`) takes what is left of the week's
-- allowance first, then the extra credits, under the profile's lock, and its
-- ledger row says which: `delta` is what it took from the balance, as every
-- row's delta always was, and `allowance` what it took from the week. The
-- week's use is the sum of `allowance` over the ledger's rows since the week
-- began (`moody_week_used`), so nothing counts it apart from the ledger, and
-- unused allowance is simply not there the next week. A refund of a charge
-- (`moody_refund`) gives the balance back its part, and the allowance its part
-- only within the week it was charged in. A generation a perk covers
-- (`moody_perk_charge`) is free as far as the perk's room goes, and only the
-- rest is charged, the week first: what a perk covers never counts against
-- the week.
--
-- Every gate on the balance reads the allowance left beside it
-- (`moody_week_left`): a machine's first minute and the minutes of those
-- already open (`moody_request_session`), and what a charge returns, which
-- the control plane stops a machine or refuses a spend at.
-- A durable fal job's settlement (`moody_settle_fal_job`) counts what it
-- charged from the same two, since `moody_charge` answers with both.
--
-- This is applied while the control plane that predates it still runs, so
-- nothing that control plane calls is dropped, renamed, or given another
-- signature or answer: every allowance is 0 until the control plane that
-- follows writes one, and with none each function here charges, gates, and
-- answers exactly as before. `plan_versions.credits` stays, since that control
-- plane reads and writes it; one that inserts a version with credits alone has
-- its allowance worked out from them (`moody_plan_version_week`).
--
-- No invoice grants credits from here: `plan_grants`, `moody_plan_invoice`,
-- and `moody_grant_plan_row` are left in place unused by the control plane
-- that follows. They are not dropped here because the control plane deployed
-- while this is applied still calls them on every paid invoice and every ten
-- minutes; a later migration drops them once no deployed code does.
--
-- Applying this adds two columns to `profiles`, one to `credit_ledger`, and
-- one to `plan_versions`, each written without rewriting a balance. The one
-- data change on accounts: an account on a plan is given, as when its plan
-- began, its first `plan` ledger row (the grant of its first paid invoice),
-- until the control plane settles its subscription and writes Stripe's own
-- date.
--
-- The rule of the first migration holds: only the control plane reaches these
-- tables and functions, with the service role.

alter table public.profiles
    -- When the account's current subscription began, which its weeks are counted from
    add column plan_started_at timestamptz,
    -- The credits its plan's version gives each week, written by the control plane; nothing without a paid-up plan
    add column week_credits numeric(14, 3) not null default 0 check (week_credits >= 0);

alter table public.credit_ledger
    -- What a charge took from the week's allowance, or what a refund gave back to it (negative)
    add column allowance numeric(14, 3) not null default 0;

alter table public.plan_versions
    -- Credits a week, on either interval: the version's allowance
    add column week_credits integer check (week_credits between 1 and 10000000);

-- The versions already sold: the weekly share of their monthly credits. The freeze below does not check this column
-- yet, so this is the one write of it after a version took effect.
update public.plan_versions set week_credits = greatest(round(credits * 12 / 52.0), 1) where week_credits is null;

-- A version inserted with its monthly credits alone, as the control plane that predates this inserts one, is given
-- their weekly share; one inserted with its allowance keeps it.
create function public.moody_plan_version_week()
returns trigger
language plpgsql
as $$
begin
    if new.week_credits is null then
        new.week_credits := greatest(round(new.credits * 12 / 52.0), 1);
    end if;
    return new;
end;
$$;
create trigger plan_versions_week before insert on public.plan_versions
    for each row execute function public.moody_plan_version_week();

alter table public.plan_versions alter column week_credits set not null;

-- A version's money never changes, its allowance included: only annual_cents (once, from null) and the Stripe Price
-- ids (once, from null)
create or replace function public.moody_plan_version_frozen()
returns trigger
language plpgsql
as $$
begin
    if tg_op = 'DELETE' then
        if old.effective_at <= now() then
            raise exception 'plan_version_frozen' using errcode = 'P0001';
        end if;
        return old;
    end if;
    if new.plan_id <> old.plan_id or new.version <> old.version or new.monthly_cents <> old.monthly_cents
        or new.credits <> old.credits or new.week_credits is distinct from old.week_credits
        or new.effective_at <> old.effective_at
        or new.month_lookup_key <> old.month_lookup_key or new.year_lookup_key <> old.year_lookup_key
        or (old.annual_cents is not null and new.annual_cents is distinct from old.annual_cents)
        or (old.stripe_price_month is not null and new.stripe_price_month is distinct from old.stripe_price_month)
        or (old.stripe_price_year is not null and new.stripe_price_year is distinct from old.stripe_price_year) then
        raise exception 'plan_version_frozen' using errcode = 'P0001';
    end if;
    return new;
end;
$$;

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

-- The room an account has under one perk now, as before, with one more sign of an account that subscribed before the
-- perk began, for a perk for new subscribers alone: with no invoice granting `plan` rows any more, a subscription that
-- began before it (`plan_started_at`), or a week's allowance drawn before it, says so as a `plan` row did.
create or replace function public.moody_perk_left(p_user uuid, p_perk uuid, p_except text)
returns numeric
language plpgsql
stable
security definer
set search_path = public
as $$
declare
    profile public.profiles;
    perk public.perks;
    claim public.perk_claims;
    used_day numeric := 0;
    used_period numeric := 0;
    held numeric;
begin
    select * into profile from profiles where id = p_user;
    select * into perk from perks where id = p_perk;
    -- A profile without a plan compares as null, so each test is made false-safe rather than left to a null
    if profile.id is null or perk.id is null or profile.plan is null
        or not coalesce(profile.plan = any (perk.plan_ids), false)
        or coalesce(profile.plan_status, '') not in ('active', 'trialing') then
        return null;
    end if;
    select * into claim from perk_claims where perk_id = p_perk and user_id = p_user;
    if claim.perk_id is null then
        if now() < perk.starts_at or now() >= least(perk.ends_at, coalesce(perk.ended_at, perk.ends_at))
            or (perk.new_subscribers_only and (
                coalesce(profile.plan_started_at < perk.starts_at, false)
                or exists (
                    select 1 from credit_ledger where user_id = p_user and created_at < perk.starts_at
                        and (reason = 'plan' or allowance <> 0)))) then
            return null;
        end if;
    elsif now() >= claim.ends_at then
        return null;
    else
        select coalesce(sum(units) filter (where created_at >= date_trunc('day', now(), 'UTC')), 0), coalesce(sum(units), 0)
        into used_day, used_period
        from perk_usage where perk_id = p_perk and user_id = p_user and created_at >= claim.started_at;
    end if;
    select coalesce(sum(units), 0) into held from perk_holds
    where perk_id = p_perk and user_id = p_user and created_at > now() - interval '3 hours'
        and reference is distinct from p_except;
    return greatest(least(perk.day_cap - used_day, perk.period_cap - used_period) - held, 0);
end;
$$;

-- Charges a generation, as before, free as far as perk room covers it, and the rest by `moody_charge` under the one
-- reference in the same transaction and under the profile's lock it takes first: the perk's free room, then the
-- week's allowance, then the extra credits, the ledger's row keeping the allowance's part. The free share is in
-- `perk_usage` alone, so it never counts against the week. `charged` and `left` read what the account may spend, its
-- allowance left and its balance, before and after; with no allowance that is the balance, as it was.
-- Returns {"charged": credits taken, "left": spendable after, "free_units": room used, "perk": id or null}.
create or replace function public.moody_perk_charge(
    p_user uuid, p_endpoint text, p_units jsonb, p_credits numeric, p_reason text, p_cost_usd numeric, p_project uuid,
    p_reference text
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    profile public.profiles;
    before numeric;
    hold public.perk_holds;
    perk public.perks;
    room numeric;
    used numeric := 0;
    free numeric := 0;
    share numeric := 1;
    left_over numeric;
    covered uuid;
begin
    select * into profile from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
    before := profile.credits + moody_week_left(profile);
    if exists (select 1 from perk_usage where reference = p_reference)
        or exists (select 1 from credit_ledger where reference = p_reference) then
        delete from perk_holds where reference = p_reference;
        return jsonb_build_object('charged', 0, 'left', before, 'free_units', 0, 'perk', null);
    end if;
    select * into hold from perk_holds where reference = p_reference and user_id = p_user
        and created_at > now() - interval '3 hours';
    if hold.reference is not null then
        select * into perk from perks where id = hold.perk_id and p_endpoint = any (endpoints);
        room := hold.units;
    else
        for perk in
            select * from perks where p_endpoint = any (endpoints) and starts_at <= now()
                and least(ends_at, coalesce(ended_at, ends_at)) + make_interval(days => days) > now()
            order by starts_at, id
        loop
            room := moody_perk_left(p_user, perk.id, p_reference);
            exit when room > 0;
        end loop;
    end if;
    if perk.id is not null and coalesce(room, 0) > 0 then
        used := moody_perk_units(perk.unit, perk.unit_usd, p_units, p_cost_usd);
        if used > 0 then
            free := least(used, room);
            insert into perk_claims (perk_id, user_id, started_at, ends_at)
            values (perk.id, p_user, now(), now() + make_interval(days => perk.days))
            on conflict (perk_id, user_id) do nothing;
            insert into perk_usage (perk_id, user_id, endpoint, units, cost_usd, credits, project_id, reference)
            values (perk.id, p_user, p_endpoint, free, round(p_cost_usd * free / used, 6),
                    round(p_credits * free / used, 3), p_project, p_reference);
            share := (used - free) / used;
            covered := perk.id;
        end if;
    end if;
    delete from perk_holds where reference = p_reference;
    left_over := moody_charge(p_user, round(p_credits * share, 3), p_reason, round(p_cost_usd * share, 6), p_project, p_reference);
    return jsonb_build_object('charged', before - left_over, 'left', left_over, 'free_units', free, 'perk', covered);
end;
$$;

-- Settles a durable fal job, as before, counting what it charged from what the account could spend before, its
-- allowance left and its balance, since that is what `moody_charge` answers with after; with no allowance that is the
-- balance, as it was.
create or replace function public.moody_settle_fal_job(
    p_user uuid, p_credits numeric, p_reason text, p_cost_usd numeric, p_project uuid, p_reference text,
    p_endpoint text, p_units jsonb, p_use_perk boolean
)
returns jsonb
language plpgsql
set search_path = public
as $$
declare
    profile public.profiles;
    before numeric;
    left_over numeric;
begin
    select * into profile from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
    before := profile.credits + moody_week_left(profile);
    if exists (select 1 from perk_usage where reference = p_reference)
        or exists (select 1 from credit_ledger where reference = p_reference) then
        delete from perk_holds where reference = p_reference and user_id = p_user;
        return jsonb_build_object('charged', 0, 'duplicate', true);
    end if;
    if p_use_perk then
        return moody_perk_charge(p_user, p_endpoint, p_units, p_credits, p_reason, p_cost_usd, p_project, p_reference);
    end if;
    left_over := moody_charge(p_user, p_credits, p_reason, p_cost_usd, p_project, p_reference);
    delete from perk_holds where reference = p_reference and user_id = p_user;
    return jsonb_build_object('charged', before - left_over);
end
$$;

revoke execute on function public.moody_plan_version_week() from public, anon, authenticated;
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
