-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Scheduled tasks (`moody/control/schedule.py`): what a person asked to have
-- done at a time, and each time it was due.
--
-- `scheduled_tasks` is one row a task: `next_run_at` its next slot (null while
-- paused or done), `run_at` the first or only time asked for, which an hourly
-- task keeps its minute from, `asked_at` a run asked for now, which waits while
-- the project is busy, `failures` how many runs in a row failed or were missed,
-- and `kept_at` the last time the person set it up or changed it.
-- `scheduled_runs` is one row a slot, never two for one: `needs` the first
-- thing left for the person, `posted` the socials it has posted to, `stopped`
-- whether the person stopped its turn, and `links` what it made.
--
-- `moody_claim_scheduled` turns a due slot into a turn of the project in one
-- transaction, under the project's row and the task's, so no slot runs twice
-- and a busy project waits. The turn's `user_message` carries `scheduled`,
-- which marks words the person did not type: they clear no question the agent
-- waits on (`moody_note_attention`), are no visit's sign that the person wrote
-- (`moody_claim_away`, `moody_finish_away`), and are not learned from
-- (`moody_shared_words`); one another part of the studio wrote, marked `from`,
-- is left out of the same two. `moody_skip_scheduled` records a slot that began no
-- turn, `moody_close_scheduled` closes a run once, and `moody_scheduled_post`
-- lets a run post to each social once.
--
-- Additive: a control plane from before reads and writes as it did.

