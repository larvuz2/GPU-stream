-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- fal requests belong to a tool call and an ordered member. An unfinished
-- group can be rejoined with the same fingerprint. Only the current owner
-- can advance a member and once a member starts the POST no owner can send
-- another POST for it. The addresses and provider IDs are private.
create table public.fal_jobs (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    reference text not null,
    aliases text[] not null default '{}',
    fingerprint text not null check (fingerprint ~ '^[0-9a-f]{64}$'),
    member integer not null check (member >= 0),
    state text not null default 'ready'
        check (state in ('ready', 'sending', 'uncertain', 'acknowledged', 'canceling', 'result', 'delivered', 'failed')),
    owner uuid,
    lease_until timestamptz,
    retry_at timestamptz,
    handle jsonb,
    failure jsonb,
    created_at timestamptz not null default now(),
    unique (project_id, reference, member),
    check (state not in ('acknowledged', 'canceling', 'result', 'delivered') or handle is not null)
);

create index fal_jobs_fingerprint on public.fal_jobs (project_id, fingerprint, created_at desc) where member = 0;
create unique index fal_jobs_provider_request on public.fal_jobs ((handle ->> 'request_id')) where handle is not null;
alter table public.fal_jobs enable row level security;
revoke all on public.fal_jobs from anon, authenticated;
grant select, insert, update, delete on public.fal_jobs to service_role;

-- Claims every member in a transaction, serialized with other claims of the
-- project. A worker with an expired lease can be replaced. A member being
-- submitted keeps its sender so that a late acknowledgement can be saved.
create function public.moody_claim_fal_jobs(
    p_project uuid, p_turn uuid, p_reference text, p_fingerprint text, p_count integer, p_owner uuid
)
returns setof public.fal_jobs
language plpgsql
set search_path = public
as $$
declare
    held_reference text;
    held_fingerprint text;
begin
    if p_count < 1 or p_count > 20 then
        raise exception 'invalid_fal_member_count';
    end if;
    perform 1 from projects where id = p_project and turn_id = p_turn and not stop_requested for update;
    if not found then
        return;
    end if;
    select reference, fingerprint into held_reference, held_fingerprint
        from fal_jobs where project_id = p_project and member = 0
            and (reference = p_reference or p_reference = any (aliases));
    if found and held_fingerprint <> p_fingerprint then
        return;
    end if;
    if held_reference is null then
        select first.reference into held_reference
            from fal_jobs first
            where first.project_id = p_project and first.fingerprint = p_fingerprint and first.member = 0
                and exists (
                    select 1 from fal_jobs member
                        where member.project_id = p_project and member.reference = first.reference
                            and member.state not in ('failed', 'delivered')
                )
            order by first.created_at desc limit 1;
    end if;
    if held_reference is null then
        held_reference := p_reference;
        insert into fal_jobs (project_id, reference, fingerprint, member, owner, lease_until)
            select p_project, held_reference, p_fingerprint, member, p_owner, now() + interval '90 seconds'
                from generate_series(0, p_count - 1) as members(member);
    else
        update fal_jobs set aliases = array_append(aliases, p_reference)
            where project_id = p_project and reference = held_reference and member = 0
                and p_reference <> held_reference and not (p_reference = any (aliases));
        update fal_jobs
            set owner = p_owner, lease_until = now() + interval '90 seconds'
            where project_id = p_project and reference = held_reference
                and state in ('ready', 'acknowledged', 'canceling', 'result')
                and (owner is null or lease_until <= now());
    end if;
    return query select * from fal_jobs
        where project_id = p_project and reference = held_reference order by member;
end
$$;

revoke execute on function public.moody_claim_fal_jobs(uuid, uuid, text, text, integer, uuid) from public, anon, authenticated;
grant execute on function public.moody_claim_fal_jobs(uuid, uuid, text, text, integer, uuid) to service_role;

-- A prior full perk settlement can exist only in perk_usage. Check both
-- settlement records under the profile lock before deciding which existing
-- charging path to use, including when perk eligibility changed on replay.
create function public.moody_settle_fal_job(
    p_user uuid, p_credits numeric, p_reason text, p_cost_usd numeric, p_project uuid, p_reference text,
    p_endpoint text, p_units jsonb, p_use_perk boolean
)
returns jsonb
language plpgsql
set search_path = public
as $$
declare
    before numeric;
    left_over numeric;
begin
    select credits into before from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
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

revoke execute on function public.moody_settle_fal_job(uuid, numeric, text, numeric, uuid, text, text, jsonb, boolean)
    from public, anon, authenticated;
grant execute on function public.moody_settle_fal_job(uuid, numeric, text, numeric, uuid, text, text, jsonb, boolean)
    to service_role;
