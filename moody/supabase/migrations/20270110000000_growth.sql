-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A channel run toward a goal (STUDIO.md, Growth; `moody/control/growth.py`):
--
-- - `growth_plans`: what the person wants of the channel, one per project.
-- - `growth_posts`: every post sent to Instagram, TikTok, YouTube, or X, with
--   its label and when it is next to be read (`next_read_at`; null once the
--   schedule is over). `tried_at` is the last time a read of it was claimed.
-- - `growth_readings`: what a network said of one post at one time.
-- - `growth_theories`: the agent's theories; the status is worked out in code.
-- - `growth_runs`: the reviews Moody starts by itself in `auto`, one per
--   project and UTC day. `held` is what a running one has been allowed to
--   spend on videos, `slots` the posts it was allowed and neither kept nor gave
--   back, each the time it was allowed, which count to that week closed or not,
--   and `machines` the sessions it started, stopped as it closes.
--
-- The functions hold what two workers could race for: a due reading is claimed
-- once, a day's run is claimed once and started only where no turn runs, and
-- `moody_growth_allow` answers whether an unattended run may post or make a
-- video under a lock on the project's plan, so neither cap is passed by two
-- calls at once, and a pause waits for no one.
--
-- A run's opening message is Moody's, marked `from: growth`, and counts as
-- nothing the person said: it is left out of what the account's memory learns
-- from and of what makes a project one the person is working on.
--
-- All go with their project. Only the control plane reaches them, as the first
-- migration's rule says. Running this twice changes nothing.

create table if not exists public.growth_plans (
    project_id uuid primary key references public.projects (id) on delete cascade,
    objective text not null check (char_length(objective) between 1 and 1000),
    metric text not null check (metric in ('views', 'profile_visits', 'followers', 'shares', 'saves', 'comments')),
    target numeric check (target > 0 and target <= 1000000000000),
    networks text[] not null check (
        cardinality(networks) between 1 and 4 and networks <@ array['instagram', 'tiktok', 'youtube', 'x']
    ),
    lanes jsonb not null check (jsonb_typeof(lanes) = 'array' and jsonb_array_length(lanes) between 1 and 6),
    posts_per_week integer not null check (posts_per_week between 1 and 50),
    credits_per_week numeric not null check (credits_per_week >= 0 and credits_per_week <= 1000000),
    mode text not null default 'ask' check (mode in ('ask', 'auto')),
    paused boolean not null default false,
    notes text not null default '' check (char_length(notes) <= 2000),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);
alter table public.growth_plans enable row level security;
revoke all on public.growth_plans from anon, authenticated;

create table if not exists public.growth_theories (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    claim text not null check (char_length(claim) between 1 and 500),
    because text not null default '' check (char_length(because) <= 1000),
    post_ids jsonb not null default '[]' check (jsonb_typeof(post_ids) = 'array' and jsonb_array_length(post_ids) <= 20),
    second integer check (second between 0 and 3600),
    test text not null check (char_length(test) between 1 and 500),
    status text not null default 'testing' check (status in ('testing', 'held', 'failed', 'unclear', 'dropped')),
    note text not null default '' check (char_length(note) <= 500),
    made_at timestamptz not null default now(),
    closed_at timestamptz
);
create index if not exists growth_theories_project on public.growth_theories (project_id, made_at desc);
alter table public.growth_theories enable row level security;
revoke all on public.growth_theories from anon, authenticated;

