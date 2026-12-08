-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The name of the server a Discord social's channel is in, read from the
-- person's list of servers when they connect it on Discord's page (the
-- `guilds` scope), which names the social unless they name it and labels it
-- where it is listed. Empty for a pasted webhook: Discord names a server or a
-- channel to an app only through a bot in it.

alter table public.social_accounts
    add column guild_name text not null default '' check (char_length(guild_name) <= 100);
