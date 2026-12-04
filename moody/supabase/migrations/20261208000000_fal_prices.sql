-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The prices fal gave, kept for every turn and machine of the control plane.
--
-- A fal call is never run without a price, and fal's pricing API refuses a key
-- a few requests in quick succession, so a price asked of fal once is kept
-- here: one row per endpoint, its price per unit in US dollars and the unit,
-- with when fal last gave it. The control plane takes a row written within
-- the hour as fal's answer and asks fal for nothing, asks fal again for an
-- older one, and stands on a row however old when fal does not answer
-- (`generation.Fal.prices`, `service.StorePrices`). Each write sets
-- `updated_at`, since an upsert that merges keeps the columns it is not sent.
-- Like every table here, only the control plane reaches it, with the service
-- role: row-level security is on with no policy.

create table if not exists public.fal_prices (
    -- fal's id of the endpoint, as `owner/app/subpath`
    endpoint text primary key,
    usd numeric not null,
    -- What one unit of the price is, in the singular: `image`, `second`, `1000 token`
    unit text not null,
    updated_at timestamptz not null default now()
);

alter table public.fal_prices enable row level security;
