# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Project-scoped model selection from observed media calls and explicit feedback.

One observation describes a real call and contains only operational facts.
Recommendations compare eligible endpoints within a task and reference mix,
falling back to the curated order for a project with sparse evidence. Votes
come from a verified user message about a specific saved result, and an
unrated result contributes only technical, usage, and latency evidence.
"""

from __future__ import annotations

import hashlib
import logging
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from statistics import median
from typing import TYPE_CHECKING, Any
from uuid import UUID

if TYPE_CHECKING:
    from service import Store

log = logging.getLogger(__name__)
TABLE = "media_outcomes"
MIN_SAMPLES = 5
HISTORY_DAYS = 90
HISTORY_ROWS = 500
KINDS = frozenset({"image", "video", "audio"})
GENERATION_TASKS = {"generate_image": "image", "generate_video": "video"}
AUDIO_TASKS = {"speech": "speech", "music": "music", "sound": "sound", "effect": "sound"}
TASK = re.compile(r"[a-z][a-z0-9_-]{0,63}")
ENDPOINT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_./-]{0,199}")
FEEDBACK = re.compile(r"(approve|reject)[ \t]+(@[a-z0-9_-]{1,48})(?:[ \t]+take[ \t]+([1-9][0-9]{0,3}))?", re.ASCII | re.IGNORECASE)


@dataclass(frozen=True)
class Evidence:
    """Measured creative and operational outcomes for one eligible endpoint."""

    endpoint: str
    attempts: int
    validated: int
    rated: int
    approval_rate: float | None
    failure_rate: float | None
    median_seconds: float | None
    p95_seconds: float | None
    credits_per_accepted_unit: float | None


@dataclass(frozen=True)
class Recommendation:
    """A selected endpoint and the project-local evidence for the eligible choices."""

    endpoint: str | None
    reason: str
    evidence: tuple[Evidence, ...] = ()


@dataclass(frozen=True)
class Attempt:
    """The routing facts captured at the provider boundary, after request inputs are validated."""

    task: str
    endpoint: str
    reference_mix: tuple[str, ...]


def attempt(tool: str, given: dict[str, Any], record: dict[str, Any]) -> Attempt | None:
    """Read only the task, endpoint, and reference kinds from the run's redacted metadata."""
    if given.get("count", 1) != 1:
        return None
    task = GENERATION_TASKS.get(tool)
    if tool == "generate_audio":
        task = AUDIO_TASKS.get(str(given.get("kind")))
    if tool == "media_edit":
        task = given.get("operation")
    endpoint = record.get("endpoint")
    if not isinstance(task, str) or not TASK.fullmatch(task) or not isinstance(endpoint, str) or not ENDPOINT.fullmatch(endpoint):
        return None
    kinds = [reference.get("kind") for reference in record.get("references", [])]
    if any(kind not in KINDS for kind in kinds):
        return None
    return Attempt(task, endpoint, tuple(sorted(set(kinds))))


def reference_key(kinds: Sequence[str]) -> str:
    """Encode the known media kinds carried to a provider as a bounded database key."""
    unique = set(kinds)
    if not unique <= KINDS:
        raise ValueError("Unknown media reference kind")
    return ",".join(sorted(unique)) or "none"


def number(value: object, *, positive: bool = False) -> float | None:
    """Read a finite, nonnegative measured value, excluding boolean switches."""
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        return None
    if math.isfinite(value) and (value > 0 if positive else value >= 0):
        return float(value)
    return None


def settled_credits(store: Store, project_id: str, reference: str) -> float | None:
    """Read the original settled debit when a replay returns no new charge."""
    scope = {"project_id": f"eq.{project_id}", "reference": f"eq.{reference}", "limit": "1"}
    try:
        perks = store.rows("perk_usage", **scope, select="id")
        debits = store.rows("credit_ledger", **scope, select="delta")
        if debits:
            return number(-debits[0]["delta"])
        if perks:
            return 0.0
    except Exception:
        log.warning("The original media charge could not be read", exc_info=True)
    return None


def observe(
    store: Store, project_id: str, turn_id: str, call_id: str, route: Attempt, *,
    status: str, elapsed_seconds: float, credits: float | None = None,
    generation_id: str | None = None, duration_seconds: float | None = None, job_id: str | None = None,
) -> None:
    """Deduplicate a provider job and fill in output evidence if an unverified result becomes available."""
    from service import Taken

    if status not in {"validated", "failed", "unverified"} or number(elapsed_seconds) is None:
        raise ValueError("Invalid media outcome")
    values = {
        "status": status, "elapsed_seconds": elapsed_seconds, "credits": number(credits),
        "generation_id": generation_id, "duration_seconds": number(duration_seconds, positive=True),
    }
    try:
        store.insert(TABLE, {
            "project_id": project_id, "turn_id": turn_id, "call_id": call_id, "job_id": job_id,
            "task": route.task, "reference_mix": reference_key(route.reference_mix), "endpoint": route.endpoint, **values,
        })
    except Taken:
        if not job_id:
            return
        scope = {"project_id": f"eq.{project_id}", "job_id": f"eq.{job_id}"}
        if status == "validated":
            validated = {key: value for key, value in values.items() if key != "credits"}
            store.update(TABLE, validated, **scope, status="eq.unverified")
        if values["credits"] is not None:
            store.update(TABLE, {"credits": values["credits"]}, **scope, credits="is.null")


