-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- An account's memory (`moody/control/memory.py`): what the agent of every
-- one of a person's projects knows of them.
--
-- - `profiles.preferences` is one text the person writes, how Moody should
--   work with them; `profiles.memory_on` is the account's master switch.
-- - `projects.memory` is a project's own switch: off, its turns read no
--   memory and are offered none of its tools or skills.
-- - `projects.outside_content` is set, once and for good, the first time a
--   turn of the project takes in text someone other than the person or
--   Moody wrote; from then on every note the agent would save in the
--   project is a proposal the person accepts or dismisses.
-- - `projects.memory_block` is the hash of the last memory block the
--   project's session was sent, and `projects.memory_block_at` the id of the
--   session transcript's last compaction when it was sent (0 for none), so a
--   block is sent again where it changed or where a compaction since may
--   have summarized it away (`moody_transcript_compacted`).
-- - `account_memories` are small notes, one fact each, of a kind, written by
--   the agent in a turn or by the person (`origin`), with the project a note
--   was written in while that project lasts.
-- - `account_skills` are procedures in a skill's shape, unique by name in
--   the account; the control plane refuses a name a deployed skill has.
--
-- Every row goes with its profile. The caps (200 notes, 30 skills) are held
-- here, by the write functions, under a lock of the profile's row, so two
-- writes of one account at once never pass them; the sizes are held by the
-- tables' checks. A memory event joins the project's log (`memory`), which
-- the page shows as a chip the person can undo or a proposal they accept.
--
-- The rule of the first migration holds: row-level security is on with no
-- policy, so only the control plane reaches these tables, with the service
-- role, and the functions are executable by it alone.

alter table public.profiles
    add column if not exists memory_on boolean not null default true,
    add column if not exists preferences text not null default '' check (char_length(preferences) <= 4000);

alter table public.projects
    add column if not exists memory boolean not null default true,
    add column if not exists outside_content boolean not null default false,
    add column if not exists memory_block text check (memory_block is null or char_length(memory_block) = 64),
    add column if not exists memory_block_at bigint;

-- A project that took in outside content keeps the mark whatever a later write says.
create or replace function public.moody_keep_outside_content() returns trigger
language plpgsql
set search_path = ''
as $$
begin
    new.outside_content := old.outside_content or new.outside_content;
    return new;
end;
$$;
revoke all on function public.moody_keep_outside_content() from public, anon, authenticated;

create trigger projects_outside_content_kept
    before update of outside_content on public.projects
    for each row execute function public.moody_keep_outside_content();

create table public.account_memories (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.profiles (id) on delete cascade,
    kind text not null check (kind in ('preference', 'fact', 'correction', 'decision', 'reference')),
    text text not null check (char_length(text) between 1 and 500 and text ~ '\S'),
    origin text not null check (origin in ('agent', 'person')),
    project_id uuid references public.projects (id) on delete set null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);
create index account_memories_by_user on public.account_memories (user_id, updated_at desc);
alter table public.account_memories enable row level security;
revoke all on public.account_memories from anon, authenticated;

