-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Plans, their immutable versions, promotions, perks, and annual plans' monthly grants.
--
-- What is on offer lives here; what was paid lives in Stripe. The control
-- plane reads these tables into one book (`offers.read_book`), computes every
-- price a page shows from it (`GET /v1/offers`), and writes them only through
-- the operator's bounded admin routes (`offers.py`).
--
-- `plans` is a plan's public face: its name, its line, its order, and whether
-- it is on sale. `plan_versions` is its money, append-only: a monthly price, an
-- annual price or none, and the credits a month, each version with its own
-- Stripe Prices found by lookup key. A version's money never changes once
-- written (`moody_plan_version_frozen`): only `annual_cents`, once, from null,
-- and the Stripe Price ids, once each, from null. A version that has become
-- effective is never deleted, so a subscriber's Price always resolves to the
-- credits it was sold with. The seed below is `catalog.json`'s three plans as
-- they were sold from the plans migration, version 1 on the legacy lookup keys,
-- so today's subscriptions resolve to it with no change in Stripe.
--
-- `promotions` are time-limited discounts on new subscriptions through
-- Checkout, each ending within 90 days of its start; `promotion_coupons` are
-- the Stripe Coupons that mirror one, by interval, newest last;
-- `promotion_redemptions` is one row per Checkout that took one. `perks` are
-- "unlimited model for D days" offers with mandatory caps a day and a period;
-- `perk_claims` is when an account's perk started, `perk_holds` the room each
-- call in flight took of it before it ran, and `perk_usage` every unit of room
-- a call used with what it cost Moody and the credits it waived. A cap counts
-- room, not calls: a call takes the larger of the units it makes and its cost
-- over the perk's standard unit cost (`unit_usd`, the cost study's standard
-- job over its units, frozen at creation), so the most one account can make
-- free under a perk is `period_cap * unit_usd` dollars whatever model options
-- it chooses. `plan_grants` holds an annual plan's months 1 to 11, each granted
-- once when due (`moody_grant_plan_row`); month 0 is granted with the invoice
-- itself (`moody_plan_invoice`). `payment_reversals` names each invoice whose
-- payment was fully refunded or lost in a dispute, so an invoice reversed before
-- it was planned is never planned. `offer_settings` is the one row of the
-- operator's showcase models and the pricing page's default interval.
--
-- Every function that moves an account's credits or room locks its profile
-- first, so two of them on one account wait on one row in one order.
--
-- `profiles` gains what the subscription is on: the version and interval of
-- its Price, the Price itself, and a change Stripe has scheduled for the
-- period's end.
--
-- The rule of the first migration holds: row-level security is on with no
-- policy, so only the control plane reaches these tables, with the service
-- role, and the functions are executable by it alone.

