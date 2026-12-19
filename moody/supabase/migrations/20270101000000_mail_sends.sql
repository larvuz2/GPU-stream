-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The mail Moody sends its customers (`moody/control/mail.py`), one row per
-- mail, which is what makes each go out once (`Sessions.mail_once`).
--
-- A mail is named by its template and its key: the account's id for
-- `welcome`, the Stripe invoice's id for `payment_received` and
-- `payment_failed`. The control plane claims the pair by inserting its row
-- (`claimed`) before it asks Resend to send, so of two tries at once, in two
-- containers or two deliveries of one Stripe event, the unique index lets one
-- through and the other sends nothing. The row then says what came of it:
-- `sent`, with Resend's id of the mail and when, or `failed`, with a short
-- reason, for a refusal that trying again would not change. A failure that
-- may pass (Resend's rate limit or its own error) deletes the claim instead,
-- so a later try takes it; a claim left by a container that ended mid-send is
-- taken over once it is older than the control plane allows a send to take,
-- and Resend's idempotency key keeps that second try from sending twice.
--
-- The row keeps no address and no part of the mail: who it went to is the
-- account's own sign-in address, read when it is sent, and what it said is
-- the template's. Every text column is bounded. The row goes with its
-- account.
--
-- The rule of the first migration holds: row-level security is on with no
-- policy, so only the control plane reaches the table, with the service role.

create table public.mail_sends (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    template text not null check (char_length(template) between 1 and 40),
    key text not null check (char_length(key) between 1 and 255),
    status text not null default 'claimed' check (status in ('claimed', 'sent', 'failed')),
    provider_id text check (char_length(provider_id) <= 100),
    error text check (char_length(error) <= 300),
    created_at timestamptz not null default now(),
    sent_at timestamptz,
    unique (template, key)
);

create index mail_sends_user on public.mail_sends (user_id);

alter table public.mail_sends enable row level security;
revoke all on public.mail_sends from anon, authenticated;
