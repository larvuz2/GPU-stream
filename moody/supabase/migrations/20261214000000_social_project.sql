-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A social belongs to one project (STUDIO.md, Socials): a Discord channel
-- connected in a project is listed, posted to, renamed, tested, and
-- disconnected there and nowhere else, and every other project of the account
-- has none until one is connected in it. That holds for every network the
-- table carries. `user_id` stays, the account the project is of, which the
-- control plane reads a social by beside its project.
--
-- A social connected before this belongs to its account's most recently
-- updated project, the one the person last worked in; one of an account with
-- no project is gone, as there is nowhere left to list it. A social goes with
-- its project, after the control plane has deleted on Discord the webhooks it
-- made there (`via` = `oauth`).
--
-- The same webhook may be connected in two projects, each its own social, so
-- `external_id` is unique per project and network rather than per account.

alter table public.social_accounts
    add column project_id uuid references public.projects (id) on delete cascade;

update public.social_accounts social
set project_id = (
    select project.id
    from public.projects project
    where project.user_id = social.user_id
    order by project.updated_at desc, project.created_at desc, project.id
    limit 1
);

delete from public.social_accounts where project_id is null;

alter table public.social_accounts alter column project_id set not null;

alter table public.social_accounts drop constraint social_accounts_user_id_network_external_id_key;
alter table public.social_accounts
    add constraint social_accounts_project_network_external_id_key unique (project_id, network, external_id);

drop index public.social_accounts_user;
create index social_accounts_project on public.social_accounts (project_id, created_at);
