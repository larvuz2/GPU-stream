-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Where a shared game's link lives: the id of the link anyone plays a
-- project's Three.js game by (`https://moody.tools/play/<id>`), or null while
-- the game is not shared.
--
-- The id is 16 random bytes in URL-safe base64 (22 characters), made by the
-- control plane (`Sessions.share_game`), so a link is found only by being
-- given; the check keeps any other shape out. Stopping the share sets it back
-- to null, and sharing again makes a new one, so a stopped link never plays
-- again. The public route (`GET /v1/play/{id}`) finds the project by it, which
-- the unique index answers, and only the service role reads it: row-level
-- security keeps every browser key out of `projects`, as before.

alter table public.projects add column game_share text
    check (game_share ~ '^[A-Za-z0-9_-]{22}$');

create unique index projects_game_share on public.projects (game_share) where game_share is not null;
