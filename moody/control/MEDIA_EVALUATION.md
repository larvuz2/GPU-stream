<!-- This Source Code Form is subject to the terms of the Mozilla Public
License, v. 2.0. If a copy of the MPL was not distributed with this file,
You can obtain one at https://mozilla.org/MPL/2.0/. -->

# Evaluating media routing

`media_outcomes` records eligible single-result fal calls by project, task,
endpoint, and the set of reference media kinds. A durable queue job contributes
one observation across retries. `validated` means an image thumbnail was decoded
or an audio or video duration was probed. `failed` means a definitive provider
failure. `unverified` includes calls with a kept result or settled charge whose
output could not be validated. Pending, canceled, and ambiguous submissions
without a result or settled charge are outside these outcome counts.

An approval or rejection comes from the owner's explicit vote on a saved take.
The latest vote for a job stands. Saving a file and creative review are separate
from voting. Multi-result batches, local renders, exports, abandonment, identity
retention, and assignment to an experiment cohort need separate measurement.
Endpoint IDs preserve any version in the ID. Provider version changes under the
same ID, reference roles and counts, requested runtime, and resolution are not
independent breakdowns in this table.

## Aggregate outcome query

Run this in a read-only session with authorized operator access. It returns
only aggregate rows and suppresses groups with fewer than five distinct projects
or 20 observations. Keep the reporting window fixed for a comparison and avoid
sharing overlapping narrow cuts that could expose individual results.

```sql
with observed as (
    select task, reference_mix, endpoint, project_id, status, feedback,
           elapsed_seconds, credits, duration_seconds,
           row_number() over (
               partition by project_id, turn_id, task, reference_mix
               order by created_at, call_id
           ) as take_order
    from public.media_outcomes
    where created_at >= now() - interval '30 days'
), totals as (
    select task, reference_mix, endpoint,
           count(*) as observations,
           count(*) filter (where status = 'validated') as validated,
           count(*) filter (where status = 'failed') as failed,
           count(*) filter (where status = 'unverified') as unverified,
           count(feedback) as rated,
           count(*) filter (where feedback = 'approve') as approved,
           count(*) filter (where take_order = 1) as first_recorded,
           count(feedback) filter (where take_order = 1) as first_recorded_rated,
           count(*) filter (where take_order = 1 and feedback = 'approve') as first_recorded_approved,
           percentile_cont(0.5) within group (order by elapsed_seconds)
               filter (where status = 'validated') as median_seconds,
           percentile_disc(0.95) within group (order by elapsed_seconds)
               filter (where status = 'validated') as p95_seconds,
           count(credits) as known_charges,
           sum(credits) as known_credits,
           count(duration_seconds) filter (where feedback = 'approve') as approved_with_duration,
           sum(duration_seconds) filter (where feedback = 'approve') as approved_seconds
    from observed
    group by task, reference_mix, endpoint
    having count(distinct project_id) >= 5 and count(*) >= 20
)
select task, reference_mix, endpoint, observations, validated, failed, unverified,
       rated, approved, approved::numeric / nullif(rated, 0) as approval_rate,
       failed::numeric / nullif(validated + failed, 0) as failure_rate,
       first_recorded, first_recorded_rated, first_recorded_approved,
       first_recorded_approved::numeric / nullif(first_recorded, 0) as first_recorded_approval_share,
       median_seconds, p95_seconds, known_charges, known_credits,
       case when known_charges = observations then
           known_credits / nullif(approved, 0) end as credits_per_approval,
       case when known_charges = observations and approved_with_duration = approved then
           known_credits / nullif(approved_seconds, 0) end as credits_per_approved_second
from totals
order by task, reference_mix, endpoint;
```

The approval rate uses explicit votes. Inspect `rated` and `observations`
together for coverage. The first-recorded fields are an ordering proxy within
a recorded turn, task, and reference mix, across endpoints. A turn can contain
multiple briefs, and results can arrive out of order or after a rejoin. True
first-take acceptance needs a brief ID and deliberate take number.

Latency measures elapsed time through result handling and can include time
between a queue claim and a rejoin. It does not include delivery at the browser.
Credits represent settled customer debits, including a zero-credit perk. A
null charge means the debit is unknown. Ratios require complete charge coverage
and include eligible failed and unverified calls with known charges. Compare
credits per approved second only across comparable timed outputs.

## Evidence and rollout

For eligible image and clip routes without an explicit model pin, ranking uses
the latest 500 observations from the previous 90 days in the same project, task,
and reference mix. Both endpoints need at least five resolved outcomes. Quality
needs five votes per endpoint and an approval-rate gain above 15 percentage
points. Speed needs five validated timings per endpoint, more than 15% lower
median latency, and no increase in p95. Price needs five votes per endpoint,
complete charge evidence, and more than 15% lower credits per approved output
or second. A candidate can add at most 10 percentage points of failure rate
and, where both have enough votes, lose at most 10 points of approval rate. The
curated order stands when evidence is sparse or unavailable. Pins remain binding,
and execution still verifies compatibility, price, consent, and billing limits.

1. Start with no-spend replay. Compare the `media_route` fields on `tool_end`
   events with human-labeled allowed routes for paraphrases and revisions. Check
   pins, reference roles, format constraints, and rejected alternatives. Simulate
   invalid input, moderation, queue throttling, interruption, and partial batch
   completion. Block release on any constraint loss, extra paid call, duplicate
   submit, or duplicate settlement.
2. Before a pilot, choose a stable cohort by project, a baseline, a window,
   and the smallest meaningful improvement. Measure approved outputs per credit
   with vote coverage and median/p95 latency, failure rate, and fidelity as
   guardrails. Collect brief-level acceptance, export, and abandonment separately
   if those are release metrics. Authorize any parallel provider comparisons
   separately with a fixed spend cap.
3. Configure `MOODY_MEDIA_RANKING_PERCENT` on the control workers. The default
   of 0 keeps curated order and logs the comparison in `media_route.ranking`.
   Set a whole percentage from 1 to 100 for a pilot. Assignment hashes the
   project ID, so increasing the percentage retains previously enrolled projects.
   Set it back to 0 and refresh workers to roll back. Keep the outcome history,
   provider job records and credit ledger to reconcile in-flight work.
