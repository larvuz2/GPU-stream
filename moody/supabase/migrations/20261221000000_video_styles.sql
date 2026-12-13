-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The catalog of video styles: every style Moody can make, each with an
-- example film (`moody/control/styles.py`, `styles_build.py`). The code films
-- of cpp-3d-styles (MIT, petergpt and contributors; ids `cf-<number>`, made by
-- the `code-film` skill) and Moody's own styles (`mo-*`, `mf-*`, `as-*`) are
-- one table, `video_styles`, which mirrors the index an operator publishes
-- (`styles.publish`): a style's name, its one-line description, the skill that
-- makes it, what a person reads it was made with, its values in the page's
-- four filter groups (visual style, subject, mood, color) and whether it is
-- simple, the paths of its poster and clip (in the public bucket `styles` for
-- a code film, a site path under `/media/` for Moody's own), the clip's size,
-- the words it is found by, a code film's recipe as upstream wrote it, the
-- ready-made style of its skill where it is one, and whether it is hidden.
-- `place` is the catalog's order (Moody's own first, then code films by
-- number), which a list without words follows. `published_at` is when the
-- publish that last wrote a row ran, so a publish removes what its index no
-- longer lists by that stamp alone.
--
-- The words a style is found by are one generated column of its own row: a
-- `tsvector` over its name, its words, its line, and its recipe's signature,
-- stemmed (English) and as written (simple), weighted in that order.
--
-- Only the control plane reads or writes it, with the service role, as every
-- other table: row-level security is on with no policy, so a browser's keys
-- reach no row and no function; the page ships its own copy of the catalog.
-- The media are public: a poster or a clip needs no signed link, and the
-- bucket takes only a WebP picture, an MP4 clip, or the plain-text notice.
--
-- A project started from a style keeps the style's id (`projects.video_style`),
-- which its first turn's state names (`styles.first_turn`), and so does a
-- signed-out visitor's first reply (`guest_replies.video_style`), which the
-- project that claims it takes the style from.

-- The words a style is found by, as one `tsvector`. A function of its own, declared immutable, since a generated
-- column takes only immutable expressions and `array_to_string` is not declared one.
create function public.moody_video_style_words(p_name text, p_words text[], p_line text, p_recipe jsonb)
returns tsvector
language sql
immutable
parallel safe
set search_path = ''
as $$
    select pg_catalog.setweight(pg_catalog.to_tsvector('english'::regconfig, coalesce(p_name, '')), 'A')
        || pg_catalog.setweight(pg_catalog.to_tsvector('simple'::regconfig, coalesce(p_name, '')), 'A')
        || pg_catalog.setweight(pg_catalog.to_tsvector('english'::regconfig, coalesce(pg_catalog.array_to_string(p_words, ' '), '')), 'B')
        || pg_catalog.setweight(pg_catalog.to_tsvector('simple'::regconfig, coalesce(pg_catalog.array_to_string(p_words, ' '), '')), 'B')
        || pg_catalog.setweight(pg_catalog.to_tsvector('english'::regconfig, coalesce(p_line, '')), 'C')
        || pg_catalog.setweight(pg_catalog.to_tsvector('english'::regconfig, coalesce(p_recipe ->> 'signature', '')), 'D')
$$;

