-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- What Moody learns of a person from their sessions, and one session's agent
-- reading the others (`moody/control/portrait.py`, `moody/control/across.py`).
--
-- - A learned note is a row of `account_memories` of the origin `learned`,
--   with a `topic` in the learner's own words, and `memory_sources` names
--   the sessions it was learned from, by the writing of the note each one
--   showed: 1 as it was first written, one more each time it was rewritten,
--   and 0 for a session that only bears it out, through a note dropped for
--   it. A session named for a writing shows it by itself, so a note goes
--   once one of its writings has no session left: no words that only a
--   deleted or a private session said stay in it, whoever else bears the
--   rest out. A note rewritten as another is dropped for it may hold that
--   one's words, so it takes over that one's writings too. A note the agent
--   or the person rewrites becomes theirs (`moody_save_memory`), and the
--   learner never touches it again.
-- - `projects.learned_event` is the last event of a session the learner has
--   read, so a pass reads only what is new and what was forgotten is not
--   learned again from the words it came from. `projects.digest` is a line
--   of what the session is, written by the same pass.
-- - `profiles.ideas` are the few next pieces a pass thought of, each `{label,
--   ask, from, at}` with the sessions it came from and when; one of a deleted
--   session goes with it. `profiles.learned_at` is when the last pass ended
--   and `profiles.learning_at` when the one going on was claimed.
-- - `profiles.forgot_at` is when a session of the account was last deleted
--   or turned private, which every conversation of theirs that was told of
--   it is told again without it by (`memory.block_hash`).
--
-- A session whose own memory switch is off (`projects.memory`) is private
-- both ways: no function here reads it, names it as a source, or searches
-- it, and turning the switch off forgets what was learned there, as
-- deleting the session does. Words written while the switch was off stay
-- unread once it is on (`moody_skip_learning`). What another session or the
-- learner may read of the rest is one view, `moody_shared_words`.
--
-- Every function that writes both the account's sessions and its profile
-- locks the sessions first, the order a session's own triggers take.
--
-- The rule of the first migration holds: row-level security is on with no
-- policy, so only the control plane reaches these tables, with the service
-- role, and the functions are executable by it alone.

alter table public.profiles
    add column if not exists learned_at timestamptz,
    add column if not exists learning_at timestamptz,
    add column if not exists forgot_at timestamptz,
    add column if not exists ideas jsonb not null default '[]'::jsonb check (jsonb_typeof(ideas) = 'array');

alter table public.projects
    add column if not exists learned_event bigint not null default 0,
    add column if not exists digest text not null default '' check (char_length(digest) <= 300);

alter table public.account_memories
    add column if not exists topic text not null default '' check (char_length(topic) <= 60),
    drop constraint account_memories_origin_check,
    add constraint account_memories_origin_check check (origin in ('agent', 'person', 'learned'));

create table public.memory_sources (
    memory_id uuid not null references public.account_memories (id) on delete cascade,
    project_id uuid not null references public.projects (id) on delete cascade,
    writing smallint not null default 1 check (writing >= 0),
    seen_at timestamptz not null default now(),
    primary key (memory_id, project_id, writing)
);
create index memory_sources_by_project on public.memory_sources (project_id);
alter table public.memory_sources enable row level security;
revoke all on public.memory_sources from anon, authenticated;

-- What was said in a session, apart from the tool results and the snapshots its log mostly is.
create index project_events_said on public.project_events (project_id, id)
    where kind in ('user_message', 'text', 'ask', 'away');

