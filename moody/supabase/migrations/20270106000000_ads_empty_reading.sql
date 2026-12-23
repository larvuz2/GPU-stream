-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- What the ads department keeps of an account with nothing in it, and of a
-- change (STUDIO.md, Ads):
--
-- - `ads_snapshots.campaigns` may be an empty list: the account was read over
--   the span and has no campaigns, which is a reading, where an account nobody
--   read has no row. The constraint goes by the name Postgres gave the one of
--   `20270105000000_ads_department.sql`, and takes its place.
-- - `ads_decisions.change` is what a change does in one plain line, written by
--   the control plane from the tool and its arguments
--   (`moody/control/agent.py`, `change_said`), and is empty for a change
--   logged before the column.
--
-- Running this twice changes nothing.

alter table public.ads_snapshots drop constraint if exists ads_snapshots_campaigns_check;
alter table public.ads_snapshots add constraint ads_snapshots_campaigns_check
    check (jsonb_typeof(campaigns) = 'array' and jsonb_array_length(campaigns) between 0 and 200);

alter table public.ads_decisions add column if not exists change text not null default '' check (char_length(change) <= 500);
