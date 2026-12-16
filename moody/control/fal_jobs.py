# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Durable ownership of fal queue jobs and their billing references.

The database claims a group before any member sends its POST. A worker
can reclaim work that never reached the send boundary or poll a saved
handle after an interruption. A member with an ambiguous POST outcome
stays recorded for reconciliation. A replay uses the original billing
reference even if the model issues a new tool call ID.
"""

from __future__ import annotations

import hashlib
import json
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

from fal_queue import GenerationStopped, QueueError, QueueHandle
from generation import Fal

TABLE = "fal_jobs"
LEASE_SECONDS = 90
LEASE_REFRESH_SECONDS = 20


class JobStore(Protocol):
    """The operations used of the control plane's service-role database client."""

    def rpc(self, function: str, **arguments: Any) -> Any: ...

    def update(self, table: str, changes: dict[str, Any], **query: str) -> list[dict[str, Any]]: ...


def fingerprint(
    endpoint: str, arguments: dict[str, Any], tool: str, part: str | None, count: int,
    signed: dict[str, dict[str, Any]], target: Any,
) -> str:
    """Hash the final input in role order with owned references identified by their immutable media versions."""
    def stable(value: Any) -> Any:
        if isinstance(value, dict):
            return {key: stable(one) for key, one in value.items()}
        if isinstance(value, list):
            return [stable(one) for one in value]
        if isinstance(value, str) and (reference := signed.get(value)):
            if reference.get("path") and reference.get("source") == "library":
                return {"library_path": reference["path"]}
            if reference.get("digest") and reference.get("source") == "machine":
                return {"file_digest": reference["digest"]}
        return value

    encoded = json.dumps(
        [1, tool, part, target, endpoint, count, stable(arguments)], sort_keys=True, separators=(",", ":"), allow_nan=False,
    )
    return hashlib.sha256(encoded.encode()).hexdigest()


def unavailable(state: str = "unknown") -> QueueError:
    """Report a failed durable queue operation without exposing a database request or provider handle."""
    return QueueError(
        "job_store_unavailable", state, "resume_existing",
        "Moody could not confirm the saved queue state. Retry with the same settings to check the original request.",
    )


def lease_until(seconds: float = LEASE_SECONDS) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()


@dataclass(repr=False)
class Job:
    """A claimed member, with writes fenced by the UUID of the current worker."""

    store: JobStore
    row: dict[str, Any]
    owner: str

    @property
    def state(self) -> str:
        return self.row["state"]

    @property
    def owned(self) -> bool:
        return self.row.get("owner") == self.owner

    @property
    def reference(self) -> str:
        return self.row["reference"]

    def changed(self, **values: Any) -> None:
        """Advance an owned member and distinguish a lost database response from a safe pre-submit refusal."""
        for attempt in range(2):
            try:
                rows = self.store.update(TABLE, values, id=f"eq.{self.row['id']}", owner=f"eq.{self.owner}")
                break
            except Exception:
                if attempt:
                    raise unavailable("uncertain" if self.state == "sending" else self.state) from None
        if not rows:
            raise unavailable(self.state)
        self.row = rows[0]

    def finish(self, delivered: bool) -> None:
        """Release ownership for recovery, or mark a result that the tool logged as delivered."""
        if self.owned:
            values = {"state": "delivered"} if delivered and self.state == "result" else {}
            self.changed(owner=None, lease_until=None, **values)

    def error(self) -> QueueError:
        """Explain why a member cannot be run without exposing a private provider identifier."""
        if self.state == "failed":
            failure = self.row["failure"]
            return QueueError(failure["category"], failure["job_state"], failure["next_action"],
                              failure["message"], failure.get("http_status"), failure.get("retry_after_seconds", 0.0))
        if self.state in ("sending", "uncertain"):
            return QueueError(
                "submit_uncertain", "uncertain", "reconcile_with_provider",
                "The previous fal submission may already be running. Reconcile it before submitting another.",
            )
        if self.state == "delivered":
            return QueueError("already_delivered", "delivered", "use_existing_output",
                              "This take was already delivered. Use the existing output.")
        return QueueError(
            "already_running", self.state, "resume_existing",
            "A worker already owns this fal request. Wait for it or resume with the same settings.",
        )

    def attempted(self, error: QueueError) -> None:
        """Keep terminal or ambiguous outcomes so a replay can make the same recovery decision."""
        if self.state == "sending" or error.state == "failed":
            if self.state == "sending" and error.status in (401, 402, 403, 429):
                retry_at = lease_until(error.retry_seconds) if error.retry_seconds else None
                self.changed(state="ready", retry_at=retry_at)
            else:
                state = "uncertain" if error.state == "uncertain" else "failed"
                self.changed(state=state, failure={**error.recovery, "message": str(error)})

    def run(
        self, fal: Fal, endpoint: str, arguments: dict[str, Any], alive: Callable[[], bool], seconds: float,
    ) -> tuple[dict[str, Any], float | None]:
        """Submit once or resume the same provider request, renewing ownership while reading it."""
        if not self.owned or self.state not in ("ready", "acknowledged", "canceling", "result"):
            raise self.error()
        began = time.monotonic()
        if self.state == "ready":
            if not alive():
                self.attempted(QueueError("canceled", "failed", "review_failure", "The take was stopped before submission."))
                raise GenerationStopped()
            if seconds <= 0:
                raise QueueError("wait_expired", "ready", "resume_existing", "There is no time left to submit the take in this turn.")
            if retry_at := self.row.get("retry_at"):
                retry_seconds = (datetime.fromisoformat(retry_at) - datetime.now(timezone.utc)).total_seconds()
                if retry_seconds > 0:
                    raise QueueError("rate_limited", "ready", "wait_for_capacity",
                                     "fal rate-limited submission. Wait before trying again.", 429, retry_seconds)
            self.changed(state="sending", retry_at=None)
            try:
                handle = fal.submit(endpoint, arguments)
            except QueueError as error:
                self.attempted(error)
                raise
            self.changed(state="acknowledged", handle=handle.stored(), lease_until=lease_until())
        else:
            handle = QueueHandle.read(self.row["handle"])

        renew = time.monotonic() + LEASE_REFRESH_SECONDS

        def running() -> bool:
            nonlocal renew
            if not alive():
                if self.state != "canceling":
                    self.changed(state="canceling")
                return False
            if time.monotonic() >= renew:
                self.changed(lease_until=lease_until())
                renew = time.monotonic() + LEASE_REFRESH_SECONDS
            return True

        try:
            output = fal.resume(handle, running, max(0.0, seconds - (time.monotonic() - began)))
        except QueueError as error:
            self.attempted(error)
            raise
        self.changed(state="result", lease_until=lease_until(600))
        return output


def claim(
    store: JobStore, project_id: str, turn_id: str, reference: str, key: str, count: int,
) -> list[Job]:
    """Atomically claim a group before submitting any missing members."""
    owner = str(uuid.uuid4())
    try:
        rows = store.rpc(
            "moody_claim_fal_jobs", p_project=project_id, p_turn=turn_id, p_reference=reference,
            p_fingerprint=key, p_count=count, p_owner=owner,
        )
    except Exception:
        raise unavailable() from None
    if not rows or len(rows) != count:
        raise unavailable()
    return [Job(store, row, owner) for row in rows]