create table if not exists public.growth_posts (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    social_id uuid references public.social_accounts (id) on delete set null,
    network text not null check (network in ('instagram', 'tiktok', 'youtube', 'x')),
    request_id text not null default '' check (char_length(request_id) <= 200),
    platform_post_id text not null default '' check (char_length(platform_post_id) <= 200),
    url text check (char_length(url) <= 2000),
    posted_at timestamptz not null default now(),
    title text not null default '' check (char_length(title) <= 200),
    caption text not null default '' check (char_length(caption) <= 5000),
    asset_id uuid references public.assets (id) on delete set null,
    tag text check (char_length(tag) <= 100),
    seconds numeric check (seconds >= 0),
    lane text not null default '' check (char_length(lane) <= 60),
    hook text not null default '' check (char_length(hook) <= 300),
    theory_id uuid references public.growth_theories (id) on delete set null,
    status text not null default 'publishing' check (status in ('publishing', 'live', 'failed')),
    turn_id uuid,
    next_read_at timestamptz,
    tried_at timestamptz,
    created_at timestamptz not null default now()
);
create index if not exists growth_posts_project on public.growth_posts (project_id, posted_at desc);
create index if not exists growth_posts_due on public.growth_posts (next_read_at) where next_read_at is not null;
create unique index if not exists growth_posts_request on public.growth_posts (project_id, network, request_id)
    where request_id <> '';
alter table public.growth_posts enable row level security;
revoke all on public.growth_posts from anon, authenticated;

create table if not exists public.growth_readings (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    post_id uuid not null references public.growth_posts (id) on delete cascade,
    at timestamptz not null default now(),
    metrics jsonb not null check (jsonb_typeof(metrics) = 'object'),
    curve jsonb not null default '[]' check (jsonb_typeof(curve) = 'array'),
    sources jsonb not null default '[]' check (jsonb_typeof(sources) = 'array')
);
create index if not exists growth_readings_project on public.growth_readings (project_id, at);
create index if not exists growth_readings_post on public.growth_readings (post_id, at desc);
alter table public.growth_readings enable row level security;
revoke all on public.growth_readings from anon, authenticated;

create table if not exists public.growth_runs (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    turn_id uuid,
    status text not null default 'running' check (status in ('running', 'done', 'failed')),
    at timestamptz not null default now(),
    ended_at timestamptz,
    credits numeric not null default 0,
    held numeric not null default 0 check (held >= 0),
    slots timestamptz[] not null default '{}',
    machines uuid[] not null default '{}',
    summary text not null default '' check (char_length(summary) <= 500)
);
create unique index if not exists growth_runs_day on public.growth_runs (project_id, (((at at time zone 'utc'))::date));
create unique index if not exists growth_runs_one on public.growth_runs (project_id) where status = 'running';
create index if not exists growth_runs_turn on public.growth_runs (turn_id) where turn_id is not null;
create index if not exists growth_runs_open on public.growth_runs (at) where status = 'running';
alter table public.growth_runs enable row level security;
revoke all on public.growth_runs from anon, authenticated;

grant select, insert, update, delete on public.growth_plans, public.growth_theories, public.growth_posts,
    public.growth_readings, public.growth_runs to service_role;

-- The posts due a reading, at most `p_limit`, of projects with a plan. Each is leased for `p_lease_seconds`, after
-- which one whose reading was never kept is due again
create or replace function public.moody_growth_claim_readings(p_limit integer, p_lease_seconds integer)
returns setof public.growth_posts
language sql
security definer
set search_path = public
as $$
    with due as (
        select p.id from growth_posts p
        where p.next_read_at <= now() and p.status <> 'failed'
            and exists (select 1 from growth_plans g where g.project_id = p.project_id)
        order by p.next_read_at
        limit p_limit
        for update skip locked
    )
    update growth_posts p set next_read_at = now() + make_interval(secs => p_lease_seconds), tried_at = now()
    from due where p.id = due.id
    returning p.*;
$$;

-- The posts of one project since `p_since` not tried in the last `p_fresh_seconds`, newest first, at most `p_limit`
create or replace function public.moody_growth_claim_refresh(
    p_project uuid, p_since timestamptz, p_fresh_seconds integer, p_limit integer
)
returns setof public.growth_posts
language sql
security definer
set search_path = public
as $$
    with wanted as (
        select p.id from growth_posts p
        where p.project_id = p_project and p.posted_at >= p_since and p.status <> 'failed'
            and (p.tried_at is null or p.tried_at < now() - make_interval(secs => p_fresh_seconds))
        order by p.posted_at desc
        limit p_limit
        for update skip locked
    )
    update growth_posts p set tried_at = now() from wanted where p.id = wanted.id
    returning p.*;
