-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Which sessions need the person, and reading a log from its end.
--
-- `projects.attention` is what a session asks of its person: `input` while the
-- agent waits for them (a question, a card that waits for its answer, an
-- approval), `done` once a turn ended with something they have not seen, and
-- null when nothing is asked. It is kept here, by a trigger on the log, so it
-- holds for every writer of events (the control plane and the functions that
-- start, end, and answer a turn) and on every device the person opens, and the
-- sidebar reads it with the project list in one query. An answer (a message of
-- the person's, an approval's result) clears it; a turn's end sets `done`
-- unless the agent still waits on them. An approval waits within its turn, so
-- one left open at the turn's end (the person stopped it, or its worker died)
-- asks nothing more; a question or a card that waits outlives its turn, which
-- the index finds among the turn's events. The control plane clears the column
-- when the person looks at the session (`POST /v1/projects/{id}/seen`). The
-- trigger sets only this column: `updated_at`, which orders the sidebar, moves
-- as before.
--
-- Additive: a control plane from before reads and writes as it did.

alter table public.projects add column if not exists attention text check (attention in ('input', 'done'));

create index if not exists project_events_turn on public.project_events (turn_id, id) where turn_id is not null;

create or replace function public.moody_note_attention()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    if new.kind in ('ask', 'approval') or (new.kind = 'ui' and new.data -> 'waits' = 'true'::jsonb) then
        update projects set attention = 'input' where id = new.project_id and attention is distinct from 'input';
    elsif new.kind in ('user_message', 'approval_result') then
        update projects set attention = null where id = new.project_id and attention is not null;
    elsif new.kind = 'turn_end' then
        update projects set attention = 'done'
        where id = new.project_id
          and (attention is null or (attention = 'input' and not exists (
              select 1 from project_events asked
              where asked.turn_id = new.turn_id
                and (asked.kind = 'ask' or (asked.kind = 'ui' and asked.data -> 'waits' = 'true'::jsonb)))));
    end if;
    return null;
end;
$$;

drop trigger if exists project_events_attention on public.project_events;
create trigger project_events_attention after insert on public.project_events
    for each row execute function public.moody_note_attention();

revoke execute on function public.moody_note_attention() from public, anon, authenticated;
grant execute on function public.moody_note_attention() to service_role;
