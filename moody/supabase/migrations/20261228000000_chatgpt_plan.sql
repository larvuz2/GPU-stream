-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A person's own ChatGPT plan (`moody/control/chatgpt_plan.py`,
-- `Sessions.chatgpt_token`).
--
-- A person may sign in with ChatGPT so that their agent's requests to a model
-- of their plan run on it, billed by OpenAI to them. One person's plan serves
-- only that person's requests, so the connection is one row per account,
-- `chatgpt_connections`, and no turn of another account ever reads it.
--
-- `host_id` is the opaque host id OpenAI's sign-in names Moody by, made once
-- per row and kept across sign-ins; `client_id` is the client OpenAI issued at
-- the first sign-in, which every later one returns as, kept when the
-- credentials are cleared so the next sign-in is a returning one. `subject`
-- and `email` are the ChatGPT account, read from the validated ID token.
-- `credentials_encrypted` is the access, refresh, and ID tokens as one JSON
-- object, sealed with Fernet under a key derived from the deployment's secret
-- for this purpose alone, as GitHub's tokens and an own Anthropic key are; it
-- is null while the account is not connected. `scope` is what OpenAI last
-- granted, kept without credentials where it lacked plan usage, so the next
-- sign-in asks OpenAI to show its consent screen again.
--
-- OpenAI's refresh tokens rotate: each refresh retires the one it used, and
-- two refreshes racing on one token lose the grant. So a refresh is made by
-- the one caller that claims its lease (`moody_chatgpt_claim`), on the
-- database's clock, for the token set of one `version`; it stores the new set
-- at the next version under a filter on the old one, so it never overwrites a
-- newer set, and clears the lease. `attempt_encrypted` is the sign-in under
-- way, sealed under a purpose of its own (its PKCE verifier, state, and
-- nonce). `models` is the plan's models as last listed, at `models_at`.
--
-- Only accounts the operator names may connect: the team's addresses
-- (`Config.team_emails`), and accounts an operator marked here, which has no
-- control on the admin page yet and is set in SQL:
--
--     update public.profiles set chatgpt_plan = true where email = 'person@example.com';
--
-- The rule of the first migration holds: only the control plane reads or
-- writes the table, with the service role; row-level security is on with no
-- policy, so the keys a browser holds reach no row, its owner's included.

alter table public.profiles
    -- An operator marked this account as one that may connect its own ChatGPT plan
    add column chatgpt_plan boolean not null default false;

create table public.chatgpt_connections (
    user_id uuid primary key references public.profiles (id) on delete cascade,
    host_id text not null,
    client_id text,
    subject text,
    email text,
    credentials_encrypted text,
    access_expires_at timestamptz,
    scope text,
    -- Raised each time a token set is stored
    version integer not null default 0,
    -- The lease of the one refresh under way, or null
    refreshing_until timestamptz,
    attempt_encrypted text,
    models jsonb not null default '[]' check (jsonb_typeof(models) = 'array'),
    models_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

alter table public.chatgpt_connections enable row level security;

-- Claim the lease of a refresh of an account's token set of `p_version` for
-- `p_seconds`, on the database's clock: where the row is the account's, still
-- at that version, and no lease is held or the last one ran out. Returns
-- whether this caller holds it now.
create function public.moody_chatgpt_claim(p_user uuid, p_version integer, p_seconds integer)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
    claimed integer;
begin
    update chatgpt_connections
        set refreshing_until = now() + make_interval(secs => p_seconds)
        where user_id = p_user
            and version = p_version
            and (refreshing_until is null or refreshing_until < now());
    get diagnostics claimed = row_count;
    return claimed > 0;
end;
$$;

revoke execute on function public.moody_chatgpt_claim(uuid, integer, integer) from public, anon, authenticated;
grant execute on function public.moody_chatgpt_claim(uuid, integer, integer) to service_role;