$$;

-- What a run has charged since `p_since`, by when each charge was made: the project's while it ran, any made under its
-- turn since, and the time of the machines it started until they stopped
create or replace function public.moody_growth_spent(p_run uuid, p_since timestamptz default '-infinity')
returns numeric
language sql
stable
security definer
set search_path = public
as $$
    select coalesce(greatest(sum(l.allowance - l.delta), 0), 0)
    from growth_runs r
    join projects p on p.id = r.project_id
    join credit_ledger l on l.user_id = p.user_id and l.created_at >= greatest(r.at, p_since)
        and ((l.project_id = r.project_id and l.created_at <= coalesce(r.ended_at, 'infinity'))
             or (r.turn_id is not null and l.reference like '%' || r.turn_id::text || '%')
             or l.session_id = any (r.machines))
    where r.id = p_run;
$$;

-- The runs that bear on the week that began at `p_since`, those of the week before among them, since one may charge past
-- its end: all each charged (`credits`), what of it the week was charged (`week`), what counts to the week's cap
-- (`counted`, for a running one at least what it was allowed to spend and the week before has not been charged), and the
-- posts it was allowed this week that none was kept for (`posts`)
create or replace function public.moody_growth_week(p_project uuid, p_since timestamptz)
returns jsonb
language sql
stable
security definer
set search_path = public
as $$
    select coalesce(jsonb_agg(jsonb_build_object(
        'id', r.id,
        'credits', spent.total,
        'week', spent.week,
        'counted', case when r.status = 'running' then greatest(spent.week, r.held - (spent.total - spent.week))
                        else spent.week end,
        'posts', (select count(*) from unnest(r.slots) slot where slot >= p_since))), '[]'::jsonb)
    from growth_runs r
    cross join lateral (select moody_growth_spent(r.id) as total, moody_growth_spent(r.id, p_since) as week) spent
    where r.project_id = p_project and r.at >= p_since - interval '7 days';
$$;

-- Claim the day's run of a project: auto, not paused, no live turn, none running, and none yet this UTC day
create or replace function public.moody_growth_claim_run(p_project uuid, p_stale_seconds integer)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
    claimed uuid;
begin
    perform 1 from growth_plans where project_id = p_project and mode = 'auto' and not paused for update;
    if not found then
        return null;
    end if;
    perform 1 from projects where id = p_project
        and (turn_id is null or turn_seen_at <= now() - make_interval(secs => p_stale_seconds));
    if not found then
        return null;
    end if;
    insert into growth_runs (project_id) values (p_project) on conflict do nothing returning id into claimed;
    return claimed;
end;
$$;

-- Start a claimed run's turn as a message starts one (`moody_begin_turn`), its message marked as Moody's; null where
-- it may not start now. What the project asks of the person's attention is left as it was, since they said nothing
create or replace function public.moody_growth_begin_run(p_run uuid, p_user uuid, p_text text, p_stale_seconds integer)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
    run public.growth_runs;
    project public.projects;
    turn uuid;
begin
    select * into run from growth_runs where id = p_run;
    if not found then
        return null;
    end if;
    perform 1 from growth_plans where project_id = run.project_id and mode = 'auto' and not paused for update;
    if not found then
        return null;
    end if;
    select * into run from growth_runs where id = p_run and status = 'running' and turn_id is null for update;
    if not found then
        return null;
    end if;
    select * into project from projects where id = run.project_id and user_id = p_user for update;
    if not found
       or (project.turn_id is not null and project.turn_seen_at > now() - make_interval(secs => p_stale_seconds)) then
        return null;
    end if;
    turn := moody_begin_turn(run.project_id, p_user, p_text, p_stale_seconds);
    update project_events set data = data || jsonb_build_object('from', 'growth', 'run_id', p_run)
    where project_id = run.project_id and turn_id = turn and kind = 'user_message';
    update projects set attention = project.attention where id = run.project_id;
    update growth_runs set turn_id = turn where id = p_run;
    return turn;
