-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- What an account on its free sign-up credits is given (`moody/control/free.py`).
--
-- `free_clips` holds the free videos an account has claimed: one row each, under
-- the account and the clip's number, so of two claims at once one is refused.
-- `made_at` is empty while the video is being made; `pending` marks one whose turn
-- is over while the provider may still finish it; a row of a video that failed is
-- deleted.
--
-- `blocked_mail_domains` are the operator's additions to the disposable mail
-- domains, which are granted no sign-up credits; an operator adds a lowercase
-- domain in the table editor, and its subdomains count.
--
-- `agent_models` takes the role `free`, the model of an account that is not paid
-- for.
--
-- The rule of the first migration holds: only the control plane reaches these
-- tables, with the service role.

create table public.free_clips (
    user_id uuid not null references public.profiles (id) on delete cascade,
    slot integer not null check (slot >= 1),
    project_id uuid,
    call_id text,
    claimed_at timestamptz not null default now(),
    made_at timestamptz,
    pending boolean not null default false,
    primary key (user_id, slot)
);

create table public.blocked_mail_domains (
    domain text primary key check (domain = lower(domain) and char_length(domain) between 3 and 253),
    added_at timestamptz not null default now()
);

alter table public.free_clips enable row level security;
alter table public.blocked_mail_domains enable row level security;
revoke all on public.free_clips, public.blocked_mail_domains from anon, authenticated;
grant select, insert, update, delete on public.free_clips, public.blocked_mail_domains to service_role;

alter table public.agent_models drop constraint agent_models_role_check;
alter table public.agent_models add constraint agent_models_role_check check (role in ('default', 'balanced', 'free'));