create table public.scheduled_tasks (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.profiles (id) on delete cascade,
    project_id uuid not null references public.projects (id) on delete cascade,
    title text not null check (char_length(title) between 1 and 80),
    instructions text not null check (char_length(instructions) between 1 and 4000),
    status text not null default 'active' check (status in ('active', 'paused', 'done')),
    paused_reason text check (paused_reason in ('person', 'agent', 'failing', 'unseen')),
    repeats jsonb check (jsonb_typeof(repeats) = 'object'),
    timezone text not null check (char_length(timezone) between 1 and 64),
    run_at timestamptz,
    next_run_at timestamptz,
    asked_at timestamptz,
    may_post jsonb not null default '[]'::jsonb check (jsonb_typeof(may_post) = 'array'),
    may_make_video boolean not null default false,
    made_by text not null check (made_by in ('agent', 'person')),
    failures integer not null default 0 check (failures >= 0),
    kept_at timestamptz not null default now(),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.scheduled_runs (
    id uuid primary key default gen_random_uuid(),
    task_id uuid not null references public.scheduled_tasks (id) on delete cascade,
    user_id uuid not null references public.profiles (id) on delete cascade,
    project_id uuid not null references public.projects (id) on delete cascade,
    due_at timestamptz not null,
    status text not null default 'running' check (status in ('running', 'done', 'needs_you', 'failed', 'missed')),
    turn_id uuid,
    started_at timestamptz not null default now(),
    finished_at timestamptz,
    said text check (char_length(said) <= 200),
    reason text check (char_length(reason) <= 500),
    needs text check (char_length(needs) <= 500),
    links jsonb not null default '[]'::jsonb check (jsonb_typeof(links) = 'array'),
    credits numeric check (credits >= 0),
    posted jsonb not null default '[]'::jsonb check (jsonb_typeof(posted) = 'array'),
    stopped boolean not null default false,
    created_at timestamptz not null default now(),
    unique (task_id, due_at)
);

create index scheduled_tasks_due on public.scheduled_tasks (next_run_at) where status = 'active';
create index scheduled_tasks_asked on public.scheduled_tasks (asked_at) where asked_at is not null;
create index scheduled_tasks_user on public.scheduled_tasks (user_id, status);
create index scheduled_tasks_project on public.scheduled_tasks (project_id);
create index scheduled_runs_user on public.scheduled_runs (user_id, created_at desc);
create index scheduled_runs_project on public.scheduled_runs (project_id, created_at desc);
create index scheduled_runs_task on public.scheduled_runs (task_id, created_at desc);
create index scheduled_runs_running on public.scheduled_runs (project_id) where status = 'running';
alter table public.scheduled_tasks enable row level security;
alter table public.scheduled_runs enable row level security;
revoke all on public.scheduled_tasks, public.scheduled_runs from anon, authenticated;
grant select, insert, update, delete on public.scheduled_tasks, public.scheduled_runs to service_role;

alter table public.project_events drop constraint project_events_kind_check;
alter table public.project_events add constraint project_events_kind_check check (kind in (
    'user_message', 'text', 'thinking', 'tool_start', 'tool_end', 'ask', 'plan', 'library', 'engine', 'screen',
    'preview', 'agent', 'approval', 'approval_result', 'ui', 'usage', 'turn_end', 'error',
    'browser_request', 'browser_claim', 'browser_result', 'browser_state', 'message_read', 'artifact', 'game',
    'unreal_handover', 'memory', 'away', 'schedule'
));

-- As before, and a scheduled message answers no question: its turn leaves one the agent waits on asked
create or replace function public.moody_note_attention()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    if new.kind in ('ask', 'approval') or (new.kind = 'ui' and new.data -> 'waits' = 'true'::jsonb) then
        update projects set attention = 'input' where id = new.project_id and attention is distinct from 'input';
    elsif new.kind = 'approval_result' or (new.kind = 'user_message' and not new.data ? 'scheduled') then
        update projects set attention = null where id = new.project_id and attention is not null;
    elsif new.kind = 'away' then
        update projects set attention = 'done' where id = new.project_id and attention is null;
    elsif new.kind = 'turn_end' then
        update projects set attention = 'done'
        where id = new.project_id
          and (attention is null or (attention = 'input' and not exists (
              select 1 from project_events asked
              where asked.turn_id = new.turn_id
                and (asked.kind = 'ask' or (asked.kind = 'ui' and asked.data -> 'waits' = 'true'::jsonb)))
              and not exists (
              select 1 from project_events opened
              where opened.turn_id = new.turn_id and opened.kind = 'user_message' and opened.data ? 'scheduled')));
    end if;
    return null;
end;
$$;

-- Claim one slot of a task: its run, and the turn that does it. `p_due` is the time it was read at, its `next_run_at`
-- or its `asked_at`, and nothing is claimed where either has moved on, or while the project's turn is alive; `p_next`
-- is its slot after this one, which a task without `repeats` has none of. Returns `{run_id, turn_id, project_id}`.
create function public.moody_claim_scheduled(p_task uuid, p_due timestamptz, p_next timestamptz, p_stale_seconds integer)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    project public.projects;
    task public.scheduled_tasks;
    asked boolean;
    run uuid;
    turn uuid;
begin
    select p.* into project from projects p
    where p.id = (select t.project_id from scheduled_tasks t where t.id = p_task) for update;
    if not found then
        return null;
    end if;
    select * into task from scheduled_tasks where id = p_task for update;
    if not found or task.user_id <> project.user_id then
        return null;
    end if;
    asked := task.asked_at is not null and task.asked_at = p_due;
    if not asked and not coalesce(task.status = 'active' and task.next_run_at = p_due and p_due <= now(), false) then
        return null;
    end if;
    if project.turn_id is not null and project.turn_seen_at > now() - make_interval(secs => p_stale_seconds) then
        return null;
    end if;
    turn := gen_random_uuid();
    insert into scheduled_runs (task_id, user_id, project_id, due_at, turn_id)
    values (task.id, task.user_id, task.project_id, p_due, turn)
    on conflict (task_id, due_at) do nothing
    returning id into run;
    update scheduled_tasks
    set asked_at = null,
        next_run_at = p_next,
        status = case when repeats is null and p_next is null then 'done' else status end,
        paused_reason = case when repeats is null and p_next is null then null else paused_reason end,
        updated_at = now()
    where id = task.id;
    if run is null then
        return null;
    end if;
    if project.turn_id is not null then
        insert into project_events (project_id, turn_id, kind, data) values
            (project.id, project.turn_id, 'error', jsonb_build_object('message', 'The previous turn stopped answering.')),
            (project.id, project.turn_id, 'turn_end', '{}'::jsonb);
    end if;
    update projects
    set turn_id = turn, turn_seen_at = now(), stop_requested = false, updated_at = now()
    where id = project.id;
    insert into project_events (project_id, turn_id, kind, data)
    values (project.id, turn, 'user_message', jsonb_build_object('text', task.instructions, 'scheduled', jsonb_build_object(
        'task_id', task.id, 'run_id', run, 'title', task.title, 'due_at', p_due, 'timezone', task.timezone,
        'may_post', task.may_post, 'may_make_video', task.may_make_video)));
    return jsonb_build_object('run_id', run, 'turn_id', turn, 'project_id', project.id);
end;
$$;

-- Record a slot that begins no turn, as `missed` or `failed` with why, and move the task to `p_next`. `p_due` is as
-- `moody_claim_scheduled` takes it. Returns `{run_id, paused}`, or nothing where the slot has moved on.
create function public.moody_skip_scheduled(
    p_task uuid, p_due timestamptz, p_next timestamptz, p_status text, p_reason text, p_failures_most integer
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    task public.scheduled_tasks;
    run uuid;
    paused boolean;
begin
    -- The project's row before the task's, the order a claim takes them in
    perform 1 from projects p
    where p.id = (select t.project_id from scheduled_tasks t where t.id = p_task) for update;
    select * into task from scheduled_tasks where id = p_task for update;
    if not found or not coalesce(
        task.asked_at = p_due or (task.status = 'active' and task.next_run_at = p_due), false) then
        return null;
    end if;
    insert into scheduled_runs (task_id, user_id, project_id, due_at, status, reason, finished_at)
    values (task.id, task.user_id, task.project_id, p_due, p_status, left(p_reason, 500), now())
    on conflict (task_id, due_at) do nothing
    returning id into run;
    paused := run is not null and task.repeats is not null and task.status = 'active'
        and task.failures + 1 >= p_failures_most;
    update scheduled_tasks
    set asked_at = null,
        failures = failures + case when run is null then 0 else 1 end,
        next_run_at = case when paused then null else p_next end,
        status = case when paused then 'paused' when repeats is null and p_next is null then 'done' else status end,
        paused_reason = case when paused then 'failing' when repeats is null and p_next is null then null
                             else paused_reason end,
        updated_at = now()
    where id = task.id;
    if run is null then
        return null;
    end if;
    update projects set attention = 'done' where id = task.project_id and attention is null;
    return jsonb_build_object('run_id', run, 'paused', paused);
end;
$$;

-- Close a run that is still running, once, and count its task's failures in a row, pausing a repeating task at
-- `p_failures_most`. Returns `{closed, paused}`.
create function public.moody_close_scheduled(
    p_run uuid, p_status text, p_reason text, p_said text, p_links jsonb, p_credits numeric, p_failures_most integer
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    task public.scheduled_tasks;
    run public.scheduled_runs;
    paused boolean := false;
begin
    select t.* into task from scheduled_tasks t
    where t.id = (select r.task_id from scheduled_runs r where r.id = p_run) for update;
    if not found then
        return jsonb_build_object('closed', false, 'paused', false);
    end if;
    update scheduled_runs
    set status = p_status, reason = left(p_reason, 500), said = left(p_said, 200),
        links = coalesce(p_links, '[]'::jsonb), credits = p_credits, finished_at = now()
    where id = p_run and status = 'running'
    returning * into run;
    if not found then
        return jsonb_build_object('closed', false, 'paused', false);
    end if;
    if p_status = 'failed' then
        paused := task.repeats is not null and task.status = 'active' and task.failures + 1 >= p_failures_most;
        update scheduled_tasks
        set failures = failures + 1,
            status = case when paused then 'paused' else status end,
            paused_reason = case when paused then 'failing' else paused_reason end,
            next_run_at = case when paused then null else next_run_at end,
            asked_at = case when paused then null else asked_at end,
            updated_at = now()
        where id = task.id;
    else
        update scheduled_tasks set failures = 0, updated_at = now() where id = task.id;
    end if;
    return jsonb_build_object('closed', true, 'paused', paused);
end;
$$;

-- Whether a running run may post to this social, which it may once: claimed before the post is sent
create function public.moody_scheduled_post(p_run uuid, p_social uuid)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
begin
    update scheduled_runs
    set posted = posted || to_jsonb(p_social::text)
    where id = p_run and status = 'running' and not posted ? p_social::text;
    return found;
end;
$$;

-- Keep a link to what the project's running run made or posted, where its turn is still the project's
create function public.moody_scheduled_link(p_project uuid, p_link jsonb)
returns void
language sql
security definer
set search_path = public
as $$
    update scheduled_runs r
    set links = r.links || jsonb_build_array(p_link)
    from projects p
    where p.id = p_project and r.project_id = p.id and r.turn_id = p.turn_id and r.status = 'running';
$$;

-- A stop leaves no event, so the run it stops is marked as the person asks
create function public.moody_note_scheduled_stop()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    update scheduled_runs set stopped = true
    where project_id = new.id and turn_id = new.turn_id and status = 'running';
    return null;
end;
$$;

create trigger projects_scheduled_stop
    after update of stop_requested on public.projects
    for each row when (new.stop_requested and not old.stop_requested)
    execute function public.moody_note_scheduled_stop();

-- As before, and a scheduled message is not the person writing, neither to claim a visit nor to overtake one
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
            where e.project_id = p.id and e.kind = 'user_message' and not e.data ? 'messages'
                and not e.data ?| array['scheduled', 'from']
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

create or replace function public.moody_finish_away(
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
                      where e.project_id = run.project_id and e.kind = 'user_message' and not e.data ?| array['scheduled', 'from']
                        and e.created_at > run.created_at)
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

-- As before, without the messages a scheduled task wrote, which nothing learns from or searches
create or replace view public.moody_shared_words with (security_invoker = true) as
select p.user_id, e.project_id, e.id as event_id, e.kind, e.created_at as said_at, e.data, e.id > p.learned_event as unread
from public.projects p
join public.project_events e on e.project_id = p.id
where p.memory and e.kind in ('user_message', 'text', 'ask')
    and e.data ->> 'agent_id' is null and e.data ->> 'partial' is null and not e.data ? 'messages' and not e.data ? 'linked'
    and not e.data ?| array['scheduled', 'from']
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

revoke execute on function public.moody_claim_scheduled(uuid, timestamptz, timestamptz, integer) from public, anon, authenticated;
grant execute on function public.moody_claim_scheduled(uuid, timestamptz, timestamptz, integer) to service_role;
revoke execute on function public.moody_skip_scheduled(uuid, timestamptz, timestamptz, text, text, integer) from public, anon, authenticated;
grant execute on function public.moody_skip_scheduled(uuid, timestamptz, timestamptz, text, text, integer) to service_role;
revoke execute on function public.moody_close_scheduled(uuid, text, text, text, jsonb, numeric, integer) from public, anon, authenticated;
grant execute on function public.moody_close_scheduled(uuid, text, text, text, jsonb, numeric, integer) to service_role;
revoke execute on function public.moody_scheduled_post(uuid, uuid) from public, anon, authenticated;
grant execute on function public.moody_scheduled_post(uuid, uuid) to service_role;
revoke execute on function public.moody_scheduled_link(uuid, jsonb) from public, anon, authenticated;
grant execute on function public.moody_scheduled_link(uuid, jsonb) to service_role;
revoke execute on function public.moody_note_scheduled_stop() from public, anon, authenticated;
grant execute on function public.moody_note_scheduled_stop() to service_role;