end;
$$;

-- Whether the run of a turn may post (`p_kind` 'post') or make a video ('video') now without asking: '' where it may,
-- else the reason's code. A post allowed takes one of the week's posts until it is kept or given back
-- (`moody_growth_release`); a video allowed holds its credits against the week's
create or replace function public.moody_growth_allow(
    p_project uuid, p_turn uuid, p_kind text, p_network text, p_lane text, p_credits numeric,
    p_week_since timestamptz, p_stale_seconds integer
)
returns text
language plpgsql
security definer
set search_path = public
as $$
declare
    plan public.growth_plans;
    run public.growth_runs;
    posts integer;
    total numeric;
    charged numeric;
    mine numeric;
    others numeric;
begin
    select * into plan from growth_plans where project_id = p_project for update;
    if not found then
        return 'no_run';
    end if;
    select * into run from growth_runs
    where project_id = p_project and turn_id = p_turn and status = 'running' for update;
    if not found then
        return 'no_run';
    end if;
    if plan.paused then
        return 'paused';
    end if;
    if plan.mode <> 'auto' then
        return 'not_auto';
    end if;
    perform 1 from projects where id = p_project and turn_id = p_turn and not stop_requested
        and turn_seen_at > now() - make_interval(secs => p_stale_seconds);
    if not found then
        return 'no_run';
    end if;
    if exists (select 1 from project_events e where e.project_id = p_project and e.turn_id = p_turn
               and e.kind = 'user_message' and e.data ? 'queued') then
        return 'wrote';
    end if;
    if coalesce(p_network, '') <> '' and not p_network = any (plan.networks) then
        return 'network';
    end if;
    if coalesce(p_lane, '') <> '' and not exists (
        select 1 from jsonb_array_elements(plan.lanes) lane where lane ->> 'name' = p_lane) then
        return 'lane';
    end if;
    if p_kind = 'post' then
        if coalesce(p_network, '') = '' then
            return 'network';
        end if;
        if coalesce(p_lane, '') = '' then
            return 'lane';
        end if;
        select (select count(*) from growth_posts g
                where g.project_id = p_project and g.posted_at >= p_week_since and g.status <> 'failed')
             + (select count(*) from growth_runs r cross join lateral unnest(r.slots) slot
                where r.project_id = p_project and slot >= p_week_since)
        into posts;
        if posts >= plan.posts_per_week then
            return 'posts';
        end if;
        update growth_runs set slots = slots || now() where id = run.id;
    elsif p_kind = 'video' then
        if p_credits is null or p_credits < 0 or p_credits = 'NaN' then
            return 'credits';
        end if;
        total := moody_growth_spent(run.id);
        charged := moody_growth_spent(run.id, p_week_since);
        mine := greatest(charged, run.held - (total - charged));
        select coalesce(sum(moody_growth_spent(r.id, p_week_since)), 0) into others
        from growth_runs r
        where r.project_id = p_project and r.at >= p_week_since - interval '7 days' and r.id <> run.id;
        -- Nothing is left once the charges reach the cap; a hold as large as what is left still stands
        if others + charged >= plan.credits_per_week or others + mine + p_credits > plan.credits_per_week then
            return 'credits';
        end if;
        update growth_runs set held = total - charged + mine + p_credits where id = run.id;
    else
        return 'no_run';
    end if;
    return '';
end;
$$;

-- A post of a turn's run was kept, and so counts as a post from now on, or surely did not go out: one slot is given back
create or replace function public.moody_growth_release(p_project uuid, p_turn uuid)
returns void
language sql
security definer
set search_path = public
as $$
    update growth_runs set slots = slots[2:] where project_id = p_project and turn_id = p_turn;
$$;

-- Keep a session as the running run's: one started while the run's turn is the project's, or one that takes the place of
-- a session the run started
create or replace function public.moody_growth_keep_machine(p_project uuid, p_session uuid, p_replaces uuid default null)
returns void
language sql
security definer
set search_path = public
as $$
    update growth_runs r set machines = r.machines || p_session
    from projects p
    where r.project_id = p_project and p.id = p_project and r.status = 'running' and not p_session = any (r.machines)
        and case when p_replaces is null then p.turn_id = r.turn_id else p_replaces = any (r.machines) end;
