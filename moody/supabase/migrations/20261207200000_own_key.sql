-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A person's own Anthropic key.
--
-- A person may bring their own Anthropic API key, and every request to a
-- Claude model made for them then runs on it. The control plane checks the key
-- with Anthropic before it keeps it, and keeps it only sealed: encrypted with
-- Fernet under a key derived from the deployment's secret for this purpose
-- alone, as GitHub's tokens are kept (`github_connections.token_encrypted`).
-- Beside it is its last four characters, which is all of it a page ever shows.
-- An account that brought none has neither.
--
-- `moody_ensure_profile` returns the whole row, these columns with it, and
-- the control plane leaves them out of every answer. The rule of the first
-- migration holds: only the control plane reads or writes the table, with the
-- service role; row-level security is on with no policy, so the keys a
-- browser holds reach no profile, its owner's included, and so never the
-- sealed key.

alter table public.profiles
    -- The key, sealed; null where the account brought none
    add column anthropic_key_encrypted text,
    -- The key's last four characters, which name it on the page
    add column anthropic_key_hint text;
