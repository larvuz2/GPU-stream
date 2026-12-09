-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A transcript read a page at a time, each page as heavy as the caller says.
--
-- Resuming a session reads its whole transcript (`agent_transcripts`), and a
-- long project's runs to tens of megabytes of JSON, single entries to
-- megabytes. The Data API serves a read as one statement under the
-- `authenticator` role's statement timeout, so a page of a fixed number of rows
-- costs what those rows weigh, and one heavy enough is canceled every time it
-- is asked for: the session can never be resumed. A page is bounded by bytes
-- instead, and found by keyset on `id` from the last row the caller has, which
-- the index `agent_transcripts_key` serves directly at any depth.
--
-- An entry weighs the bytes of its JSON, which is what the page is sent as.
-- Its size as stored (`pg_column_size`) is no measure of that: a repetitive
-- entry compresses by more than fifty to one. The rows are weighed one at a
-- time in order and the page ends at the first that would take it past
-- `p_bytes`, so a statement reads and weighs no more than its page and one
-- row beyond it, however long the transcript. A page always holds its first
-- row, so an entry heavier than the whole budget is a page of its own and the
-- read goes on past it; `p_rows` bounds a page of small entries. An empty page
-- is the end of the transcript.
--
-- The rule of the first migration holds: only the control plane reaches these
-- tables and functions, with the service role.

create function public.moody_transcript_page(
    p_project uuid, p_project_key text, p_session text, p_subpath text, p_after bigint, p_bytes integer, p_rows integer
)
returns table (id bigint, entry jsonb)
language plpgsql
stable
security definer
set search_path = public
as $$
declare
    held integer := 0;
    reached bigint := 0;
begin
    for id, entry in
        select t.id, t.entry
        from agent_transcripts t
        where t.project_id = p_project and t.project_key = p_project_key and t.session_id = p_session
            and t.subpath = p_subpath and t.id > p_after
        order by t.id
        limit p_rows
    loop
        reached := reached + octet_length(entry::text);
        exit when held > 0 and reached > p_bytes;
        held := held + 1;
        return next;
    end loop;
end;
$$;

revoke execute on function public.moody_transcript_page(uuid, text, text, text, bigint, integer, integer) from public, anon, authenticated;
grant execute on function public.moody_transcript_page(uuid, text, text, text, bigint, integer, integer) to service_role;
