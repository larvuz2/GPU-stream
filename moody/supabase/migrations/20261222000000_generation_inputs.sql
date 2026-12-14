-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- What was sent to fal for each generated file (STUDIO.md, "Made with"): one
-- row per run of a model on fal, written by the control plane as the run
-- answers (`made_with.record`), which the files it made point at by the row's
-- id (`made_with` on their media items). `record` names every reference by
-- its library entry and path in the bucket, or by a machine file's name and
-- picture, and never by a link: no signed address, token, or key is in it,
-- and its links are signed when the owner reads it. `turn_id` and `call_id`
-- are the turn and the agent's call that ran it. A row goes with its project.
-- Only the control plane reaches the table, as the first migration's rule
-- says: row-level security is on with no policy, so no browser's key reads a
-- prompt, and the route that answers a record answers its project's owner.

create table public.generation_inputs (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    turn_id uuid,
    call_id text not null check (char_length(call_id) between 1 and 200),
    record jsonb not null check (jsonb_typeof(record) = 'object' and pg_column_size(record) <= 32768),
    created_at timestamptz not null default now()
);

create index generation_inputs_project on public.generation_inputs (project_id, created_at);

alter table public.generation_inputs enable row level security;