$$;

-- Close a running run as done or failed, with what it charged and its summary; one closed already stays as it was
create or replace function public.moody_growth_close_run(p_run uuid, p_status text, p_summary text, p_ended timestamptz)
returns void
language plpgsql
security definer
set search_path = public
as $$
begin
    update growth_runs set ended_at = p_ended where id = p_run and status = 'running';
    if found then
        update growth_runs set status = p_status, summary = left(coalesce(p_summary, ''), 500),
            credits = moody_growth_spent(p_run), held = 0
        where id = p_run;
    end if;
end;
$$;

revoke execute on function public.moody_growth_claim_readings(integer, integer) from public, anon, authenticated;
grant execute on function public.moody_growth_claim_readings(integer, integer) to service_role;
revoke execute on function public.moody_growth_claim_refresh(uuid, timestamptz, integer, integer) from public, anon, authenticated;
grant execute on function public.moody_growth_claim_refresh(uuid, timestamptz, integer, integer) to service_role;
revoke execute on function public.moody_growth_spent(uuid, timestamptz) from public, anon, authenticated;
grant execute on function public.moody_growth_spent(uuid, timestamptz) to service_role;
revoke execute on function public.moody_growth_week(uuid, timestamptz) from public, anon, authenticated;
grant execute on function public.moody_growth_week(uuid, timestamptz) to service_role;
revoke execute on function public.moody_growth_claim_run(uuid, integer) from public, anon, authenticated;
grant execute on function public.moody_growth_claim_run(uuid, integer) to service_role;
revoke execute on function public.moody_growth_begin_run(uuid, uuid, text, integer) from public, anon, authenticated;
grant execute on function public.moody_growth_begin_run(uuid, uuid, text, integer) to service_role;
revoke execute on function public.moody_growth_allow(uuid, uuid, text, text, text, numeric, timestamptz, integer) from public, anon, authenticated;
grant execute on function public.moody_growth_allow(uuid, uuid, text, text, text, numeric, timestamptz, integer) to service_role;
revoke execute on function public.moody_growth_keep_machine(uuid, uuid, uuid) from public, anon, authenticated;
grant execute on function public.moody_growth_keep_machine(uuid, uuid, uuid) to service_role;
revoke execute on function public.moody_growth_release(uuid, uuid) from public, anon, authenticated;
grant execute on function public.moody_growth_release(uuid, uuid) to service_role;
revoke execute on function public.moody_growth_close_run(uuid, text, text, timestamptz) from public, anon, authenticated;
grant execute on function public.moody_growth_close_run(uuid, text, text, timestamptz) to service_role;

