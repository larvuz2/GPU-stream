-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A person's own voices (`voices.py`). A voice is cloned at Fish Audio in the
-- one account Moody holds there, and `connector_resources` already names the
-- account that made it. Two things a voice needs that the ownership record did
-- not hold:
--
-- - Its name and its library entry. A voice is the account's, usable in every
--   one of its projects by the name the person gave it, and it outlives the
--   project it was made in: deleting that project deletes its library entry
--   (`asset_id` then goes null) and leaves the voice. A name is unique among an
--   account's things of one kind on one connector, whatever its case.
-- - Deletion with the account. Deleting an account cascades its ownership rows
--   away, which would leave the voice at Fish unowned, and an unowned id is
--   usable by anyone who has it. So before a profile goes, the voices it made
--   are copied to `connector_orphans`, which the control plane empties by
--   deleting each at its service (`Sessions.forget_orphans`), whatever deleted
--   the account. Until it is gone there, an orphan is owned by no account
--   rather than unowned (`moody_connector_owners`), so no account can use it,
--   list it, or delete it, however long its service takes to answer. Only
--   the service role reaches any of it.

alter table public.connector_resources add column if not exists name text
    check (name is null or char_length(name) between 1 and 60);
alter table public.connector_resources add column if not exists asset_id uuid
    references public.assets (id) on delete set null;
create unique index if not exists connector_resources_named
    on public.connector_resources (user_id, connector, kind, lower(name)) where name is not null;

create table if not exists public.connector_orphans (
    connector text not null,
    resource_id text not null,
    kind text not null default '',
    orphaned_at timestamptz not null default now(),
    primary key (connector, resource_id)
);
alter table public.connector_orphans enable row level security;
revoke all on public.connector_orphans from anon, authenticated;

-- Copies the voices an account made to `connector_orphans` as its profile is
-- deleted, before the cascade takes their ownership rows.
create or replace function public.moody_orphan_voices()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    insert into connector_orphans (connector, resource_id, kind)
    select connector, resource_id, kind from connector_resources where user_id = old.id and kind = 'voice'
    on conflict (connector, resource_id) do nothing;
    return old;
end;
$$;

drop trigger if exists profiles_orphan_voices on public.profiles;
create trigger profiles_orphan_voices before delete on public.profiles
    for each row execute function public.moody_orphan_voices();

revoke execute on function public.moody_orphan_voices() from public, anon, authenticated;

-- The accounts that own any of the given things of a connector, as before, and for each that waits in
-- `connector_orphans` the nil id, which is no account's: the relay refuses it to every account, as it refuses another
-- account's, and leaves it out of every list (`Sessions.connector_names_owned`, `connector_answer_owned`).
create or replace function public.moody_connector_owners(p_connector text, p_resources text[])
returns table (resource_id text, user_id uuid)
language sql
stable
security definer
set search_path = public
as $$
    select resource_id, user_id from connector_resources
    where connector = p_connector and resource_id = any (p_resources)
    union all
    select resource_id, '00000000-0000-0000-0000-000000000000'::uuid from connector_orphans
    where connector = p_connector and resource_id = any (p_resources);
$$;

revoke execute on function public.moody_connector_owners(text, text[]) from public, anon, authenticated;
grant execute on function public.moody_connector_owners(text, text[]) to service_role;