create table public.video_styles (
    id text primary key check (id ~ '^(cf-[0-9]{1,4}|(mo|mf|as)-[a-z0-9]+(-[a-z0-9]+)*)$'),
    name text not null check (char_length(name) between 1 and 120),
    line text not null check (char_length(line) between 1 and 300),
    skill text not null check (skill ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    made_with text not null default '',
    visual text[] not null default '{}',
    subject text[] not null default '{}',
    mood text[] not null default '{}',
    color text[] not null default '{}',
    simple boolean not null default false,
    -- The poster and the clip: paths in the bucket `styles`, or site paths under /media/ for Moody's own films
    poster text not null,
    clip text not null,
    width integer check (width > 0),
    height integer check (height > 0),
    seconds real check (seconds > 0),
    words text[] not null default '{}',
    -- A code film's recipe as upstream wrote it (signature, form, surface, optics, timing, check, entry, source, ...)
    recipe jsonb,
    -- The ready-made style of its skill, where it is one (the motion skill's `map`), or empty
    style text not null default '',
    hidden boolean not null default false,
    place integer not null default 0,
    search tsvector generated always as (public.moody_video_style_words(name, words, line, recipe)) stored,
    published_at timestamptz not null default now(),
    check (id not like 'cf-%' or recipe is not null)
);

create index video_styles_search on public.video_styles using gin (search);
create index video_styles_listed on public.video_styles (place, id) where not hidden;

alter table public.video_styles enable row level security;

-- One page of the shown styles in one statement: `{items, total}`.
--
-- With words, a style is found where its words match them as a web search
-- reads them (stemmed English: "streets" finds "street") or where each word
-- starts one of its words ("waterco" finds "watercolor"), ranked by both, then
-- by the catalog's order. Without, every shown style is listed in the
-- catalog's order. Each filter group given keeps the styles carrying any of
-- its values; `p_simple` true keeps the simple ones. Hidden styles are never
-- answered. The page is at most 60 styles.
create function public.moody_video_styles_search(
    p_query text default '',
    p_visual text[] default null,
    p_subject text[] default null,
    p_mood text[] default null,
    p_color text[] default null,
    p_simple boolean default null,
    p_limit integer default 3,
    p_offset integer default 0
)
returns jsonb
language sql
stable
set search_path = ''
as $$
    with asked as (
        select nullif(pg_catalog.btrim(coalesce(p_query, '')), '') as words
    ),
    queries as (
        select
            asked.words is not null as searching,
            case when asked.words is null then null else pg_catalog.websearch_to_tsquery('english'::regconfig, asked.words) end as stemmed,
            (
                select pg_catalog.to_tsquery('simple'::regconfig, pg_catalog.string_agg(word || ':*', ' & '))
                from pg_catalog.regexp_split_to_table(pg_catalog.lower(coalesce(asked.words, '')), '[^a-z0-9]+') as word
                where word <> ''
            ) as prefixed
        from asked
    ),
    chosen as (
        select
            s.*,
            case when q.searching
                then coalesce(pg_catalog.ts_rank(s.search, q.stemmed), 0) + coalesce(pg_catalog.ts_rank(s.search, q.prefixed), 0)
                else 0
            end as rank
        from public.video_styles s, queries q
        where not s.hidden
            and (not q.searching or s.search @@ q.stemmed or s.search @@ q.prefixed)
            and (p_visual is null or s.visual operator(pg_catalog.&&) p_visual)
            and (p_subject is null or s.subject operator(pg_catalog.&&) p_subject)
            and (p_mood is null or s.mood operator(pg_catalog.&&) p_mood)
            and (p_color is null or s.color operator(pg_catalog.&&) p_color)
            and (p_simple is null or not p_simple or s.simple)
    ),
    page as (
        select
            chosen.*,
            pg_catalog.row_number() over (order by rank desc, place, id) as at
        from chosen
        order by at
        limit least(greatest(coalesce(p_limit, 3), 1), 60)
        offset greatest(coalesce(p_offset, 0), 0)
    )
    select pg_catalog.jsonb_build_object(
        'items', coalesce((
            select pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object(
                'id', p.id, 'name', p.name, 'line', p.line, 'skill', p.skill, 'made_with', p.made_with,
                'visual', pg_catalog.to_jsonb(p.visual), 'subject', pg_catalog.to_jsonb(p.subject),
                'mood', pg_catalog.to_jsonb(p.mood), 'color', pg_catalog.to_jsonb(p.color), 'simple', p.simple,
                'poster', p.poster, 'clip', p.clip, 'width', p.width, 'height', p.height, 'seconds', p.seconds,
                'style', p.style, 'recipe', p.recipe
            ) order by p.at)
            from page p
        ), '[]'::jsonb),
        'total', (select pg_catalog.count(*) from chosen)
    )
$$;

revoke execute on function public.moody_video_style_words(text, text[], text, jsonb) from public, anon, authenticated;
grant execute on function public.moody_video_style_words(text, text[], text, jsonb) to service_role;
revoke execute on function public.moody_video_styles_search(text, text[], text[], text[], text[], boolean, integer, integer)
    from public, anon, authenticated;
grant execute on function public.moody_video_styles_search(text, text[], text[], text[], text[], boolean, integer, integer)
    to service_role;

-- The style a project was started from on the landing page, or null; its first turn's state names it
alter table public.projects add column if not exists video_style text
    check (video_style is null or video_style ~ '^(cf-[0-9]{1,4}|(mo|mf|as)-[a-z0-9]+(-[a-z0-9]+)*)$');

-- The styles' media: a public bucket, since a poster or a clip needs no signed link, which takes only a WebP
-- picture, an MP4 clip, or the plain-text notice, each of at most 8 MB, where Storage has those limits. A database
-- without Supabase Storage (the migration's own checks) has no storage schema, and skips this.
do $$
begin
    if exists (select 1 from information_schema.tables where table_schema = 'storage' and table_name = 'buckets') then
        insert into storage.buckets (id, name, public) values ('styles', 'styles', true)
        on conflict (id) do update set public = true;
        if exists (
            select 1 from information_schema.columns
            where table_schema = 'storage' and table_name = 'buckets' and column_name = 'allowed_mime_types'
        ) then
            execute $limits$
                update storage.buckets
                set file_size_limit = 8388608, allowed_mime_types = array['image/webp', 'video/mp4', 'text/plain']
                where id = 'styles'
            $limits$;
        end if;
    end if;
end;
$$;

-- A signed-out visitor's first reply keeps the style they chose too (`guest.py`), checked against the catalog by
-- the control plane as a project's is, so the project that claims the reply keeps it (`Sessions.create_project`).
-- The admission takes it as one more argument, which its callers may leave out; the function is made again, since
-- an added argument is another function to Postgres, and calls of the old one would find two.
alter table public.guest_replies add column if not exists video_style text
    check (video_style is null or video_style ~ '^(cf-[0-9]{1,4}|(mo|mf|as)-[a-z0-9]+(-[a-z0-9]+)*)$');

drop function public.moody_guest_admit(text, text, text, text, text, integer, integer, numeric, numeric);

create function public.moody_guest_admit(
    p_network text, p_secret_hash text, p_prompt text, p_discipline text, p_format text,
    p_hour_cap integer, p_day_cap integer, p_day_usd numeric, p_reserve_usd numeric, p_video_style text default null
)
returns public.guest_replies
language plpgsql
security definer
set search_path = public
as $$
declare
    made public.guest_replies;
begin
    perform pg_advisory_xact_lock(hashtext('moody_guest_admit'));
    if (select count(*) from guest_admissions
        where network = p_network and admitted_at > now() - interval '1 hour') >= p_hour_cap then
        raise exception 'guest_network_hour';
    end if;
    if (select count(*) from guest_admissions
        where network = p_network and admitted_at > now() - interval '1 day') >= p_day_cap then
        raise exception 'guest_network_day';
    end if;
    if (select coalesce(sum(cost_usd), 0) from guest_admissions
        where admitted_at > now() - interval '1 day') + p_reserve_usd > p_day_usd then
        raise exception 'guest_day_spend';
    end if;
    insert into guest_replies (secret_hash, prompt, discipline, format, video_style)
    values (p_secret_hash, p_prompt, coalesce(p_discipline, ''), coalesce(p_format, ''), nullif(p_video_style, ''))
    returning * into made;
    insert into guest_admissions (id, network, cost_usd) values (made.id, p_network, p_reserve_usd);
    return made;
end;
$$;

revoke execute on function public.moody_guest_admit(text, text, text, text, text, integer, integer, numeric, numeric, text)
    from public, anon, authenticated;
grant execute on function public.moody_guest_admit(text, text, text, text, text, integer, integer, numeric, numeric, text)
    to service_role;
