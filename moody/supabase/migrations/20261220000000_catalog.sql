-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- The ready-made catalog: packs of CC0 pieces (Kenney's and KayKit's models
-- first) that a person adds to a project's library with a click and the agent
-- looks through before it generates anything (`moody/control/catalog.py`,
-- `STUDIO.md`, "The ready-made catalog").
--
-- `catalog_packs` and `catalog_assets` mirror the index an operator publishes
-- (`catalog.publish`): a pack's name, source, theme, author, and license, and
-- each piece's kind, name, tags, the paths of its file and its picture in the
-- public bucket `catalog`, its size in bytes, its triangles, and its bounds in
-- its own units. A piece keeps its pack's name beside it (`pack_name`) so the
-- words it is found by are one generated column of its own row: a `tsvector`
-- over its name, its tags, and its pack's name, both stemmed (English) and as
-- written (simple), so "trees" finds a tree and "buildi" a building, weighted
-- name first, then tags, then the pack. `published_at` is when the publish
-- that last wrote a row ran, so a publish removes what its index no longer
-- lists by that stamp alone.
--
-- Only the control plane reads or writes them, with the service role, as every
-- other table: row-level security is on with no policy, so a browser's keys
-- reach no row and no function. The files themselves are public: they are
-- CC0, so their pictures need no signed link, and the bucket takes only a GLB
-- or a WebP of bounded size.