-- A run's message is not the person's words: what the memory learns from and searches, and what makes a project one
-- visited while they are away, both as before without it
create or replace view public.moody_shared_words with (security_invoker = true) as
select p.user_id, e.project_id, e.id as event_id, e.kind, e.created_at as said_at, e.data, e.id > p.learned_event as unread
from public.projects p
join public.project_events e on e.project_id = p.id
where p.memory and e.kind in ('user_message', 'text', 'ask')
    and e.data ->> 'agent_id' is null and e.data ->> 'partial' is null and not e.data ? 'messages' and not e.data ? 'linked' and not e.data ?| array['scheduled', 'from']
    and (not p.outside_content or (
        e.kind = 'user_message' and not e.data ? 'ui' and not exists (
            select 1
            from public.project_events offered
            cross join lateral jsonb_path_query(offered.data, '$.options[*]') given (option)
            where offered.project_id = e.project_id and offered.kind in ('ask', 'away')
                and public.moody_memory_key(coalesce(given.option ->> 'label', given.option #>> '{}'))
                    = public.moody_memory_key(e.data ->> 'text')
        )
    ));
revoke all on public.moody_shared_words from anon, authenticated;

create or replace function public.moody_claim_away(
    p_limit integer, p_away_minutes integer, p_recent_days integer, p_messages integer, p_spend_share numeric,
    p_credit_usd numeric, p_crew_credits jsonb, p_floor_credits numeric, p_usd_per_credit numeric,
    p_day_usd numeric, p_dead_seconds integer, p_stale_seconds integer, p_on_default boolean, p_level_default text
)
returns setof public.away_runs
language plpgsql
security definer
set search_path = public
as $$
declare
    person public.profiles;
    run public.away_runs;
    worked uuid;
    chosen text;
    holding numeric;
    spent numeric;
    claimed integer := 0;
begin
    perform pg_advisory_xact_lock(hashtext('moody_claim_away'));
    update away_runs a set status = 'failed', held = 0, finished_at = now()
    where a.status = 'claimed' and a.created_at < now() - make_interval(secs => p_dead_seconds);
    -- The deployment's brake: today's cost, a visit still open counting as all it holds
    select coalesce(sum(case when a.status = 'claimed' then greatest(a.cost_usd, a.held * p_usd_per_credit) else a.cost_usd end), 0)
    into spent
    from away_runs a where a.created_at >= date_trunc('day', now() at time zone 'utc') at time zone 'utc';

    for person in
        select * from profiles p
        where p.away_next_at <= now()
          and p.last_seen_at <= now() - make_interval(mins => p_away_minutes)
          and coalesce(p.settings ->> 'away_work', p_on_default::text) = 'true'
        order by p.away_next_at
        for update skip locked
    loop
        exit when claimed >= p_limit;
        continue when exists (select 1 from away_runs a where a.user_id = person.id and a.status = 'claimed');
        chosen := coalesce(person.settings ->> 'away_budget', p_level_default);
        if not p_crew_credits ? chosen then
            chosen := p_level_default;
        end if;
        -- What is left of the day's limit, what the account can spend, and what the crew could cost, the least of them
        select least(
            chosen::numeric / p_credit_usd - coalesce(sum(a.credits), 0),
            person.credits + moody_week_left(person),
            (p_crew_credits ->> chosen)::numeric)
        into holding
        from away_runs a
        where a.user_id = person.id and coalesce(a.finished_at, a.created_at) > now() - interval '24 hours';
        if not coalesce(person.settings ? 'away_budget', false) then
            holding := least(holding, (person.credits + moody_week_left(person)) * p_spend_share);
        end if;

        -- The project written in last, one not visited since before one visited; a visit that passed or failed
        -- is not tried again until the person writes there
        worked := null;
        select p.id into worked
        from projects p
        cross join lateral (
            select max(e.created_at) as said_at, count(*) as messages from project_events e
            where e.project_id = p.id and e.kind = 'user_message' and not e.data ? 'messages' and not e.data ?| array['scheduled', 'from']
        ) said
        where p.user_id = person.id
          and (p.turn_id is null or p.turn_seen_at <= now() - make_interval(secs => p_stale_seconds))
          and said.said_at > now() - make_interval(days => p_recent_days)
          and (said.messages >= p_messages or exists (select 1 from assets x where x.project_id = p.id))
          and not exists (
              select 1 from away_runs a
              where a.project_id = p.id and a.status in ('passed', 'failed') and a.created_at > said.said_at)
        order by exists (select 1 from away_runs a where a.project_id = p.id and a.created_at > said.said_at),
                 said.said_at desc
        limit 1;

        -- A time the deployment's brake holds back stays due
        continue when spent + holding * p_usd_per_credit > p_day_usd;
        -- Otherwise the time is used; where nothing is claimed, the next one is drawn
        update profiles set away_next_at = null where id = person.id;
        continue when worked is null or holding < p_floor_credits;
        insert into away_runs (user_id, project_id, level, held) values (person.id, worked, chosen, round(holding, 3))
        returning * into run;
        claimed := claimed + 1;
        spent := spent + holding * p_usd_per_credit;
        return next run;
    end loop;
end;
$$;