create table public.plans (
    id text primary key check (id ~ '^[a-z][a-z0-9-]{1,23}$'),
    name text not null check (char_length(name) between 1 and 40),
    blurb text not null default '' check (char_length(blurb) <= 140),
    featured boolean not null default false,
    sort integer not null default 0 check (sort between 0 and 1000),
    on_sale boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.plan_versions (
    id bigint generated always as identity primary key,
    plan_id text not null references public.plans (id),
    version integer not null check (version >= 1),
    -- The monthly price, the real price of monthly billing for new subscribers from `effective_at`
    monthly_cents integer not null check (monthly_cents between 100 and 1000000),
    -- The price of a year billed annually; null where annual billing is not sold. May be set once where null.
    annual_cents integer check (annual_cents is null or annual_cents between 100 and 12000000),
    -- Credits a month, on either interval
    credits integer not null check (credits between 1 and 10000000),
    effective_at timestamptz not null default now(),
    month_lookup_key text not null unique,
    year_lookup_key text not null unique,
    stripe_price_month text unique,
    stripe_price_year text unique,
    created_at timestamptz not null default now(),
    unique (plan_id, version),
    check (annual_cents is null or annual_cents < monthly_cents * 12)
);
create index plan_versions_by_plan on public.plan_versions (plan_id, effective_at desc);

-- A version's money never changes: only annual_cents (once, from null) and the Stripe Price ids (once, from null)
create function public.moody_plan_version_frozen()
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
        or new.credits <> old.credits or new.effective_at <> old.effective_at
        or new.month_lookup_key <> old.month_lookup_key or new.year_lookup_key <> old.year_lookup_key
        or (old.annual_cents is not null and new.annual_cents is distinct from old.annual_cents)
        or (old.stripe_price_month is not null and new.stripe_price_month is distinct from old.stripe_price_month)
        or (old.stripe_price_year is not null and new.stripe_price_year is distinct from old.stripe_price_year) then
        raise exception 'plan_version_frozen' using errcode = 'P0001';
    end if;
    return new;
end;
$$;
create trigger plan_versions_frozen before update or delete on public.plan_versions
    for each row execute function public.moody_plan_version_frozen();

-- The seed: catalog.json's plans as they were sold from the plans migration, on their legacy Prices
insert into public.plans (id, name, blurb, featured, sort) values
    ('lite', 'Lite', 'A real project or two each month.', false, 10),
    ('plus', 'Plus', 'Steady work across your projects.', true, 20),
    ('ultra', 'Ultra', 'Daily production, for a studio.', false, 30)
on conflict (id) do nothing;
insert into public.plan_versions
    (plan_id, version, monthly_cents, annual_cents, credits, effective_at, month_lookup_key, year_lookup_key) values
    ('lite', 1, 2000, null, 2000, '2026-12-07T00:00:00Z', 'moody-plan-lite-2000-usd-month', 'moody-plan-lite-v1-year'),
    ('plus', 1, 10000, null, 10500, '2026-12-07T00:00:00Z', 'moody-plan-plus-10000-usd-month', 'moody-plan-plus-v1-year'),
    ('ultra', 1, 20000, null, 22000, '2026-12-07T00:00:00Z', 'moody-plan-ultra-20000-usd-month', 'moody-plan-ultra-v1-year')
on conflict (plan_id, version) do nothing;

alter table public.profiles
    -- The version of the plan the subscription's Price belongs to
    add column plan_version integer,
    add column plan_interval text check (plan_interval in ('month', 'year')),
    -- The Stripe Price the subscription is on
    add column plan_price text,
    -- A change Stripe has scheduled for the period's end: {"plan", "version", "interval", "at"}
    add column plan_change jsonb;

create table public.promotions (
    id uuid primary key default gen_random_uuid(),
    name text not null check (char_length(name) between 1 and 80),
    headline text not null check (char_length(headline) between 1 and 40),
    percent_off numeric(5, 2) not null check (percent_off > 0 and percent_off <= 90),
    intervals text[] not null check (cardinality(intervals) between 1 and 2 and intervals <@ array['month', 'year']::text[]),
    -- Discounted months of monthly billing; required exactly when 'month' is among the intervals
    months integer check (months between 1 and 12),
    -- The plans it covers; null for every plan on sale
    plan_ids text[] check (plan_ids is null or cardinality(plan_ids) >= 1),
    new_subscribers_only boolean not null default false,
    max_redemptions integer check (max_redemptions > 0),
    starts_at timestamptz not null,
    ends_at timestamptz not null,
    -- Set when the operator ends it early; it then ends at least(ends_at, ended_at)
    ended_at timestamptz,
    accepted_below_cost boolean not null default false,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check (ends_at > starts_at and ends_at <= starts_at + interval '90 days'),
    check (('month' = any (intervals)) = (months is not null))
);

create table public.promotion_coupons (
    stripe_coupon text primary key,
    promotion_id uuid not null references public.promotions (id),
    interval text not null check (interval in ('month', 'year')),
    created_at timestamptz not null default now()
);
create index promotion_coupons_by_promotion on public.promotion_coupons (promotion_id, interval, created_at desc);

create table public.promotion_redemptions (
    -- The Checkout Session, so a checkout settled twice is recorded once
    checkout text primary key,
    promotion_id uuid not null references public.promotions (id),
    user_id uuid not null references public.profiles (id) on delete cascade,
    plan_id text not null,
    plan_version integer not null,
    interval text not null check (interval in ('month', 'year')),
    subscription text,
    -- What the first invoice was discounted (Checkout's total_details.amount_discount)
    discount_cents integer not null default 0 check (discount_cents >= 0),
    created_at timestamptz not null default now()
);
create index promotion_redemptions_by_promotion on public.promotion_redemptions (promotion_id, created_at);

create table public.perks (
    id uuid primary key default gen_random_uuid(),
    name text not null check (char_length(name) between 1 and 80),
    headline text not null check (char_length(headline) between 1 and 48),
    -- The cost study's model id, its label, and the fal endpoints it covers, frozen at creation
    model text not null,
    model_label text not null check (char_length(model_label) between 1 and 60),
    endpoints text[] not null check (cardinality(endpoints) between 1 and 20),
    unit text not null check (unit in ('image', 'second')),
    -- What one unit of the perk's model costs Moody at its standard job, in US dollars: a call takes room of at least
    -- its cost over this, so the caps bound the dollars as well as the units
    unit_usd numeric(12, 6) not null check (unit_usd > 0),
    plan_ids text[] not null check (cardinality(plan_ids) >= 1),
    new_subscribers_only boolean not null default false,
    days integer not null check (days between 1 and 90),
    day_cap numeric(10, 3) not null check (day_cap > 0),
    period_cap numeric(12, 3) not null check (period_cap >= day_cap),
    starts_at timestamptz not null,
    ends_at timestamptz not null,
    ended_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check (ends_at > starts_at and ends_at <= starts_at + interval '90 days'),
    check ((unit = 'image' and day_cap <= 1000 and period_cap <= 30000)
        or (unit = 'second' and day_cap <= 3600 and period_cap <= 108000))
);

create table public.perk_claims (
    perk_id uuid not null references public.perks (id),
    user_id uuid not null references public.profiles (id) on delete cascade,
    started_at timestamptz not null default now(),
    ends_at timestamptz not null,
    primary key (perk_id, user_id)
);
create index perk_claims_by_user on public.perk_claims (user_id);

-- The room a call in flight took of a perk before it ran, by the reference it will be charged under; a hold older
-- than three hours (longer than any call runs) counts for nothing and is cleared by the account's next hold
create table public.perk_holds (
    reference text primary key,
    perk_id uuid not null references public.perks (id),
    user_id uuid not null references public.profiles (id) on delete cascade,
    units numeric(12, 3) not null check (units > 0),
    created_at timestamptz not null default now()
);
create index perk_holds_by_claim on public.perk_holds (perk_id, user_id, created_at);
create index perk_holds_by_user on public.perk_holds (user_id);

create table public.perk_usage (
    id bigint generated always as identity primary key,
    perk_id uuid not null references public.perks (id),
    user_id uuid not null references public.profiles (id) on delete cascade,
    endpoint text not null,
    -- The room the call used: the larger of its units and its cost over the perk's `unit_usd`, as far as the room went
    units numeric(12, 3) not null check (units > 0),
    -- What fal billed Moody for the free share of the call, and the credits the person would have paid for it
    cost_usd numeric(12, 6) not null default 0,
    credits numeric(14, 3) not null default 0,
    project_id uuid references public.projects (id) on delete set null,
    reference text not null unique,
    created_at timestamptz not null default now()
);
create index perk_usage_by_claim on public.perk_usage (perk_id, user_id, created_at);
create index perk_usage_by_user on public.perk_usage (user_id, created_at);

create table public.plan_grants (
    id bigint generated always as identity primary key,
    user_id uuid not null references public.profiles (id) on delete cascade,
    subscription text not null,
    invoice text not null,
    -- 1..11: month 0 is granted with the invoice itself, under the invoice's id
    month integer not null check (month between 1 and 11),
    credits numeric(14, 3) not null check (credits >= 0),
    due_at timestamptz not null,
    granted_at timestamptz,
    voided_at timestamptz,
    plan_id text not null,
    plan_version integer not null,
    created_at timestamptz not null default now(),
    unique (invoice, month)
);
create index plan_grants_due on public.plan_grants (due_at) where granted_at is null and voided_at is null;
create index plan_grants_pending on public.plan_grants (subscription) where granted_at is null and voided_at is null;
create index plan_grants_by_user on public.plan_grants (user_id);

-- An invoice whose payment was refunded in full or lost in a dispute: its months not yet granted are voided, and an
-- invoice reversed before it was planned is never planned (`moody_plan_invoice`)
create table public.payment_reversals (
    invoice text primary key,
    -- The Charge refunded or the Dispute lost
    source text not null,
    kind text not null check (kind in ('refund', 'dispute')),
    created_at timestamptz not null default now()
);

create table public.offer_settings (
    id boolean primary key default true check (id),
    -- Cost-study model ids whose "about N" lines the plans show, in order
    showcase text[] not null default '{}' check (cardinality(showcase) <= 4),
    default_interval text not null default 'month' check (default_interval in ('month', 'year')),
    updated_at timestamptz not null default now()
);
insert into public.offer_settings (id) values (true) on conflict (id) do nothing;

alter table public.plans enable row level security;
alter table public.plan_versions enable row level security;
alter table public.promotions enable row level security;
alter table public.promotion_coupons enable row level security;
alter table public.promotion_redemptions enable row level security;
alter table public.perks enable row level security;
alter table public.perk_claims enable row level security;
alter table public.perk_holds enable row level security;
alter table public.perk_usage enable row level security;
alter table public.plan_grants enable row level security;
alter table public.payment_reversals enable row level security;
alter table public.offer_settings enable row level security;

-- Plans an invoice's credits under the profile's lock, once per invoice: voids the subscription's pending rows into
-- the pool, grants month 0 now under the invoice's id (a row of 0 included, which marks the invoice planned), and
-- writes months 1.. as rows due on p_due[2..]. No month exceeds p_monthly; a shortfall comes off the earliest months.
-- An invoice whose payment was reversed (`payment_reversals`) plans and grants nothing.
-- Returns the credits granted now, 0 for a reversed invoice, or null where the invoice was planned before.
create function public.moody_plan_invoice(
    p_user uuid, p_subscription text, p_invoice text, p_credits numeric, p_monthly numeric,
    p_due timestamptz[], p_plan text, p_version integer
)
returns numeric
language plpgsql
security definer
set search_path = public
as $$
declare
    pool numeric;
    voided numeric;
    shortfall numeric;
    months integer := coalesce(cardinality(p_due), 0);
    amount numeric;
    now_amount numeric;
begin
    if months < 1 or months > 12 then
        raise exception 'plan_months' using errcode = 'P0001';
    end if;
    perform 1 from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
    if exists (select 1 from credit_ledger where reference = p_invoice)
        or exists (select 1 from plan_grants where invoice = p_invoice) then
        return null;
    end if;
    if exists (select 1 from payment_reversals where invoice = p_invoice) then
        return 0;
    end if;
    with gone as (
        update plan_grants set voided_at = now()
        where subscription = p_subscription and granted_at is null and voided_at is null
        returning credits
    )
    select coalesce(sum(credits), 0) into voided from gone;
    pool := greatest(round(p_credits + voided, 3), 0);
    shortfall := greatest(months * p_monthly - pool, 0);
    for k in 0 .. months - 1 loop
        amount := p_monthly - least(p_monthly, greatest(shortfall - k * p_monthly, 0));
        if k = 0 then
            now_amount := amount;
            perform moody_add_credits(p_user, amount, 'plan', p_invoice);
        else
            insert into plan_grants (user_id, subscription, invoice, month, credits, due_at, plan_id, plan_version)
            values (p_user, p_subscription, p_invoice, k, amount, p_due[k + 1], p_plan, p_version);
        end if;
    end loop;
    return now_amount;
end;
$$;

-- Grants one due row once: nothing for a row not yet due, granted, or voided. Returns the credits granted.
-- The account's profile is locked before the row, the order `moody_plan_invoice` takes them in.
create function public.moody_grant_plan_row(p_row bigint)
returns numeric
language plpgsql
security definer
set search_path = public
as $$
declare
    due public.plan_grants;
    owner uuid;
begin
    select user_id into owner from plan_grants where id = p_row;
    if not found then
        return 0;
    end if;
    perform 1 from profiles where id = owner for update;
    select * into due from plan_grants where id = p_row for update;
    if not found or due.granted_at is not null or due.voided_at is not null or due.due_at > now() then
        return 0;
    end if;
    perform moody_add_credits(due.user_id, due.credits, 'plan', due.invoice || ':' || due.month);
    update plan_grants set granted_at = now() where id = p_row;
    return due.credits;
end;
$$;

-- The room an account has under one perk now, in the perk's unit, less what the holds of its calls in flight take
-- (all but `p_except`'s): null where the perk does not apply (no live claim and no claim to be made, no plan, or a
-- plan the perk does not cover). Makes no claim. Called by the perk functions alone, under the profile's lock.
create function public.moody_perk_left(p_user uuid, p_perk uuid, p_except text)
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
            or (perk.new_subscribers_only and exists (
                select 1 from credit_ledger where user_id = p_user and reason = 'plan' and created_at < perk.starts_at)) then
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

-- The room a call takes of a perk: the larger of the units it makes in the perk's unit and its cost over the perk's
-- standard unit cost, rounded up to the thousandth the tables keep
create function public.moody_perk_units(p_unit text, p_unit_usd numeric, p_units jsonb, p_cost_usd numeric)
returns numeric
language sql
immutable
set search_path = public
as $$
    select ceil(greatest(
        coalesce((p_units ->> p_unit)::numeric, 0),
        coalesce(p_cost_usd / nullif(p_unit_usd, 0), 0)
    ) * 1000) / 1000;
$$;

-- What an account may still generate free on an endpoint now: {"perk", "unit", "room"} of the first perk covering it
-- with room, else of the first that applies with none, else null. One call reads every perk of the endpoint.
create function public.moody_perk_room(p_user uuid, p_endpoint text)
returns jsonb
language plpgsql
stable
security definer
set search_path = public
as $$
declare
    perk public.perks;
    room numeric;
    first jsonb;
begin
    for perk in
        select * from perks where p_endpoint = any (endpoints) and starts_at <= now()
            and least(ends_at, coalesce(ended_at, ends_at)) + make_interval(days => days) > now()
        order by starts_at, id
    loop
        room := moody_perk_left(p_user, perk.id, null);
        if room is null then
            continue;
        end if;
        if room > 0 then
            return jsonb_build_object('perk', perk.id, 'unit', perk.unit, 'room', room);
        end if;
        first := coalesce(first, jsonb_build_object('perk', perk.id, 'unit', perk.unit, 'room', 0));
    end loop;
    return first;
end;
$$;

-- Holds room for a call before it runs, under the reference it will be charged under, on the first perk covering
-- its endpoint that has room: the least of what the call takes (`moody_perk_units`, from the units it asks for and
-- its estimated cost) and the room left. Holding again under a reference replaces its hold. The profile's lock makes
-- holds of one account, in any turn or container, take room one after another, so together they never pass a cap.
-- Returns {"perk", "unit", "wanted", "held"}, held 0 where a perk applies with no room, or null where none applies.
create function public.moody_perk_hold(p_user uuid, p_endpoint text, p_units jsonb, p_cost_usd numeric, p_reference text)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    perk public.perks;
    room numeric;
    wanted numeric;
    held numeric;
    first jsonb;
begin
    perform 1 from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
    delete from perk_holds where user_id = p_user and created_at <= now() - interval '3 hours';
    for perk in
        select * from perks where p_endpoint = any (endpoints) and starts_at <= now()
            and least(ends_at, coalesce(ended_at, ends_at)) + make_interval(days => days) > now()
        order by starts_at, id
    loop
        room := moody_perk_left(p_user, perk.id, p_reference);
        wanted := moody_perk_units(perk.unit, perk.unit_usd, p_units, p_cost_usd);
        if room is null or wanted <= 0 then
            continue;
        end if;
        held := least(room, wanted);
        if held > 0 then
            insert into perk_holds (reference, perk_id, user_id, units) values (p_reference, perk.id, p_user, held)
            on conflict (reference) do update
                set perk_id = excluded.perk_id, user_id = excluded.user_id, units = excluded.units, created_at = now();
            return jsonb_build_object('perk', perk.id, 'unit', perk.unit, 'wanted', wanted, 'held', held);
        end if;
        first := coalesce(first, jsonb_build_object('perk', perk.id, 'unit', perk.unit, 'wanted', wanted, 'held', 0));
    end loop;
    delete from perk_holds where reference = p_reference;
    return first;
end;
$$;

-- Gives back the room a call held and did not use: it failed, was stopped, or was refused for what it would cost.
create function public.moody_perk_release(p_reference text)
returns void
language sql
security definer
set search_path = public
as $$
    delete from perk_holds where reference = p_reference;
$$;

-- Charges a generation, free as far as perk room covers it: the room the call held under its reference, else the
-- room of the first perk covering its endpoint, as `moody_perk_hold` would hold it now. The call takes room by
-- `moody_perk_units` of what it made and cost; the free share is recorded in perk_usage and the rest charged by
-- moody_charge at its share of p_credits, under the one reference, never past the balance. A claim is made on the
-- first covered generation. A reference already charged charges nothing again.
-- Returns {"charged": credits taken, "left": balance after, "free_units": room used, "perk": id or null}.
create function public.moody_perk_charge(
    p_user uuid, p_endpoint text, p_units jsonb, p_credits numeric, p_reason text, p_cost_usd numeric, p_project uuid,
    p_reference text
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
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
    select credits into before from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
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

revoke execute on function public.moody_plan_invoice(uuid, text, text, numeric, numeric, timestamptz[], text, integer)
    from public, anon, authenticated;
grant execute on function public.moody_plan_invoice(uuid, text, text, numeric, numeric, timestamptz[], text, integer)
    to service_role;
revoke execute on function public.moody_grant_plan_row(bigint) from public, anon, authenticated;
grant execute on function public.moody_grant_plan_row(bigint) to service_role;
revoke execute on function public.moody_perk_left(uuid, uuid, text) from public, anon, authenticated, service_role;
revoke execute on function public.moody_perk_units(text, numeric, jsonb, numeric) from public, anon, authenticated;
revoke execute on function public.moody_perk_room(uuid, text) from public, anon, authenticated;
grant execute on function public.moody_perk_room(uuid, text) to service_role;
revoke execute on function public.moody_perk_hold(uuid, text, jsonb, numeric, text) from public, anon, authenticated;
grant execute on function public.moody_perk_hold(uuid, text, jsonb, numeric, text) to service_role;
revoke execute on function public.moody_perk_release(text) from public, anon, authenticated;
grant execute on function public.moody_perk_release(text) to service_role;
revoke execute on function public.moody_perk_charge(uuid, text, jsonb, numeric, text, numeric, uuid, text)
    from public, anon, authenticated;
grant execute on function public.moody_perk_charge(uuid, text, jsonb, numeric, text, numeric, uuid, text)
    to service_role;
revoke execute on function public.moody_plan_version_frozen() from public, anon, authenticated;
