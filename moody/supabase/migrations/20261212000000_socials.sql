-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The places a person's agents post their work to (STUDIO.md, Socials). A
-- social belongs to the account, as a GitHub connection does, so every project
-- of the account can post to it.
--
-- A Discord social is one channel's webhook, whose address is the whole
-- credential: it is kept only sealed under MOODY_SECRET_KEY
-- (`credential_encrypted`), and never leaves the control plane. `external_id`
-- is the webhook's id, which keeps one account from connecting the same
-- webhook twice; `via` says whether the person pasted it (`webhook`) or Discord
-- made it for Moody on its authorization page (`oauth`), which is the one the
-- control plane deletes on Discord when the person disconnects it. Only the
-- control plane reaches the table, as the first migration's rule says:
-- row-level security is on with no policy.

create table public.social_accounts (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.profiles (id) on delete cascade,
    network text not null check (network in ('discord')),
    name text not null check (char_length(name) between 1 and 80),
    via text not null check (via in ('webhook', 'oauth')),
    external_id text not null,
    -- Where the social posts, as the network names it: a Discord channel and its server, the server unknown for none
    channel_id text not null default '',
    guild_id text not null default '',
    credential_encrypted text not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    last_posted_at timestamptz,
    unique (user_id, network, external_id)
);

create index social_accounts_user on public.social_accounts (user_id, created_at);

alter table public.social_accounts enable row level security;