def finish_call(
    store: Store, project_id: str, turn_id: str, call_id: str, route: Attempt, *,
    ok: bool, terminal_failure: bool, elapsed_seconds: float, charge: dict[str, Any] | None,
    generation_id: str | None, media: list[dict[str, Any]], duration_seconds: float | None,
    jobs: Sequence[dict[str, Any]] = (),
) -> None:
    """Measure a single result after delivery using the existing decode or probe evidence.

    Missing local evidence leaves a result unverified. Only a definitive
    provider failure enters the technical failure rate. A tool's charge is
    the settled customer credit figure, including a zero-credit perk.
    """
    if len(jobs) > 1 or len(media) > 1:
        return
    job = jobs[0] if jobs else {}
    credits = number((charge or {}).get("credits"))
    if credits is None and job.get("reference") and job.get("state") in ("result", "delivered"):
        credits = settled_credits(store, project_id, job["reference"])
    if not media and not terminal_failure and credits is None:
        return
    if job.get("created_at"):
        started = datetime.fromisoformat(job["created_at"])
        elapsed_seconds = max(elapsed_seconds, (datetime.now(timezone.utc) - started).total_seconds())
    item = media[0] if media else {}
    same_run = generation_id is not None and item.get("made_with") == generation_id
    kind = item.get("kind")
    duration = number(duration_seconds, positive=True) if kind in ("video", "audio") else None
    validated = ok and same_run and (
        bool(item.get("thumb")) if kind == "image" else duration is not None
    )
    status = "validated" if validated else "failed" if terminal_failure else "unverified"
    observe(
        store, project_id, turn_id, call_id, route, status=status, elapsed_seconds=elapsed_seconds,
        credits=credits, generation_id=generation_id if validated else None,
        duration_seconds=duration if validated else None, job_id=job.get("id"),
    )


def evidence_for(endpoint: str, rows: list[dict[str, Any]]) -> Evidence:
    """Aggregate ratings, technical reliability, latency, and amortized settled cost."""
    validated = [row for row in rows if row.get("status") == "validated"]
    rated = [row for row in validated if row.get("feedback") in ("approve", "reject")]
    approved = [row for row in rated if row["feedback"] == "approve"]
    failed = sum(row.get("status") == "failed" for row in rows)
    resolved = len(validated) + failed
    times = sorted(value for row in validated if (value := number(row.get("elapsed_seconds"))) is not None)
    amounts = [number(row.get("credits")) for row in rows]
    seconds = [number(row.get("duration_seconds"), positive=True) for row in approved]
    units = sum(value or 0 for value in seconds) if any(value is not None for value in seconds) else len(approved)
    complete_cost = all(value is not None for value in amounts) and (not any(seconds) or all(seconds))
    return Evidence(
        endpoint=endpoint, attempts=resolved, validated=len(validated), rated=len(rated),
        approval_rate=len(approved) / len(rated) if rated else None,
        failure_rate=failed / resolved if resolved else None,
        median_seconds=median(times) if times else None, p95_seconds=times[math.ceil(0.95 * len(times)) - 1] if times else None,
        credits_per_accepted_unit=sum(value or 0 for value in amounts) / units if complete_cost and units else None,
    )


def improvement(incumbent: Evidence, candidate: Evidence, preference: str) -> bool:
    """Promote a measured improvement once both choices have comparable evidence."""
    if min(incumbent.attempts, candidate.attempts) < MIN_SAMPLES:
        return False
    before_fail, after_fail = incumbent.failure_rate, candidate.failure_rate
    if before_fail is None or after_fail is None or after_fail > before_fail + 0.1:
        return False
    before_approve, after_approve = incumbent.approval_rate, candidate.approval_rate
    rated = min(incumbent.rated, candidate.rated) >= MIN_SAMPLES and before_approve is not None and after_approve is not None
    if rated and before_approve is not None and after_approve is not None and after_approve + 0.1 < before_approve:
        return False
    if preference == "speed":
        before, after = incumbent.median_seconds, candidate.median_seconds
        return (min(incumbent.validated, candidate.validated) >= MIN_SAMPLES
                and before is not None and after is not None and after < before * 0.85
                and incumbent.p95_seconds is not None and candidate.p95_seconds is not None
                and candidate.p95_seconds <= incumbent.p95_seconds)
    if preference == "price":
        before, after = incumbent.credits_per_accepted_unit, candidate.credits_per_accepted_unit
        return rated and before is not None and after is not None and after < before * 0.85
    return bool(rated and before_approve is not None and after_approve is not None and after_approve > before_approve + 0.15)


