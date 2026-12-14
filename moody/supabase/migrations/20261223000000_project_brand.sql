-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A project's brand kit, or null until the agent reads one: `{domain, title,
-- tag, colors, fonts, mode, logos, backdrops, fetched_at}`, written by the
-- control plane alone (`Agent.tool_brand_kit`, `Sessions.save_brand`) from the
-- website address the person gave, reduced to its hostname.
--
-- The kit is outside content read from the brand's public website, which the
-- control plane bounds before it writes it (a few colors, two fonts, at most
-- nine files, every string cut short); the check keeps it an object with its
-- site and name, and holds its size to what such a kit comes to with room to
-- spare, so no write of the control plane's can grow a project's row without
-- bound. Only the service role reads or writes it: row-level security keeps
-- every browser key out of `projects`, as before.

alter table public.projects add column brand jsonb
    check (
        brand is null
        or (
            jsonb_typeof(brand) = 'object'
            and coalesce(jsonb_typeof(brand->'domain'), '') = 'string'
            and coalesce(jsonb_typeof(brand->'title'), '') = 'string'
            and octet_length(brand::text) <= 32768
        )
    );
