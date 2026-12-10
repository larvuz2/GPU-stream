-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Free credits once per person, and the accounts an operator lets past the plan gate.
--
-- Sign-up is open to everyone, so what a new account is given is decided once
-- per person rather than once per account. The control plane makes a profile
-- with no credits (or its invite's), then decides its sign-up credits once
-- (`moody_signup_grant`, `Sessions.profile`): an inbox is granted at most once
-- ever, under the control plane's keyed hash of its normalized address
-- (lowercase, without a `+tag`, and for Gmail without dots), kept in
-- `signup_grants` apart from `auth.users`, so neither an alias nor deleting
-- the account and signing up again grants twice. At most a few inboxes a day
-- are granted from one network (the keyed hash of the address the sign-up came
-- from), and an inbox refused that way is decided all the same. An inbox is
-- only as proven as the auth server makes it, which is why the project keeps
-- "Confirm email" on.
--
-- Every profile made before this is decided already: it keeps what it has.
-- Their inboxes are not in `signup_grants`, since their keys need the control
-- plane's secret, so a new alias of one of them is granted once.
--
-- `plan_free` exempts an account from the plan that cloud engines and video
-- need (`Sessions.has_plan`), for testers and partners; an operator sets it in
-- the table editor.
--
-- The rule of the first migration holds: only the control plane reaches these
-- tables and functions, with the service role.

alter table public.profiles add column signup_decided boolean not null default true;
alter table public.profiles alter column signup_decided set default false;
alter table public.profiles add column plan_free boolean not null default false;

create table public.signup_grants (
    -- The control plane's keyed hash of the normalized inbox
    inbox text primary key,
    user_id uuid references public.profiles (id) on delete set null,
    -- The keyed hash of the network the sign-up came from, where known
    network text,
    credits numeric(14, 3) not null check (credits >= 0),
    granted_at timestamptz not null default now()
);

create index signup_grants_network on public.signup_grants (network, granted_at);

alter table public.signup_grants enable row level security;

-- Decide an account's sign-up credits, once: `p_credits` where its inbox was
-- never granted and its network (where known) has had fewer than
-- `p_network_day_cap` grants in the last day, else none. An account whose
-- invite named its credits had them when its profile was made, and one with
-- no inbox key is decided with nothing. Returns the profile as it now stands.
create function public.moody_signup_grant(
    p_user uuid, p_inbox text, p_network text, p_credits numeric, p_network_day_cap integer
)
returns public.profiles
language plpgsql
security definer
set search_path = public
as $$
declare
    profile public.profiles;
    granted numeric := 0;
begin
    select * into profile from profiles where id = p_user for update;
    if not found or profile.signup_decided then
        return profile;
    end if;
    if coalesce(p_inbox, '') <> ''
        and not exists (select 1 from invites where email = lower(profile.email) and credits is not null)
        and not exists (select 1 from signup_grants where inbox = p_inbox) then
        if p_network is null or (select count(*) from signup_grants
            where network = p_network and credits > 0 and granted_at > now() - interval '1 day') < p_network_day_cap then
            granted := greatest(p_credits, 0);
        end if;
        insert into signup_grants (inbox, user_id, network, credits) values (p_inbox, p_user, p_network, granted);
    end if;
    update profiles set signup_decided = true, credits = credits + granted where id = p_user returning * into profile;
    if granted > 0 then
        insert into credit_ledger (user_id, delta, reason) values (p_user, granted, 'signup');
    end if;
    return profile;
end;
$$;

revoke execute on function public.moody_signup_grant(uuid, text, text, numeric, integer) from public, anon, authenticated;
grant execute on function public.moody_signup_grant(uuid, text, text, numeric, integer) to service_role;
