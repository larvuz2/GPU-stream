-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Work while the person is away (`moody/control/away.py`).
--
-- `profiles.last_seen_at` is when the person was last present; a profile with
-- none is never visited, so nothing runs for work from before this.
-- `away_next_at` is the time drawn for the next visit and `away_rests` that
-- none is until the person is back; presence clears both. `away_runs` is one
-- row a visit: `held` the credits one under way may still charge, `credits`
-- what it charged, which only a delivered one does, and `cost_usd` what it
-- cost Moody. A row outlives its project, so deleting one resets no limit.
--
-- `moody_claim_away` claims the visits whose time has passed, holding every
-- bound on who, what, and how much; one claim runs at a time (an advisory
-- lock), and each account is read under its row's lock. `moody_finish_away`
-- closes a visit: a delivered one the person has not overtaken is charged
-- (`moody_charge`, once per reference), never past what it held, and written
-- as an `away` event, with a take's card after it, in one transaction.
--
-- Additive: a control plane from before reads and writes as it did.

alter table public.profiles
    add column if not exists last_seen_at timestamptz,
    add column if not exists timezone text,
    add column if not exists away_next_at timestamptz,
    add column if not exists away_rests boolean not null default false;
create index if not exists profiles_last_seen on public.profiles (last_seen_at) where last_seen_at is not null;

create table public.away_runs (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.profiles (id) on delete cascade,
    project_id uuid references public.projects (id) on delete set null,
    status text not null default 'claimed' check (status in ('claimed', 'delivered', 'passed', 'failed', 'overtaken')),
    level text not null,
    held numeric not null default 0 check (held >= 0),
    cost_usd numeric not null default 0 check (cost_usd >= 0),
    credits numeric not null default 0 check (credits >= 0),
    plan jsonb,
    event_id bigint,
    created_at timestamptz not null default now(),
    finished_at timestamptz
);

create index away_runs_user on public.away_runs (user_id, created_at desc);
create index away_runs_project on public.away_runs (project_id, created_at desc);
create index away_runs_created on public.away_runs (created_at);
alter table public.away_runs enable row level security;
revoke all on public.away_runs from anon, authenticated;
grant select, insert, update, delete on public.away_runs to service_role;

alter table public.project_events drop constraint project_events_kind_check;
alter table public.project_events add constraint project_events_kind_check check (kind in (
    'user_message', 'text', 'thinking', 'tool_start', 'tool_end', 'ask', 'plan', 'library', 'engine', 'screen',
    'preview', 'agent', 'approval', 'approval_result', 'ui', 'usage', 'turn_end', 'error',
    'browser_request', 'browser_claim', 'browser_result', 'browser_state', 'message_read', 'artifact', 'game',
    'unreal_handover', 'memory', 'away'
));

-- As before, and an `away` event is something the person has not seen; a question that waits for them stays asked
create or replace function public.moody_note_attention()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    if new.kind in ('ask', 'approval') or (new.kind = 'ui' and new.data -> 'waits' = 'true'::jsonb) then
        update projects set attention = 'input' where id = new.project_id and attention is distinct from 'input';
    elsif new.kind in ('user_message', 'approval_result') then
        update projects set attention = null where id = new.project_id and attention is not null;
    elsif new.kind = 'away' then
        update projects set attention = 'done' where id = new.project_id and attention is null;
    elsif new.kind = 'turn_end' then
        update projects set attention = 'done'
        where id = new.project_id
          and (attention is null or (attention = 'input' and not exists (
              select 1 from project_events asked
              where asked.turn_id = new.turn_id
                and (asked.kind = 'ask' or (asked.kind = 'ui' and asked.data -> 'waits' = 'true'::jsonb)))));
    end if;
    return null;
end;
$$;

create function public.moody_claim_away(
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
            where e.project_id = p.id and e.kind = 'user_message' and not e.data ? 'messages'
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

-- Returns `{status, credits}`. A visit no longer claimed (closed as dead, say) keeps its status and charges nothing
create function public.moody_finish_away(
    p_run uuid, p_status text, p_cost_usd numeric, p_data jsonb, p_card jsonb, p_plan jsonb, p_agent_credits numeric,
    p_agent_usd numeric, p_images_credits numeric, p_images_usd numeric, p_stale_seconds integer
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    run public.away_runs;
    project public.projects;
    outcome text := p_status;
    taken numeric := 0;
    written bigint;
begin
    select * into run from away_runs where id = p_run for update;
    if not found then
        raise exception 'no_away_run' using errcode = 'P0001';
    end if;
    if run.status <> 'claimed' then
        update away_runs set cost_usd = greatest(cost_usd, p_cost_usd) where id = p_run;
        return jsonb_build_object('status', run.status, 'credits', run.credits);
    end if;
    if outcome = 'delivered' then
        -- The lock a message takes, so none arrives between this look and the event
        select * into project from projects where id = run.project_id for update;
        if not found
           or (project.turn_id is not null and project.turn_seen_at > now() - make_interval(secs => p_stale_seconds))
           or exists (select 1 from project_events e
                      where e.project_id = run.project_id and e.kind = 'user_message' and e.created_at > run.created_at)
        then
            outcome := 'overtaken';
        else
            perform moody_charge(run.user_id, least(p_agent_credits, run.held), 'agent', p_agent_usd, run.project_id,
                                 'away:' || p_run || ':agent');
            perform moody_charge(run.user_id, least(p_images_credits, greatest(run.held - p_agent_credits, 0)), 'images',
                                 p_images_usd, run.project_id, 'away:' || p_run || ':images');
            -- What was taken, which is less than asked where the account could not pay it all
            select coalesce(sum(allowance - delta), 0) into taken from credit_ledger
            where reference in ('away:' || p_run || ':agent', 'away:' || p_run || ':images');
            insert into project_events (project_id, turn_id, kind, data)
            values (run.project_id, null, 'away', p_data || jsonb_build_object('credits', taken))
            returning id into written;
            if p_card is not null then
                insert into project_events (project_id, turn_id, kind, data) values (run.project_id, null, 'ui', p_card);
            end if;
        end if;
    end if;
    update away_runs set status = outcome, held = 0, cost_usd = p_cost_usd, credits = taken, plan = p_plan,
                         event_id = written, finished_at = now()
    where id = p_run;
    return jsonb_build_object('status', outcome, 'credits', taken);
end;
$$;

revoke execute on function public.moody_claim_away(integer, integer, integer, integer, numeric, numeric, jsonb, numeric, numeric, numeric, integer, integer, boolean, text) from public, anon, authenticated;
grant execute on function public.moody_claim_away(integer, integer, integer, integer, numeric, numeric, jsonb, numeric, numeric, numeric, integer, integer, boolean, text) to service_role;
revoke execute on function public.moody_finish_away(uuid, text, numeric, jsonb, jsonb, jsonb, numeric, numeric, numeric, numeric, integer) from public, anon, authenticated;
grant execute on function public.moody_finish_away(uuid, text, numeric, jsonb, jsonb, jsonb, numeric, numeric, numeric, numeric, integer) to service_role;
