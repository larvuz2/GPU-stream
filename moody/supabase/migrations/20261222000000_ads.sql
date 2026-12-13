-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A project's Meta Ads and Google Ads accounts (STUDIO.md, Socials, Ads),
-- reached through Pipeboard with the deployment's partner key. Each project is
-- one Pipeboard user, made the first time it connects an ad account, whose id
-- `ad_profiles` keeps so that every request the control plane makes for the
-- project names that user and no other. The ad accounts connected through it
-- are `ad_accounts`: a row holds no credential (the sign-in stays at Pipeboard),
-- `external_id` is the platform's own id of the account, and `needs_reconnect`
-- is set where the platform no longer lists what was connected. They are kept
-- apart from `social_accounts`, so nothing that posts to a social ever sees one.
-- Both go with their project. Only the control plane reaches either table, as
-- the first migration's rule says: row-level security is on with no policy.

create table public.ad_profiles (
    project_id uuid primary key references public.projects (id) on delete cascade,
    user_id uuid not null references public.profiles (id) on delete cascade,
    provider_user_id text not null check (char_length(provider_user_id) between 1 and 200),
    created_at timestamptz not null default now()
);

alter table public.ad_profiles enable row level security;

create table public.ad_accounts (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    user_id uuid not null references public.profiles (id) on delete cascade,
    platform text not null check (platform in ('meta', 'google')),
    external_id text not null check (char_length(external_id) between 1 and 100),
    name text not null default '' check (char_length(name) <= 200),
    currency text not null default '' check (char_length(currency) <= 8),
    via text not null default 'pipeboard' check (via = 'pipeboard'),
    needs_reconnect boolean not null default false,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (project_id, platform, external_id)
);

create index ad_accounts_project on public.ad_accounts (project_id, created_at);

alter table public.ad_accounts enable row level security;
