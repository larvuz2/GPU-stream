-- What the operator sets of the agent on the admin page (`moody/control/controls.py`): one document a row, holding only
-- what differs from the values the deployment ships with. The newest row is the one in use, and rows are only ever added,
-- so every earlier setting can be read and put back. Only the control plane reads and writes it.
create table public.agent_controls (
  id bigint generated always as identity primary key,
  controls jsonb not null check (jsonb_typeof(controls) = 'object' and pg_column_size(controls) <= 262144),
  note text not null default '' check (char_length(note) <= 200),
  created_at timestamptz not null default now()
);

alter table public.agent_controls enable row level security;
revoke all on public.agent_controls from anon, authenticated, service_role;
grant select, insert on public.agent_controls to service_role;
