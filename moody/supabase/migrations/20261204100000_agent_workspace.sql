-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The agent's workspace: the computer a project's agent runs its own commands
-- on (ffmpeg, Python, `treg`, the connected services), a session of the app
-- `workspace` that no person starts, sees, or pays for. Its rules are the
-- database's, as every session's are, so they hold for any number of the
-- control plane's containers asking at once:
--
-- - **One per project.** An ask for a project whose workspace is open is
--   answered with that session, not a second one. Every ask of an account
--   waits on its profile's row (`for update`), so of two asks for one project
--   the second finds what the first made; the unique index below refuses a
--   second open workspace of a project whatever asks for it.
-- - **A pool of its own.** Workspaces are counted apart from the apps'
--   machines, against the capacity the caller gives for them, so the agent's
--   own work neither takes the places people's machines start in nor waits
--   behind them; `moody_claim_queued` fills each pool from its own queue, and a
--   queue position counts only the sessions ahead in the same pool.
-- - **No credits.** A workspace costs nothing a minute, so it needs no credits
--   to start, is no first minute for the account's other machines to cover, and
--   an operator's cap on an account's machines (`profiles.max_sessions`) does
--   not count it; `p_account_seats` bounds how many an account has open at once
--   instead, refused as `account_seats`.
--
-- The caller may name the id a new session takes (`p_id`): the row that comes
-- back has it only where this ask made the session, which is how the caller
-- knows whether its start is its own to hand to a job.

create unique index if not exists sessions_one_workspace on public.sessions (project_id)
    where app = 'workspace' and status in ('queued', 'starting', 'running');

drop function public.moody_request_session(uuid, text, text, text, integer, integer, uuid, integer);

create function public.moody_request_session(
    p_user uuid, p_app text, p_tier text, p_region text, p_credits_per_minute integer, p_capacity integer,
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
    committed integer;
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

-- Fills each pool's free places from its own queue, oldest first: the apps'
-- up to `p_capacity`, the workspaces' up to `p_workspace_capacity`, which a
-- caller that names none leaves queued.
drop function public.moody_claim_queued(integer);

create function public.moody_claim_queued(p_capacity integer, p_workspace_capacity integer default 0)
returns setof public.sessions
language plpgsql
security definer
set search_path = public
as $$
declare
    running integer;
    working integer;
begin
    perform pg_advisory_xact_lock(hashtext('moody_capacity'));
    select count(*) filter (where app <> 'workspace'), count(*) filter (where app = 'workspace')
    into running, working
    from sessions where status in ('starting', 'running');
    return query
    update sessions set status = 'starting', claimed_at = now()
    where id in (
        (select id from sessions where status = 'queued' and app <> 'workspace'
         order by created_at limit greatest(p_capacity - running, 0))
        union all
        (select id from sessions where status = 'queued' and app = 'workspace'
         order by created_at limit greatest(p_workspace_capacity - working, 0))
    )
    returning *;
end;
$$;

-- A queued session's place among those waiting in its own pool.
create or replace function public.moody_queue_position(p_session uuid)
returns integer
language sql
stable
security definer
set search_path = public
as $$
    select count(*)::integer from sessions queued, sessions own
    where own.id = p_session and own.status = 'queued'
      and queued.status = 'queued' and queued.created_at <= own.created_at
      and (queued.app = 'workspace') = (own.app = 'workspace');
$$;

revoke execute on function public.moody_request_session(uuid, text, text, text, integer, integer, uuid, integer, integer, uuid)
    from public, anon, authenticated;
grant execute on function public.moody_request_session(uuid, text, text, text, integer, integer, uuid, integer, integer, uuid)
    to service_role;
revoke execute on function public.moody_claim_queued(integer, integer) from public, anon, authenticated;
grant execute on function public.moody_claim_queued(integer, integer) to service_role;
revoke execute on function public.moody_queue_position(uuid) from public, anon, authenticated;
grant execute on function public.moody_queue_position(uuid) to service_role;
