-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Where a public page's link lives: the id of the link anyone opens a page the
-- agent published by (`https://moody.tools/page/<id>`), or null while the page
-- is private.
--
-- It is kept on the library entry that holds the page, so the link follows the
-- entry through a renamed tag and ends with the entry or its project. The id is
-- 16 random bytes in URL-safe base64 (22 characters), made by the control plane
-- (`Sessions.share_page`), so a link is found only by being given; the check
-- keeps any other shape out. Making the page private sets it back to null, and
-- making it public again makes a new one, so an ended link never works again.
-- The public route (`GET /v1/page/{id}`) finds the entry by it, which the
-- unique index answers, and only the service role reads it: row-level security
-- keeps every browser key out of `assets`, as before.
--
-- A page's title and files are those of its newest `artifact` event. Making a
-- page public finds that event by the page's name, and reading a public page
-- finds it by the entry's folder; an index of those events alone answers both
-- however long the rest of the log grows.

alter table public.assets add column page_share text
    check (page_share ~ '^[A-Za-z0-9_-]{22}$');

create unique index assets_page_share on public.assets (page_share) where page_share is not null;

create index project_events_artifact on public.project_events (project_id, id) where kind = 'artifact';
