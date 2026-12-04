-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- An account's monthly plan, as Stripe's subscription says it stands.
--
-- Stripe holds the subscription; a profile keeps what the app reads of it, so
-- a page asks the database and not Stripe. The control plane writes these
-- columns whenever it settles the subscription, from a webhook or from the
-- page's return (`Sessions.settle_subscription`): the plan's catalog id, the
-- subscription's status, when its current period ends, and whether it ends
-- there instead of renewing. A subscription that is canceled, or whose status
-- is none of active, trialing, and past due, leaves `plan` and its columns
-- null, and the credits it granted stay.
--
-- `stripe_customer` is the account's one Stripe customer, which a plan's
-- checkout makes and every later payment and the customer portal use; two
-- accounts never share one. `stripe_subscription` is the subscription the plan
-- columns describe.
--
-- A plan's credits are granted once per paid invoice, with the invoice's id as
-- the ledger row's reference and `plan` as its reason, one of the reasons the
-- ledger takes.
--
-- The rule of the first migration holds: only the control plane reads or
-- writes the table, with the service role.

alter table public.profiles
    -- The catalog's id of the plan, while the subscription is active, trialing, or past due
    add column plan text,
    -- Stripe's status of that subscription
    add column plan_status text,
    -- When its current period ends: it renews then, or ends then where `plan_ends`
    add column plan_renews_at timestamptz,
    -- Whether it ends at `plan_renews_at` instead of renewing
    add column plan_ends boolean not null default false,
    add column stripe_customer text unique,
    add column stripe_subscription text;
