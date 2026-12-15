-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Fixed-price promotions: a promotion names the exact monthly price of each plan it covers, rather than a percent off.
--
-- A promotion now has one of two discounts (`promotions_one_discount`): `percent_off`, as before, or `prices`, an
-- object of plan id to its promotional monthly price in whole cents. A fixed-price promotion discounts the first
-- `months` of monthly billing alone, and its `plan_ids` are exactly the plans `prices` names
-- (`moody_promotion_prices_valid`), so the rules that read `plan_ids` (overlaps, the gap between promotions) read
-- the same plans. What a plan is discounted is its list price less its promotional price, which moves with the
-- list price, so its Stripe Coupon is one per plan (`promotion_coupons.plan_id`), made with that amount off
-- (`amount_off`) and made again, newest last, when the plan's list price changes (`offers.py`).
--
-- Everything here is additive: a percent promotion is written and read as before, so the control plane that
-- predates this migration runs unchanged beside it, and the control plane that follows it reads a database
-- without it as one holding percent promotions alone.

create function public.moody_promotion_prices_valid(p_prices jsonb, p_plan_ids text[])
returns boolean
language sql
immutable
set search_path = public
as $$
    select case when jsonb_typeof(p_prices) is distinct from 'object' or p_plan_ids is null then false else
        (select coalesce(array_agg(key order by key), '{}') from jsonb_object_keys(p_prices) as key)
            = (select coalesce(array_agg(distinct one order by one), '{}') from unnest(p_plan_ids) as one)
        and not exists (
            select 1 from jsonb_each(p_prices) as price (plan, cents)
            where case when jsonb_typeof(cents) <> 'number' then true
                else cents::numeric <> trunc(cents::numeric) or cents::numeric not between 100 and 999999 end
        )
    end;
$$;

alter table public.promotions
    alter column percent_off drop not null,
    -- The promotional monthly price of each plan it covers, in cents by plan id; null for a percent off
    add column prices jsonb,
    add constraint promotions_one_discount check ((percent_off is null) <> (prices is null)),
    add constraint promotions_fixed_prices check (
        prices is null
        or (intervals = array['month']::text[] and months is not null and moody_promotion_prices_valid(prices, plan_ids))
    );

alter table public.promotion_coupons
    -- The plan a fixed-price promotion's Coupon discounts; null for a percent promotion's, which covers its plans
    add column plan_id text,
    -- The cents a fixed-price promotion's Coupon takes off its plan's monthly price; null for a percent promotion's
    add column amount_off integer check (amount_off is null or amount_off > 0),
    add constraint promotion_coupons_fixed check ((plan_id is null) = (amount_off is null));
create index promotion_coupons_by_plan on public.promotion_coupons (promotion_id, plan_id, created_at desc)
    where plan_id is not null;

revoke execute on function public.moody_promotion_prices_valid(jsonb, text[]) from public, anon, authenticated;
grant execute on function public.moody_promotion_prices_valid(jsonb, text[]) to service_role;
