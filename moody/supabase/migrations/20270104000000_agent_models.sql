-- The models the operator chose in the admin page: the default model of a turn, and the builder's (the
-- `balanced` tier). A role with no row follows the control plane's configuration. Only the control plane
-- reads and writes it.
create table public.agent_models (
  role text primary key check (role in ('default', 'balanced')),
  model text not null check (char_length(model) between 1 and 80),
  updated_at timestamptz not null default now()
);

alter table public.agent_models enable row level security;
revoke all on public.agent_models from anon, authenticated;
grant select, insert, update, delete on public.agent_models to service_role;