create table public.catalog_packs (
    id text primary key check (char_length(id) <= 120 and id ~ '^[a-z0-9]+(-[a-z0-9]+)*(/[a-z0-9]+(-[a-z0-9]+)*)+$'),
    source text not null check (source ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    name text not null check (char_length(name) between 1 and 120),
    theme text not null default '',
    license text not null,
    source_url text not null default '',
    author text not null default '',
    fetched date,
    published_at timestamptz not null default now(),
    check (id like source || '/%')
);

-- The words a piece is found by, as one `tsvector`. A function of its own, declared immutable, since a generated
-- column takes only immutable expressions and `array_to_string` is not declared one.
create function public.moody_catalog_words(p_name text, p_tags text[], p_pack text)
returns tsvector
language sql
immutable
parallel safe
set search_path = ''
as $$
    select pg_catalog.setweight(pg_catalog.to_tsvector('english'::regconfig, coalesce(p_name, '')), 'A')
        || pg_catalog.setweight(pg_catalog.to_tsvector('simple'::regconfig, coalesce(p_name, '')), 'A')
        || pg_catalog.setweight(pg_catalog.to_tsvector('english'::regconfig, coalesce(pg_catalog.array_to_string(p_tags, ' '), '')), 'B')
        || pg_catalog.setweight(pg_catalog.to_tsvector('simple'::regconfig, coalesce(pg_catalog.array_to_string(p_tags, ' '), '')), 'B')
        || pg_catalog.setweight(pg_catalog.to_tsvector('english'::regconfig, coalesce(p_pack, '')), 'C')
        || pg_catalog.setweight(pg_catalog.to_tsvector('simple'::regconfig, coalesce(p_pack, '')), 'C')
$$;

create table public.catalog_assets (
    id text primary key check (char_length(id) <= 120 and id ~ '^[a-z0-9]+(-[a-z0-9]+)*(/[a-z0-9]+(-[a-z0-9]+)*)+$'),
    pack text not null references public.catalog_packs (id) on delete cascade,
    pack_name text not null,
    kind text not null check (kind ~ '^[a-z]+$'),
    name text not null check (char_length(name) between 1 and 120),
    tags text[] not null default '{}',
    -- The piece's file and its picture, as paths in the bucket `catalog`
    file text not null,
    thumb text not null,
    bytes bigint not null check (bytes > 0),
    triangles integer check (triangles >= 0),
    -- Its bounds in its own units: x, y (up), z
    size double precision[] check (size is null or array_length(size, 1) = 3),
    search tsvector generated always as (public.moody_catalog_words(name, tags, pack_name)) stored,
    published_at timestamptz not null default now(),
    check (id like pack || '/%')
);

create index catalog_assets_search on public.catalog_assets using gin (search);
create index catalog_assets_listed on public.catalog_assets (pack_name, name);

alter table public.catalog_packs enable row level security;
alter table public.catalog_assets enable row level security;

-- One page of the catalog in one statement: `{items, total, packs}`.
--
-- With words, a piece is found where its words match them as a web search
-- reads them (stemmed English: "trees" finds "tree") or where each word starts
-- one of its words ("buildi" finds "building"), ranked by both, then by name.
-- Without, every piece is listed by its pack's name, then its own. `kind` and
-- `pack` narrow it; `total` counts what the page is a page of, and `packs`
-- lists each pack with how many pieces match the words and kind, whatever the
-- pack asked for, so the chips beside a search say where its pieces are. The
-- page is at most 60 pieces.
create function public.moody_catalog_search(
    p_query text default '',
    p_kind text default null,
    p_pack text default null,
    p_limit integer default 30,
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
    matched as (
        select
            a.id, a.kind, a.name, a.pack, a.pack_name, a.tags, a.file, a.thumb, a.triangles, a.size,
            case when q.searching
                then coalesce(pg_catalog.ts_rank(a.search, q.stemmed), 0) + coalesce(pg_catalog.ts_rank(a.search, q.prefixed), 0)
                else 0
            end as rank,
            q.searching
        from public.catalog_assets a, queries q
        where (p_kind is null or a.kind = p_kind)
            and (not q.searching or a.search @@ q.stemmed or a.search @@ q.prefixed)
    ),
    chosen as (
        select * from matched where p_pack is null or pack = p_pack
    ),
    page as (
        select
            chosen.*,
            pg_catalog.row_number() over (
                order by rank desc, case when searching then null else pack_name end, name, id
            ) as place
        from chosen
        order by place
        limit least(greatest(coalesce(p_limit, 30), 1), 60)
        offset greatest(coalesce(p_offset, 0), 0)
    )
    select pg_catalog.jsonb_build_object(
        'items', coalesce((
            select pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object(
                'id', p.id, 'kind', p.kind, 'name', p.name, 'pack', p.pack, 'pack_name', p.pack_name,
                'source', k.source, 'tags', pg_catalog.to_jsonb(p.tags), 'thumb', p.thumb, 'file', p.file,
                'triangles', p.triangles, 'size', pg_catalog.to_jsonb(p.size)
            ) order by p.place)
            from page p join public.catalog_packs k on k.id = p.pack
        ), '[]'::jsonb),
        'total', (select pg_catalog.count(*) from chosen),
        'packs', coalesce((
            select pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object(
                'id', k.id, 'name', k.name, 'source', k.source, 'theme', k.theme, 'count', c.n
            ) order by k.name, k.id)
            from (select pack, pg_catalog.count(*) as n from matched group by pack) c
            join public.catalog_packs k on k.id = c.pack
        ), '[]'::jsonb)
    )
$$;

revoke execute on function public.moody_catalog_words(text, text[], text) from public, anon, authenticated;
grant execute on function public.moody_catalog_words(text, text[], text) to service_role;
revoke execute on function public.moody_catalog_search(text, text, text, integer, integer) from public, anon, authenticated;
grant execute on function public.moody_catalog_search(text, text, text, integer, integer) to service_role;

-- The catalog's files: a public bucket, since they are CC0 and a picture of one needs no signed link, which takes
-- only a GLB model or a WebP picture of at most 32 MB, where Storage has those limits. A database without Supabase
-- Storage (the migration's own checks) has no storage schema, and skips this.
do $$
begin
    if exists (select 1 from information_schema.tables where table_schema = 'storage' and table_name = 'buckets') then
        insert into storage.buckets (id, name, public) values ('catalog', 'catalog', true)
        on conflict (id) do update set public = true;
        if exists (
            select 1 from information_schema.columns
            where table_schema = 'storage' and table_name = 'buckets' and column_name = 'allowed_mime_types'
        ) then
            execute $limits$
                update storage.buckets
                set file_size_limit = 33554432, allowed_mime_types = array['model/gltf-binary', 'image/webp']
                where id = 'catalog'
            $limits$;
        end if;
    end if;
end;
$$;