-- What was said in the sessions that share their memory, as anything outside each session may read it, and whether the
-- learner has yet to: the person's messages, the agent's whole answers, and its questions. Subagents' words, an
-- answer's snapshots, a turn's repeat of queued messages, and the turn a linked repository opens are left out. Of a
-- session that took in outside content only what the person typed is here, since the agent's words may carry what that
-- content planted: not its answers, nor a card's words, nor an answer it offered for a tap (`Sessions.person_said`).
create view public.moody_shared_words with (security_invoker = true) as
select p.user_id, e.project_id, e.id as event_id, e.kind, e.created_at as said_at, e.data, e.id > p.learned_event as unread
from public.projects p
join public.project_events e on e.project_id = p.id
where p.memory and e.kind in ('user_message', 'text', 'ask')
    and e.data ->> 'agent_id' is null and e.data ->> 'partial' is null and not e.data ? 'messages' and not e.data ? 'linked'
    and (not p.outside_content or (
        e.kind = 'user_message' and not e.data ? 'ui' and not exists (
            select 1
            from public.project_events offered
            cross join lateral jsonb_path_query(offered.data, '$.options[*]') given (option)
            where offered.project_id = e.project_id and offered.kind in ('ask', 'away')
                and public.moody_memory_key(coalesce(given.option ->> 'label', given.option #>> '{}'))
                    = public.moody_memory_key(e.data ->> 'text')
        )
    ));
revoke all on public.moody_shared_words from anon, authenticated;

-- A learned note goes once a writing of it has no session left that showed it.
create function public.moody_forget_unsourced() returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    delete from account_memories m
    where m.id = old.memory_id and m.origin = 'learned'
        and not exists (select 1 from memory_sources s where s.memory_id = m.id and s.writing = old.writing);
    return null;
end;
$$;
create trigger memory_sources_forget
    after delete on public.memory_sources
    for each row when (old.writing > 0) execute function public.moody_forget_unsourced();

-- What was learned in a session goes with it, and where the session turns private: the notes a writing of which it alone
-- showed, its line, and any idea that came from it. The account's other conversations are told what is known again.
create function public.moody_forget_session() returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    if tg_op = 'UPDATE' then
        delete from memory_sources where project_id = old.id;
        update projects set digest = '' where id = old.id and digest <> '';
    end if;
    update profiles
    set forgot_at = clock_timestamp(), ideas = coalesce(
        (select jsonb_agg(idea) from jsonb_array_elements(ideas) idea where not coalesce(idea -> 'from' ? old.id::text, false)), '[]'
    )
    where id = old.user_id and old.memory;
    return null;
end;
$$;
create trigger projects_forget_deleted
    after delete on public.projects
    for each row execute function public.moody_forget_session();
create trigger projects_forget_private
    after update of memory on public.projects
    for each row when (old.memory and not new.memory) execute function public.moody_forget_session();

-- As before, and a learned note that is rewritten, or said again word for word, becomes the writer's: the learner no
-- longer touches it, and it outlives the sessions it was learned from.
create or replace function public.moody_save_memory(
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
            if prior.origin = 'learned' then
                update account_memories set origin = p_origin where id = prior.id returning * into prior;
            end if;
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
    update account_memories
    set kind = p_kind, text = p_text, updated_at = now(),
        origin = case when origin = 'learned' then p_origin else origin end
    where id = p_id
    returning * into saved;
    return jsonb_build_object(
        'memory', to_jsonb(saved), 'previous', jsonb_build_object('kind', prior.kind, 'text', prior.text), 'existing', false
    );
end;
$$;

-- Claim the accounts a learning pass is due for, at most `p_limit`, each answered as `{user_id, claim}`: memory on,
-- words of theirs unread in a session that shares its memory, the newest of them `p_quiet_minutes` old or the oldest
-- `p_longest_minutes`, the last pass `p_gap_minutes` past, and no pass going on, which one claimed `p_stale_minutes`
-- ago no longer is. The claim is the moment it was made, which `moody_learn` holds a pass to.
create function public.moody_claim_learning(
    p_limit integer, p_quiet_minutes integer, p_longest_minutes integer, p_gap_minutes integer, p_stale_minutes integer
)
returns setof jsonb
language plpgsql
security definer
set search_path = public
as $$
begin
    perform pg_advisory_xact_lock(hashtext('moody_claim_learning'));
    return query
    with due as (
        select pr.id
        from profiles pr
        cross join lateral (
            select min(w.said_at) as since, max(w.said_at) as latest
            from moody_shared_words w
            where w.user_id = pr.id and w.unread and w.kind = 'user_message'
        ) said
        where pr.memory_on
            and (pr.learned_at is null or pr.learned_at < now() - make_interval(mins => p_gap_minutes))
            and (pr.learning_at is null or pr.learning_at < now() - make_interval(mins => p_stale_minutes))
            and (said.latest < now() - make_interval(mins => p_quiet_minutes)
                or said.since < now() - make_interval(mins => p_longest_minutes))
        order by said.since
        limit p_limit
        for no key update of pr skip locked
    )
    update profiles pr set learning_at = clock_timestamp() from due where pr.id = due.id
    returning jsonb_build_object('user_id', pr.id, 'claim', pr.learning_at);
end;
$$;

-- What an account's learner has yet to read, at most `p_limit` events: session by session, the one with the oldest unread
-- message first, each in the order it was said. A session with nothing new of the person's own is left for later.
create function public.moody_unlearned(p_user uuid, p_limit integer)
returns table (project_id uuid, event_id bigint, kind text, said_at timestamptz, data jsonb)
language sql
stable
security definer
set search_path = public
as $$
    with words as (select * from moody_shared_words w where w.user_id = p_user and w.unread),
    begun as (select w.project_id, min(w.event_id) as first from words w where w.kind = 'user_message' group by w.project_id)
    select w.project_id, w.event_id, w.kind, w.said_at, w.data
    from words w
    join begun b on b.project_id = w.project_id
    order by b.first, w.event_id
    limit p_limit;
$$;

-- Keep what one step of a pass learned, whole or not at all, and answer the notes it added and rewrote, each as `{id,
-- topic, text, new, sessions}` with the sessions that show it as it reads.
--
-- `p_notes` are operations in order, the changes first, each on the account's own learned notes alone: `add` (`kind`,
-- `topic`, `text`, `sessions`), `change` (the same with an `id`), `seen` (an `id` met again in `sessions`), and `drop`
-- (an `id` with the `sessions` it is no longer true by, or `into`, the note that takes its sessions over). `sessions`
-- are held to the account's own that share their memory, and an operation left with none does nothing. They are the
-- ones that show the note by themselves: a new writing's where it is added or changed, and every writing's where it is
-- seen again. Nothing is added that the account already keeps word for word, whoever wrote it, nor past `p_most`
-- learned notes or 200 in all. `p_digests` is a line by session, `p_ideas` replaces the ideas where it is not null, and
-- `p_read` is the last event read by session. `p_done` ends the pass. A pass that is no longer the account's (its
-- claim lapsed, memory turned off or forgotten since) is refused (`not_learning`).
create function public.moody_learn(
    p_user uuid, p_claim timestamptz, p_notes jsonb, p_digests jsonb, p_ideas jsonb, p_read jsonb, p_done boolean, p_most integer
)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
    note jsonb;
    shared uuid[];
    met uuid[];
    kept account_memories;
    target uuid;
    -- The writing of the note that the sessions met show, or null for every one it has
    shown smallint;
    written jsonb := '[]'::jsonb;
begin
    select coalesce(array_agg(mine.id), '{}') into shared
    from (select id from projects where user_id = p_user and memory order by id for no key update) mine;
    perform 1 from profiles where id = p_user and memory_on and learning_at = p_claim for no key update;
    if not found then
        raise exception 'not_learning' using errcode = 'P0001';
    end if;

    for note in
        select value from jsonb_array_elements(p_notes) with ordinality given (value, place)
        order by value ->> 'op' <> 'change', place
    loop
        select coalesce(array_agg(distinct s.id::uuid), '{}') into met
        from jsonb_array_elements_text(coalesce(note -> 'sessions', '[]')) s (id)
        where s.id::uuid = any (shared);
        target := null;
        shown := null;
        continue when cardinality(met) = 0 and note ->> 'into' is null;
        if note ->> 'op' = 'add' then
            select * into kept from account_memories
            where user_id = p_user and moody_memory_key(text) = moody_memory_key(note ->> 'text')
            order by created_at
            limit 1;
            if found then
                continue when kept.origin <> 'learned';
                target := kept.id;
            else
                continue when (select count(*) from account_memories where user_id = p_user and origin = 'learned') >= p_most
                    or (select count(*) from account_memories where user_id = p_user) >= 200;
                insert into account_memories (user_id, kind, topic, text, origin)
                values (p_user, note ->> 'kind', note ->> 'topic', note ->> 'text', 'learned')
                returning * into kept;
                target := kept.id;
                shown := 1;
                written := written || jsonb_build_object(
                    'id', kept.id, 'topic', kept.topic, 'text', kept.text, 'new', true, 'sessions', met
                );
            end if;
        elsif note ->> 'op' = 'change' then
            continue when exists (
                select 1 from account_memories
                where user_id = p_user and id <> (note ->> 'id')::uuid
                    and moody_memory_key(text) = moody_memory_key(note ->> 'text')
            );
            update account_memories
            set kind = note ->> 'kind', topic = note ->> 'topic', text = note ->> 'text', updated_at = now()
            where id = (note ->> 'id')::uuid and user_id = p_user and origin = 'learned'
            returning * into kept;
            continue when not found;
            target := kept.id;
            select max(writing) + 1 into shown from memory_sources where memory_id = target;
            written := written || jsonb_build_object(
                'id', kept.id, 'topic', kept.topic, 'text', kept.text, 'new', false, 'sessions', met
            );
        elsif note ->> 'op' = 'seen' then
            update account_memories set updated_at = now()
            where id = (note ->> 'id')::uuid and user_id = p_user and origin = 'learned'
            returning id into target;
        elsif note ->> 'op' = 'drop' then
            select id into target from account_memories
            where id = (note ->> 'into')::uuid and user_id = p_user and origin = 'learned' and id <> (note ->> 'id')::uuid;
            continue when target is null and cardinality(met) = 0;
            -- The last writing of the note it is dropped into, where this step rewrote that one
            select max(writing) into shown from memory_sources
            where memory_id = target and written @> jsonb_build_array(jsonb_build_object('id', target));
            insert into memory_sources (memory_id, project_id, writing, seen_at)
            select target, s.project_id, case when s.writing > 0 then coalesce(shown + s.writing, 0) else 0 end, max(s.seen_at)
            from memory_sources s
            join account_memories m on m.id = s.memory_id
            where target is not null and m.id = (note ->> 'id')::uuid and m.user_id = p_user and m.origin = 'learned'
            group by 2, 3
            on conflict (memory_id, project_id, writing) do nothing;
            delete from account_memories where id = (note ->> 'id')::uuid and user_id = p_user and origin = 'learned';
            continue;
        end if;
        if target is not null then
            insert into memory_sources (memory_id, project_id, writing)
            select target, m.id, w.writing
            from unnest(met) m (id)
            cross join (
                select shown where shown is not null
                union
                select s.writing from memory_sources s where shown is null and s.memory_id = target and s.writing > 0
            ) w (writing)
            on conflict (memory_id, project_id, writing) do update set seen_at = now();
        end if;
    end loop;

    update projects p set digest = d.value
    from jsonb_each_text(p_digests) d
    where p.id = d.key::uuid and p.id = any (shared);
    update projects p set learned_event = greatest(p.learned_event, r.value::bigint)
    from jsonb_each_text(p_read) r
    where p.id = r.key::uuid and p.user_id = p_user;
    update profiles
    set ideas = case when p_ideas is null then ideas else coalesce((
            select jsonb_agg(idea) from jsonb_array_elements(p_ideas) idea
            where not exists (select 1 from jsonb_array_elements_text(idea -> 'from') f (id) where f.id::uuid <> all (shared))
        ), '[]') end,
        learned_at = case when p_done then now() else learned_at end,
        learning_at = case when p_done then null else learning_at end
    where id = p_user;
    return written;
end;
$$;

-- Leave unread what was written in a session so far, or in every session of the account where `p_project` is null, and
-- end a pass going on: what turning memory on again calls, so nothing written while it was off is learned.
create function public.moody_skip_learning(p_user uuid, p_project uuid)
returns void
language plpgsql
security definer
set search_path = public
as $$
begin
    perform 1 from projects where user_id = p_user and (p_project is null or id = p_project) order by id for no key update;
    update projects p
    set learned_event = greatest(
        p.learned_event, coalesce((select max(e.id) from project_events e where e.project_id = p.id), 0)
    )
    where p.user_id = p_user and (p_project is null or p.id = p_project);
    update profiles set learning_at = null where id = p_user;
end;
$$;

-- Forget every note of the account, with its ideas and its sessions' lines, and learn none of it again from what was
-- already written.
create function public.moody_forget_memories(p_user uuid)
returns void
language plpgsql
security definer
set search_path = public
as $$
begin
    perform moody_skip_learning(p_user, null);
    update projects set digest = '' where user_id = p_user and digest <> '';
    update profiles set ideas = '[]'::jsonb where id = p_user;
    delete from account_memories where user_id = p_user;
end;
$$;

-- A text as two words are compared in a search: in one case and without accents, in any script.
create function public.moody_plain(p_text text)
returns text
language sql
immutable
set search_path = ''
as $$
    select regexp_replace(normalize(lower(p_text), nfkd), U&'[\0300-\036f]', '', 'g');
$$;

-- What was said in the account's other sessions (`moody_shared_words`), and what their libraries hold, that has any of
-- `p_words`, which the caller gives as `moody_plain` writes them: the most words first, then the newest, at most `p_each`
-- of one session, so none crowds out the others, each with the passage around the first word found. The library of a
-- session that took in outside content is left out, so a search hands on nothing such content could have written.
create function public.moody_search_sessions(p_user uuid, p_except uuid, p_words text[], p_limit integer, p_each integer)
returns table (project_id uuid, event_id bigint, kind text, said_at timestamptz, passage text, hits integer)
language sql
stable
security definer
set search_path = public
as $$
    with said as (
        select w.project_id, w.event_id, w.kind, w.said_at, w.data ->> 'text' as words
        from moody_shared_words w
        where w.user_id = p_user and w.project_id is distinct from p_except and w.kind <> 'ask'
        union all
        select a.project_id, null, 'library', a.updated_at, concat_ws(' ', a.tag, a.name, a.section, a.description)
        from projects p
        join assets a on a.project_id = p.id
        where p.user_id = p_user and p.memory and p.id is distinct from p_except and not p.outside_content
    ),
    -- The offset keeps the plain text one computed value, and the passages are cut for the rows answered alone
    found as (
        select s.*, (select count(*)::integer from unnest(p_words) w where position(w in s.plain) > 0) as hits
        from (select *, moody_plain(words) as plain from said offset 0) s
    ),
    ranked as (
        select f.*, row_number() over (partition by f.project_id order by f.hits desc, f.said_at desc) as place
        from found f
        where f.hits > 0
    ),
    best as (
        select * from ranked r where r.place <= p_each order by r.hits desc, r.said_at desc limit p_limit
    )
    select b.project_id, b.event_id, b.kind, b.said_at,
        substring(b.words from greatest(1, (
            select min(position(w in b.plain)) from unnest(p_words) w where position(w in b.plain) > 0
        ) - 100) for 300),
        b.hits
    from best b
    order by b.hits desc, b.said_at desc;
$$;

revoke execute on function public.moody_forget_unsourced() from public, anon, authenticated;
revoke execute on function public.moody_forget_session() from public, anon, authenticated;
revoke execute on function public.moody_claim_learning(integer, integer, integer, integer, integer) from public, anon, authenticated;
grant execute on function public.moody_claim_learning(integer, integer, integer, integer, integer) to service_role;
revoke execute on function public.moody_unlearned(uuid, integer) from public, anon, authenticated;
grant execute on function public.moody_unlearned(uuid, integer) to service_role;
revoke execute on function public.moody_learn(uuid, timestamptz, jsonb, jsonb, jsonb, jsonb, boolean, integer) from public, anon, authenticated;
grant execute on function public.moody_learn(uuid, timestamptz, jsonb, jsonb, jsonb, jsonb, boolean, integer) to service_role;
revoke execute on function public.moody_skip_learning(uuid, uuid) from public, anon, authenticated;
grant execute on function public.moody_skip_learning(uuid, uuid) to service_role;
revoke execute on function public.moody_forget_memories(uuid) from public, anon, authenticated;
grant execute on function public.moody_forget_memories(uuid) to service_role;
revoke execute on function public.moody_plain(text) from public, anon, authenticated;
revoke execute on function public.moody_search_sessions(uuid, uuid, text[], integer, integer) from public, anon, authenticated;
grant execute on function public.moody_search_sessions(uuid, uuid, text[], integer, integer) to service_role;
