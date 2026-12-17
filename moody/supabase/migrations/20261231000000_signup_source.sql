-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Where an account came from (`moody/control/signup_source.py`): one row per
-- account, written by the control plane for `POST /v1/me/source` and read by
-- the operator's admin page.
--
-- - The arrival is what the person's browser saw when it first landed on the
--   site: the referring site's bare host (`referrer`), the campaign tags of
--   the address (`utm_source`, `utm_medium`, `utm_campaign`, `ref`), the path
--   it landed on without its query (`landing`), and when (`arrived_at`). It is
--   written once; a later arrival leaves it as it is.
-- - The answer is what the person picked when asked how they found Moody, one
--   of the catalog's `signup_sources` ids, with the few words they added
--   (`detail`), or that they skipped the question (`skipped`); either is
--   written once, at `answered_at`.
--
-- The browser is not trusted, so the control plane cleans every value before
-- writing it, and the checks here bound what any writer can keep. The row goes
-- with its account.
--
-- The rule of the first migration holds: row-level security is on with no
-- policy, so only the control plane reaches the table, with the service role.

create table public.signup_sources (
    user_id uuid primary key references auth.users (id) on delete cascade,
    referrer text check (char_length(referrer) <= 253),
    utm_source text check (char_length(utm_source) <= 100),
    utm_medium text check (char_length(utm_medium) <= 100),
    utm_campaign text check (char_length(utm_campaign) <= 100),
    ref text check (char_length(ref) <= 100),
    landing text check (char_length(landing) <= 200 and landing like '/%'),
    arrived_at timestamptz,
    answer text check (char_length(answer) <= 40),
    detail text check (char_length(detail) <= 200),
    skipped boolean not null default false,
    answered_at timestamptz,
    created_at timestamptz not null default now(),
    -- A detail is a few words beside an answer, never alone
    check (detail is null or answer is not null)
);

alter table public.signup_sources enable row level security;
revoke all on public.signup_sources from anon, authenticated;
