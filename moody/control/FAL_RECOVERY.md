<!-- This Source Code Form is subject to the terms of the Mozilla Public
License, v. 2.0. If a copy of the MPL was not distributed with this file,
You can obtain one at https://mozilla.org/MPL/2.0/. -->

# Recovering a fal queue request

Apply `20261227000000_fal_jobs.sql` before deploying workers that use the
durable queue. The control plane can show outstanding work for the current
project with `media_route(intent="resume")`.

## Inspect a project

Run this in `psql` on an authorized operator connection. Set `project_id`
to the affected project's UUID. The query omits provider addresses, request
IDs, and billing references. `recorded_settlement` describes Moody's ledger
or perk usage. Confirm fal's charges with fal.

```sql
begin read only;
with members as (
    select id, member, state, created_at, retry_at,
           coalesce(owner is not null and lease_until > statement_timestamp(), false) as lease_active,
           handle is not null as has_handle,
           case when count(*) over (partition by reference) > 1
                then reference || ':fal-take:' || member
                else reference end as settlement_reference
    from public.fal_jobs
    where project_id = :'project_id'::uuid
)
select id, member + 1 as position, state, created_at, retry_at, lease_active, has_handle,
       exists (select 1 from public.credit_ledger where reference = settlement_reference)
       or exists (select 1 from public.perk_usage where reference = settlement_reference) as recorded_settlement
from members
order by created_at desc, member, id
limit 50;
rollback;
```

- For `acknowledged` or `result`, restore provider access if required and
  repeat the tool with the same settings, references, destination, and take
  count. Moody reuses fal's request and settles under the original billing
  reference. For `canceling`, check the outcome of the original cancellation
  with fal. For `ready`, honor `retry_at` when set.
- For `sending` with an active worker, allow the acknowledgement to arrive.
  A call that finds a member under another worker's active lease waits for it
  by itself, then reads the same request or reports the delivery.
  For an orphaned `sending` row or an `uncertain` row, reconcile it with fal
  before allowing another submit. An expired lease, a missing handle, and a
  missing Moody settlement record provide no evidence that fal rejected it.

## Reconcile a submission without its acknowledgement

Check the deployment's fal request history or ask fal support to reconcile
the model and time window on the correct fal account. Record the provider's
evidence in the incident. Keep signed addresses and credentials out of the
project chat and incident notes. If the person stopped the original turn,
resolve its cancellation with fal before replaying it.

- If fal identifies the exact accepted request, an authorized operator can
  restore its verified handle on the original member. Use
  `QueueHandle.read` to validate `request_id`, `status_url`,
  `response_url`, and `cancel_url` before storing them.
- If fal confirms the submission was never accepted, an authorized
  operator can release only that member for a fresh submission by setting
  it to `ready`.

Before either repair, confirm that the original worker has exited. In a
transaction, lock the member and recheck its project, ID, `sending` or
`uncertain` state, and absent handle. For a verified handle, set
`acknowledged` and store it. Clear the ownership, lease, retry time, and
failure fields when applying either repair. Keep the member, group,
fingerprint, and billing reference. The normal tool replay then handles
the result and settlement. When fal cannot establish the outcome, leave
the member in recovery and keep further submissions blocked.
