-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- What an Unreal project last published to the web, or null until its first
-- publish: `{state, id, previous, at, started, seconds, bytes, error?}`, written by the
-- control plane alone (`Sessions.publish_web`).
--
-- `state` is `building` while a publish runs on the project's machine, `live`
-- once one went live, and `failed` with the sentence the person reads in
-- `error`. `id` names the build the project's shared link plays (the UTC time
-- of its publish, `YYYYMMDD-HHMMSS`), and stays on the last good build while
-- another is under way or after one failed; `previous` names the build that
-- was live before it, which the machine keeps beside it. The play site serves
-- the folder `users/<user id>/web/<project id>/<id>/` of the workspace Volume
-- under the link's id (`projects.game_share`), and `previous`'s while the new
-- one has not reached its view, so the check keeps both to that shape and
-- nothing that could name another folder. `started` stamps the publish under
-- way or last tried, and only the publish holding it writes the end, so of two
-- at once one runs. Only the service role reads or writes it: row-level
-- security keeps every browser key out of `projects`, as before.

alter table public.projects add column web_build jsonb
    check (
        web_build is null
        or (
            jsonb_typeof(web_build) = 'object'
            and web_build->>'state' in ('building', 'live', 'failed')
            and (web_build->>'id' is null or web_build->>'id' ~ '^[0-9]{8}-[0-9]{6}$')
            and (web_build->>'previous' is null or web_build->>'previous' ~ '^[0-9]{8}-[0-9]{6}$')
        )
    );
