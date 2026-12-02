-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- A project links several repositories.
--
-- `github_repos` is the project's linked repositories, each `owner/name`, in
-- order, at most eight and none twice in any letter case. The first is the
-- project's main repository: what a machine clones, and the one
-- `github_branch` names a branch of. `github_repo` stays, always the first of
-- the list or null, for whatever still reads the one column (the linked
-- turn's function, a control plane from before).
--
-- A trigger keeps the two in step for every writer: a row written with a
-- list takes its first entry as `github_repo`, and one where only
-- `github_repo` was written (a control plane from before links or unlinks
-- its one repository that way) takes that repository alone as its list, or
-- none. So the migration is safe to apply while the control plane from before
-- still runs, and each project's existing repository becomes its list here.
--
-- The rule of the first migration holds: only the control plane reaches the
-- table and the functions, with the service role.

alter table public.projects add column if not exists github_repos text[] not null default '{}';

update public.projects set github_repos = array[github_repo] where github_repo is not null and github_repos = '{}';

-- Whether a list of repositories holds no null, no name that is not `owner/name`, and no repository twice in any case
create function public.moody_repos_valid(p_repos text[])
returns boolean
language sql
immutable
set search_path = public
as $$
    select count(repo) = cardinality(p_repos)
        and count(distinct lower(repo)) = count(repo)
        and coalesce(bool_and(repo ~ '^[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}$'), true)
    from unnest(p_repos) as repo;
$$;

alter table public.projects add constraint projects_github_repos_check
    check (cardinality(github_repos) <= 8 and moody_repos_valid(github_repos));

create function public.moody_keep_main_repo()
returns trigger
language plpgsql
set search_path = public
as $$
begin
    if tg_op = 'INSERT' then
        if new.github_repos = '{}' and new.github_repo is not null then
            new.github_repos := array[new.github_repo];
        end if;
    elsif new.github_repos is not distinct from old.github_repos and new.github_repo is distinct from old.github_repo then
        new.github_repos := case when new.github_repo is null then '{}'::text[] else array[new.github_repo] end;
    end if;
    new.github_repo := new.github_repos[1];
    return new;
end;
$$;

create trigger projects_main_repo before insert or update of github_repo, github_repos on public.projects
    for each row execute function public.moody_keep_main_repo();

revoke execute on function public.moody_repos_valid(text[]) from public, anon, authenticated;
grant execute on function public.moody_repos_valid(text[]) to service_role;
revoke execute on function public.moody_keep_main_repo() from public, anon, authenticated;
grant execute on function public.moody_keep_main_repo() to service_role;
