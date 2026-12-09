-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Instagram, TikTok, and YouTube socials (STUDIO.md, Socials), reached through
-- Upload-Post with the deployment's own key. Each project is one Upload-Post
-- profile, and the accounts connected on it are the project's socials of
-- these networks: a row holds no credential (`credential_encrypted` is empty,
-- where a Discord row's is its sealed webhook), and `external_id` is the
-- platform's own id of the account as Upload-Post reports it. A profile holds
-- one account of each platform, so a project has at most one social of each
-- of these networks.
--
-- `handle` is the account's public name as Upload-Post gives it (a YouTube
-- handle keeps its `@`), empty where it did not say it and for Discord; `needs_reconnect` is set where
-- Upload-Post asks for the account to be signed in to again.

alter table public.social_accounts drop constraint social_accounts_network_check;
alter table public.social_accounts
    add constraint social_accounts_network_check check (network in ('discord', 'instagram', 'tiktok', 'youtube'));

alter table public.social_accounts drop constraint social_accounts_via_check;
alter table public.social_accounts
    add constraint social_accounts_via_check check (
        (network = 'discord' and via in ('webhook', 'oauth'))
        or (network <> 'discord' and via = 'upload-post')
    );

alter table public.social_accounts
    add constraint social_accounts_credential_check check ((via = 'upload-post') = (credential_encrypted = ''));

alter table public.social_accounts
    add column handle text not null default '' check (char_length(handle) <= 100),
    add column needs_reconnect boolean not null default false;

create unique index social_accounts_project_upload_post on public.social_accounts (project_id, network)
    where via = 'upload-post';
