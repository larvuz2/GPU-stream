-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A person runs as many machines as their work needs: several in one project,
-- and more in other projects at the same time. The account's cap on open
-- sessions becomes a brake an operator may put on one account (`null`: none),
-- and every account on the old default of one is lifted.
--
-- What bounds machines is paying for them. A start needs the credits for a
-- first minute of every machine the account has open with the new one among
-- them, refused with `credits_committed` where the account has the credits for
-- the new machine's minute alone, and the per-minute charge
-- (`moody_charge_session`) stops each machine its credits no longer cover.
alter table public.profiles alter column max_sessions drop not null;
alter table public.profiles alter column max_sessions set default null;
update public.profiles set max_sessions = null where max_sessions = 1;

create or replace function public.moody_request_session(
    p_user uuid, p_app text, p_tier text, p_region text, p_credits_per_minute integer, p_capacity integer,
    p_project uuid default null, p_app_seats integer default null
)
returns public.sessions
language plpgsql
security definer
set search_path = public
as $$
declare
    profile public.profiles;
    session public.sessions;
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
    if profile.credits < greatest(p_credits_per_minute, 1) then
        raise exception 'insufficient_credits' using errcode = 'P0001';
    end if;
    select count(*), coalesce(sum(credits_per_minute), 0) into open_sessions, committed from sessions
    where user_id = p_user and status in ('queued', 'starting', 'running');
    if profile.credits < committed + greatest(p_credits_per_minute, 1) then
        raise exception 'credits_committed' using errcode = 'P0001';
    end if;
    if profile.max_sessions is not null and open_sessions >= profile.max_sessions then
        raise exception 'session_limit' using errcode = 'P0001';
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
    select count(*) into running from sessions where status in ('starting', 'running');
    insert into sessions (user_id, app, tier, region, status, claimed_at, credits_per_minute, project_id)
    values (p_user, p_app, p_tier, p_region,
            case when running < p_capacity then 'starting' else 'queued' end,
            case when running < p_capacity then now() end, p_credits_per_minute, p_project)
    returning * into session;
    insert into session_events (session_id, kind) values (session.id, session.status);
    return session;
end;
$$;
