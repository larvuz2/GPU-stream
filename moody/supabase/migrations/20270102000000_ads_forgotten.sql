-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- What an ad account is to its project (STUDIO.md, Ads). Pipeboard has no call
-- that disconnects an account, so it goes on listing one the person forgot;
-- the row stays as the mark that keeps a sync from bringing it back:
--
-- - `active`: connected in the project, which lists it and whose agent uses it.
-- - `forgotten`: the person disconnected it. The row holds the platform's id of
--   the account and nothing else of it, and becomes `active` again only where
--   the person connects the platform again.
--
-- A state rather than a flag, so another way of not being connected (an account
-- found at the platform and not yet switched on, say) is one more word of the
-- constraint: the control plane takes only `active` as connected. Every row
-- there is stays `active`, and running this twice changes nothing.

alter table public.ad_accounts add column if not exists state text not null default 'active';

alter table public.ad_accounts drop constraint if exists ad_accounts_state_check;
alter table public.ad_accounts add constraint ad_accounts_state_check check (state in ('active', 'forgotten'));

alter table public.ad_accounts drop constraint if exists ad_accounts_forgotten_unnamed;
alter table public.ad_accounts add constraint ad_accounts_forgotten_unnamed
    check (state <> 'forgotten' or (name = '' and currency = ''));
