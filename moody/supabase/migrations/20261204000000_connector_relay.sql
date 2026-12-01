-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- What a machine's own commands spent through the connector relay (`relay.py`):
-- a machine reaches treg with Moody's credential, never holding it, and its
-- calls together may spend only so much (`relay.SESSION_MOST_USD`), which this
-- counts, in millionths of a dollar, as treg reports each call's cost.
alter table public.sessions add column if not exists connector_spend_micro bigint not null default 0;

-- Adds a relayed call's cost to its session and returns what the session has
-- spent through the relay since it started.
create or replace function public.moody_connector_spend(p_session uuid, p_micro bigint)
returns bigint
language plpgsql
security definer
set search_path = public
as $$
declare
    total bigint;
begin
    update sessions
    set connector_spend_micro = connector_spend_micro + greatest(p_micro, 0)
    where id = p_session
    returning connector_spend_micro into total;
    return total;
end;
$$;

revoke execute on function public.moody_connector_spend(uuid, bigint) from public, anon, authenticated;
grant execute on function public.moody_connector_spend(uuid, bigint) to service_role;
