-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- What a project's ads are run by and what came of them (STUDIO.md, Ads):
--
-- - `ads_plans`: what the person wants of their ads, one per project: the
--   objective in their words, the budget of each calendar week or month, and
--   the metrics it is judged by, the first being the one that decides.
-- - `ads_decisions`: every change the agent tried on an ad platform, with the
--   reason it gave, what the person was shown, who decided, and what became of
--   it. `decided_by` is always `person`: no change runs without the person's
--   approval, and `moody` is a word nothing writes.
-- - `ads_snapshots`: the figures of one reading of one account over one span
--   of days, a campaign to an element of `campaigns`. A reading is one row, so
--   it is kept whole or not at all. Each figure is one the platform's own
--   answer held (`moody/control/ads_plan.py`); a metric worked out of others is
--   never here.
--
-- That a plan's metrics are named once each is the control plane's to check.
-- All three go with their project. Only the control plane reaches them, as the
-- first migration's rule says: row-level security is on with no policy.
-- Running this twice changes nothing.

create table if not exists public.ads_plans (
    project_id uuid primary key references public.projects (id) on delete cascade,
    objective text not null check (char_length(objective) between 1 and 1000),
    budget numeric not null check (budget > 0 and budget <= 1000000000),
    currency text not null check (currency ~ '^[A-Z]{3}$'),
    period text not null check (period in ('week', 'month')),
    kpis text[] not null check (
        cardinality(kpis) between 1 and 4
        and kpis <@ array['spend', 'results', 'cost_per_result', 'roas', 'clicks', 'ctr', 'cpc', 'impressions', 'cpm']
    ),
    notes text not null default '' check (char_length(notes) <= 2000),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

alter table public.ads_plans enable row level security;
revoke all on public.ads_plans from anon, authenticated;

create table if not exists public.ads_decisions (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    at timestamptz not null default now(),
    platform text not null check (platform in ('meta', 'google')),
    account text not null default '' check (char_length(account) <= 100),
    tool text not null check (char_length(tool) between 1 and 128),
    summary text not null check (char_length(summary) between 1 and 300),
    detail text not null default '' check (char_length(detail) <= 4000),
    decided_by text not null default 'person' check (decided_by in ('person', 'moody')),
    outcome text not null check (outcome in ('done', 'declined', 'expired', 'failed')),
    error text not null default '' check (char_length(error) <= 1000),
    agent text not null default '' check (char_length(agent) <= 100)
);

create index if not exists ads_decisions_project on public.ads_decisions (project_id, at desc, id desc);

alter table public.ads_decisions enable row level security;
revoke all on public.ads_decisions from anon, authenticated;

create table if not exists public.ads_snapshots (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    read_at timestamptz not null default now(),
    platform text not null check (platform in ('meta', 'google')),
    account text not null check (char_length(account) between 1 and 100),
    currency text not null check (currency ~ '^[A-Z]{3}$'),
    since date not null,
    until date not null,
    campaigns jsonb not null check (jsonb_typeof(campaigns) = 'array' and jsonb_array_length(campaigns) between 1 and 200),
    check (until >= since)
);

create index if not exists ads_snapshots_project on public.ads_snapshots (project_id, read_at desc);

alter table public.ads_snapshots enable row level security;
revoke all on public.ads_snapshots from anon, authenticated;
