-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- One observed tool call, scoped to its project. The control plane writes
-- measured facts and verifies user feedback against project events. The
-- observation has no prompt, user message, URL, asset path, or reference tag.

-- Rejoining a media job can fetch and store its result again. Each copy
-- points to the same provenance so an explicit vote still addresses one job.
alter table public.generation_inputs add column media_job_id uuid unique;

create table public.media_outcomes (
    project_id uuid not null references public.projects (id) on delete cascade,
    turn_id uuid not null,
    call_id text not null check (char_length(call_id) between 1 and 200),
    task text not null check (task ~ '^[a-z][a-z0-9_-]{0,63}$'),
    endpoint text not null check (endpoint ~ '^[A-Za-z0-9_][A-Za-z0-9_./-]{0,199}$'),
    reference_mix text not null check (reference_mix in (
        'none', 'audio', 'image', 'video', 'audio,image', 'audio,video', 'image,video', 'audio,image,video'
    )),
    status text not null check (status in ('validated', 'failed', 'unverified')),
    elapsed_seconds double precision not null check (elapsed_seconds >= 0 and elapsed_seconds < 'Infinity'::float8),
    credits double precision check (credits >= 0 and credits < 'Infinity'::float8),
    duration_seconds double precision check (duration_seconds > 0 and duration_seconds < 'Infinity'::float8),
    job_id uuid unique,
    generation_id uuid unique references public.generation_inputs (id) on delete set null,
    feedback text check (feedback in ('approve', 'reject')),
    feedback_event_id bigint check (feedback_event_id > 0),
    created_at timestamptz not null default now(),
    primary key (project_id, turn_id, call_id),
    check ((feedback is null) = (feedback_event_id is null)),
    check (feedback is null or status = 'validated')
);

create index media_outcomes_scope on public.media_outcomes (project_id, task, reference_mix, created_at desc);

alter table public.media_outcomes enable row level security;
revoke all on public.media_outcomes from anon, authenticated;
grant select, insert, update, delete on public.media_outcomes to service_role;
