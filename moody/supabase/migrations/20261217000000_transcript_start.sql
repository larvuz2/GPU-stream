-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Where resuming a transcript starts reading: at its last compaction.
--
-- Both loops compact a long conversation, and neither sends anything before
-- the last compaction to the model again. Claude Code writes a
-- `compact_boundary` system entry, and the Moody loop a `compaction` entry
-- (`moody/control/history.py`). Everything older stays in
-- `agent_transcripts` and is never deleted, but a resume reads only what
-- the loop needs: the rows from the last compaction on (`moody_transcript_page`
-- after the id this returns), a few hundred rows where the whole transcript
-- holds thousands.
--
-- Claude Code keeps the newest messages before a compaction as they were,
-- rather than in its summary, and writes the boundary after them: its
-- `compactMetadata` names them (`preservedSegment`, head to tail, and
-- `preservedMessages`, every one by `uuid`), and the program links them back
-- in after the summary when it reads the transcript. So for such a boundary
-- the read starts at the earliest of the boundary and the messages it names,
-- each found by `uuid` through `agent_transcripts_entry`. Where one of them
-- is not in the transcript, the read starts at its beginning: the whole
-- transcript is always a correct read, only a heavier one, and the program
-- itself refuses to drop anything before a boundary whose kept messages it
-- cannot all find.
--
-- Finding the last compaction must not read entries: an entry can be
-- megabytes, kept out of line, and a transcript runs to thousands of them.
-- `agent_transcripts_compactions` holds only the compaction rows, so the
-- newest is one step of a backward scan, and only that row's entry is read.
-- The function's query repeats the index's predicate so the planner can use
-- it. Building the index reads every entry once.
--
-- The rule of the first migration holds: only the control plane reaches these
-- tables and functions, with the service role.

create index agent_transcripts_compactions on public.agent_transcripts (project_id, project_key, session_id, subpath, id)
    where entry ->> 'type' = 'compaction' or entry ->> 'subtype' = 'compact_boundary';

create function public.moody_transcript_start(p_project uuid, p_project_key text, p_session text, p_subpath text)
returns bigint
language plpgsql
stable
security definer
set search_path = public
as $$
declare
    boundary bigint;
    kept jsonb;
    named text[];
    found integer;
    earliest bigint;
begin
    select t.id, t.entry -> 'compactMetadata'
    into boundary, kept
    from agent_transcripts t
    where t.project_id = p_project and t.project_key = p_project_key and t.session_id = p_session
        and t.subpath = p_subpath
        and (t.entry ->> 'type' = 'compaction' or t.entry ->> 'subtype' = 'compact_boundary')
    order by t.id desc
    limit 1;
    if boundary is null then
        return 0;
    end if;
    select coalesce(array_agg(distinct named_uuid), '{}')
    into named
    from (
        select kept #>> '{preservedSegment,headUuid}' as named_uuid
        union all
        select jsonb_array_elements_text(
            case when jsonb_typeof(kept #> '{preservedMessages,uuids}') = 'array' then kept #> '{preservedMessages,uuids}' else '[]' end
        )
    ) listed
    where named_uuid is not null;
    if cardinality(named) = 0 then
        return boundary - 1;
    end if;
    select count(*), min(t.id)
    into found, earliest
    from agent_transcripts t
    where t.project_id = p_project and t.project_key = p_project_key and t.session_id = p_session
        and t.subpath = p_subpath and t.uuid = any(named);
    if found < cardinality(named) then
        return 0;
    end if;
    return least(boundary, earliest) - 1;
end;
$$;

revoke execute on function public.moody_transcript_start(uuid, text, text, text) from public, anon, authenticated;
grant execute on function public.moody_transcript_start(uuid, text, text, text) to service_role;
