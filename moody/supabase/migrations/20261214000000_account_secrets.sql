-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- An account's secrets (STUDIO.md, Secrets): keys and values a person keeps
-- once for the agents of every project of their account, to reach services
-- Moody has no connector for (`moody/control/account_secrets.py`).
--
-- A name is an environment variable's, in capitals, unique in the account. The
-- value is kept only sealed under MOODY_SECRET_KEY (`value_encrypted`, its own
-- purpose, so no other sealed credential opens it); no route answers it, and
-- the control plane unseals it only for one of the account's own commands or
-- requests. Only the control plane reaches the table, as the first migration's
-- rule says: row-level security is on with no policy.

create table public.account_secrets (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.profiles (id) on delete cascade,
    name text not null check (name ~ '^[A-Z][A-Z0-9_]{0,63}$'),
    value_encrypted text not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (user_id, name)
);

alter table public.account_secrets enable row level security;
