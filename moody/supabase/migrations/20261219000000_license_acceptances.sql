-- This Source Code Form is subject to the terms of the Mozilla Public
-- License, v. 2.0. If a copy of the MPL was not distributed with this
-- file, You can obtain one at https://mozilla.org/MPL/2.0/.

-- Every time a person agreed to a license Moody asks them to accept, with its
-- version and when (STUDIO.md, Rules; moody/UNREAL.md).
--
-- The one license is Epic's for Unreal Engine (`unreal`): Moody hosts the
-- editor for others, which Epic's license allows on conditions: a person uses
-- the hosted engine under Moody's own Terms and agrees to Epic's license before
-- a game with its engine code leaves Moody, and its Section 25 asks for records. A version is
-- the date of Epic's text; a new one is agreed to again. The control plane
-- names the current version (`UNREAL_LICENSE_VERSION` in
-- `moody/control/service.py`) and records an acceptance only at the person's
-- own request, for the version their page showed (`Sessions.accept_unreal_license`).
--
-- The rows are a record: one per account, license, and version, the first
-- acceptance standing when the person agrees again. The control plane inserts
-- them and never changes or removes them, and the roles a request reaches the
-- database with may not either: update and delete are revoked from every one,
-- the service role's included. The rows go only with their account, by the
-- cascade from its profile, which runs as the table's owner.
--
-- The rule of the first migration holds: row-level security is on with no
-- policy, so a browser's keys reach no row, and an account's own acceptances
-- are read by the control plane for that account alone (`GET /v1/me`).

create table public.license_acceptances (
    id bigint generated always as identity primary key,
    user_id uuid not null references public.profiles (id) on delete cascade,
    license text not null check (license in ('unreal')),
    -- The date Epic's text carries, which names its version
    version text not null check (version ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'),
    accepted_at timestamptz not null default now(),
    unique (user_id, license, version)
);

alter table public.license_acceptances enable row level security;

revoke update, delete, truncate on table public.license_acceptances from public, anon, authenticated, service_role;