def use_measured_order(project_id: str, percent: int) -> bool:
    """Keep a project in the same cohort across workers and expand the pilot monotonically."""
    digest = hashlib.sha256(f"media-order-v1:{project_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % 100 < percent


def recommend(
    store: Store, project_id: str, task: str, candidates: Sequence[str], *, reference_mix: Sequence[str],
    preference: str | None = None, pinned: str | None = None,
) -> Recommendation:
    """Rank already-eligible endpoints supplied in curated order, honoring an explicit pin first.

    A pin outside the eligible set returns no selection. The default requires
    comparable user ratings. An explicit speed or price preference can advance
    a choice on its corresponding measurements. An unavailable store leaves
    the curated choice usable, including during database rollout.
    """
    if pinned is not None:
        return Recommendation(pinned, "explicit_pin") if pinned in candidates else Recommendation(None, "pin_unavailable")
    if not candidates:
        return Recommendation(None, "no_eligible_candidates")
    if len(candidates) == 1 or not TASK.fullmatch(task) or any(not ENDPOINT.fullmatch(endpoint) for endpoint in candidates):
        return Recommendation(candidates[0], "curated_default")
    since = datetime.now(timezone.utc) - timedelta(days=HISTORY_DAYS)
    endpoint_filter = ",".join(f'"{endpoint}"' for endpoint in candidates)
    try:
        rows = store.rows(
            TABLE, project_id=f"eq.{project_id}", task=f"eq.{task}", reference_mix=f"eq.{reference_key(reference_mix)}",
            endpoint=f"in.({endpoint_filter})",
            created_at=f"gte.{since.isoformat()}", order="created_at.desc", limit=str(HISTORY_ROWS),
            select="endpoint,status,elapsed_seconds,credits,duration_seconds,feedback",
        )
    except Exception:
        log.warning("Media outcome evidence could not be read", exc_info=True)
        return Recommendation(candidates[0], "curated_default")
    measured: dict[str, list[dict[str, Any]]] = {endpoint: [] for endpoint in candidates}
    for row in rows:
        if row.get("endpoint") in measured:
            measured[row["endpoint"]].append(row)
    evidence = tuple(evidence_for(endpoint, measured[endpoint]) for endpoint in measured)
    chosen = evidence[0]
    priority = preference or "quality"
    for candidate in evidence[1:]:
        if improvement(chosen, candidate, priority):
            chosen = candidate
    reason = f"measured_{priority}" if chosen.endpoint != candidates[0] else "curated_default"
    return Recommendation(chosen.endpoint, reason, evidence)


def feedback(
    store: Store, project_id: str, turn_id: str, tag: str, item: int, decision: str, asset: dict[str, Any],
) -> None:
    """Record a verified command from the user for one already-saved, observed result.

    The library entry must still have the same version ordering as when the
    user sent the command. The event ID makes repeat calls idempotent and
    prevents an older command from overwriting a newer decision.
    """
    from service import Refused

    scope = {"project_id": f"eq.{project_id}", "kind": "eq.user_message"}
    messages = store.rows("project_events", **scope, turn_id=f"eq.{turn_id}", order="id.asc", limit="1")
    message = messages[0] if messages else {}
    # A deferred message's original event supplies the time the person saw the library.
    originals = message.get("data", {}).get("messages")
    if isinstance(originals, list) and len(originals) == 1 and type(originals[0]) is int:
        rows = store.rows("project_events", **scope, id=f"eq.{originals[0]}", limit="1")
        message = rows[0] if rows and rows[0].get("data", {}).get("queued") is True else {}
    match = FEEDBACK.fullmatch(str(message.get("data", {}).get("text") or "").strip())
    if not match or message.get("data", {}).get("linked") or message.get("data", {}).get("scheduled") or (match[1].lower(), match[2].lower(), int(match[3] or 1)) != (decision, tag, item):
        raise Refused(400, "The current message needs an explicit media vote, such as approve @take or reject @take take 2.")
    media = asset.get("media", [])
    if asset.get("project_id") != project_id or type(item) is not int or not 1 <= item <= len(media):
        raise Refused(404, "That take is missing from the library entry.")
    try:
        message_time = datetime.fromisoformat(message["created_at"])
        asset_time = datetime.fromisoformat(asset["updated_at"])
        generation_id = str(UUID(media[item - 1]["made_with"]))
    except (AttributeError, KeyError, TypeError, ValueError):
        raise Refused(409, "That take has no measured generation to rate.") from None
    if asset_time > message_time:
        raise Refused(409, "That entry changed after your message. Check the take and send your vote again.")
    event_id = message["id"]
    selected = {
        "project_id": f"eq.{project_id}", "generation_id": f"eq.{generation_id}", "status": "eq.validated",
        "created_at": f"lte.{message_time.isoformat()}",
    }
    updated = store.update(
        TABLE, {"feedback": decision, "feedback_event_id": event_id}, **selected,
        **{"or": f"(feedback_event_id.is.null,feedback_event_id.lte.{event_id})"},
    )
    if not updated:
        raise Refused(409, "That take has no measured generation to rate, or a newer vote is already recorded.")