create table public.account_skills (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references public.profiles (id) on delete cascade,
    name text not null check (name ~ '^[a-z][a-z0-9-]{1,39}$'),
    description text not null check (char_length(description) between 1 and 300),
    body text not null check (char_length(body) between 1 and 20000),
    enabled boolean not null default true,
    origin text not null check (origin in ('agent', 'person')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (user_id, name)
);
alter table public.account_skills enable row level security;
revoke all on public.account_skills from anon, authenticated;

alter table public.project_events drop constraint project_events_kind_check;
alter table public.project_events add constraint project_events_kind_check check (kind in (
    'user_message', 'text', 'thinking', 'tool_start', 'tool_end', 'ask', 'plan', 'library', 'engine', 'screen',
    'preview', 'agent', 'approval', 'approval_result', 'ui', 'usage', 'turn_end', 'error',
    'browser_request', 'browser_claim', 'browser_result', 'browser_state', 'message_read', 'artifact', 'game',
    'unreal_handover', 'memory'
));

-- The id of the last compaction in a session's transcript, either loop's, or 0 where it has none. A new
-- compaction always has a larger id, so a turn that finds another id than the one its project kept with the memory
-- block knows the session may no longer hold that block. Like `moody_transcript_start`, it repeats the predicate of
-- `agent_transcripts_compactions` and reads no entry.
create function public.moody_transcript_compacted(p_project uuid, p_project_key text, p_session text, p_subpath text)
returns bigint
language sql
stable
security definer
set search_path = public
as $$
    select coalesce(max(t.id), 0)
    from agent_transcripts t
    where t.project_id = p_project and t.project_key = p_project_key and t.session_id = p_session
        and t.subpath = p_subpath
        and (t.entry ->> 'type' = 'compaction' or t.entry ->> 'subtype' = 'compact_boundary');
$$;

-- A note's text as two notes are compared to be one (`memory.same_text`): without zero-width characters, its
-- whitespace (a no-break space among it) collapsed and trimmed, in one case, and without the sentence's closing
-- punctuation. Kind is not compared: one fact kept under two kinds is still one note.
create function public.moody_memory_key(p_text text)
returns text
language sql
immutable
set search_path = ''
as $$
    select rtrim(
        lower(btrim(regexp_replace(
            translate(p_text, chr(160) || chr(8239) || chr(8203) || chr(8204) || chr(8205) || chr(8288) || chr(65279), '  '),
            '\s+', ' ', 'g'
        ))),
        ' .!?' || chr(8230)
    );
$$;

-- Keep a memory: a new one where `p_id` is null, refused past 200 in the account (`memory_cap`), or the account's own
-- note of that id changed in place (`no_memory` where it has none). Answers the note as kept and, for a change, its
-- kind and text before it, which an undo puts back. A project that is not the account's is not recorded. A new note
-- whose text the account already keeps, compared by `moody_memory_key` and whatever its kind, adds no row: the note
-- kept is answered, with `existing` true, so a proposal accepted twice or a save repeated keeps one note.
create function public.moody_save_memory(
    p_user uuid, p_id uuid, p_kind text, p_text text, p_origin text, p_project uuid
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    prior account_memories;
    saved account_memories;
begin
    perform 1 from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
    if p_id is null then
        select * into prior from account_memories
        where user_id = p_user
          and public.moody_memory_key(text) = public.moody_memory_key(p_text)
        order by created_at
        limit 1;
        if found then
            return jsonb_build_object('memory', to_jsonb(prior), 'previous', null, 'existing', true);
        end if;
        if (select count(*) from account_memories where user_id = p_user) >= 200 then
            raise exception 'memory_cap' using errcode = 'P0001';
        end if;
        if p_project is not null and not exists (select 1 from projects where id = p_project and user_id = p_user) then
            p_project := null;
        end if;
        insert into account_memories (user_id, kind, text, origin, project_id)
        values (p_user, p_kind, p_text, p_origin, p_project)
        returning * into saved;
        return jsonb_build_object('memory', to_jsonb(saved), 'previous', null, 'existing', false);
    end if;
    select * into prior from account_memories where id = p_id and user_id = p_user for update;
    if not found then
        raise exception 'no_memory' using errcode = 'P0001';
    end if;
    update account_memories set kind = p_kind, text = p_text, updated_at = now() where id = p_id
    returning * into saved;
    return jsonb_build_object(
        'memory', to_jsonb(saved), 'previous', jsonb_build_object('kind', prior.kind, 'text', prior.text), 'existing', false
    );
end;
$$;

-- Keep a skill of the account by its name: a new one refused past 30 in the account (`skill_cap`), or the one of that
-- name replaced, its switch kept where `p_enabled` is null. Answers the skill as kept.
create function public.moody_save_skill(
    p_user uuid, p_name text, p_description text, p_body text, p_enabled boolean, p_origin text
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    saved account_skills;
begin
    perform 1 from profiles where id = p_user for update;
    if not found then
        raise exception 'no_profile' using errcode = 'P0001';
    end if;
    update account_skills
    set description = p_description, body = p_body, enabled = coalesce(p_enabled, enabled), updated_at = now()
    where user_id = p_user and name = p_name
    returning * into saved;
    if found then
        return to_jsonb(saved);
    end if;
    if (select count(*) from account_skills where user_id = p_user) >= 30 then
        raise exception 'skill_cap' using errcode = 'P0001';
    end if;
    insert into account_skills (user_id, name, description, body, enabled, origin)
    values (p_user, p_name, p_description, p_body, coalesce(p_enabled, true), p_origin)
    returning * into saved;
    return to_jsonb(saved);
end;
$$;

revoke execute on function public.moody_transcript_compacted(uuid, text, text, text) from public, anon, authenticated;
grant execute on function public.moody_transcript_compacted(uuid, text, text, text) to service_role;
revoke execute on function public.moody_memory_key(text) from public, anon, authenticated;
revoke execute on function public.moody_save_memory(uuid, uuid, text, text, text, uuid) from public, anon, authenticated;
grant execute on function public.moody_save_memory(uuid, uuid, text, text, text, uuid) to service_role;
revoke execute on function public.moody_save_skill(uuid, text, text, text, boolean, text) from public, anon, authenticated;
grant execute on function public.moody_save_skill(uuid, text, text, text, boolean, text) to service_role;
