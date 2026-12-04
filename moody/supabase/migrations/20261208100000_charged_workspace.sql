-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The agent's workspace is charged as the machine it is.
--
-- The control plane asks for a project's workspace at its tier's price a
-- minute, the cost plus the margin of `compute`, as every machine is asked
-- for, and `moody_charge_session` charges its minutes at that rate under
-- `compute`; the reconciler stops it, as every machine with a rate, once its
-- account's credits run out. So a new workspace at a rate above nothing is
-- refused as `insufficient_credits` where the account's credits do not pay a
-- minute of it. One already open is still answered with as it stands, since it
-- is the project's one workspace and the reconciler ends it at a balance of
-- nothing. The rest is as before: a workspace is no first minute for the
-- account's other machines to cover, and an operator's cap on an account's
-- machines does not count it.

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
        if p_credits_per_minute > 0 and profile.credits < p_credits_per_minute then
            raise exception 'insufficient_credits' using errcode = 'P0001';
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
