-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- X socials (STUDIO.md, Socials), reached through Upload-Post as Instagram,
-- TikTok, and YouTube are: a row of the project's Upload-Post profile, holding
-- no credential. Only the networks a row may name widen. `via` already keys on
-- `network <> 'discord'`, so an X row is connected through Upload-Post alone,
-- and the partial unique index on (project_id, network) where `via` =
-- 'upload-post' keeps a project to one X account, as its profile holds one.

alter table public.social_accounts drop constraint social_accounts_network_check;
alter table public.social_accounts
    add constraint social_accounts_network_check check (network in ('discord', 'instagram', 'tiktok', 'youtube', 'x'));
