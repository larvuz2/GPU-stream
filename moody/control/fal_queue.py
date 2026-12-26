# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""fal's queue protocol and recovery decisions for acknowledged and ambiguous requests.

A submission is sent once. A read or result-fetch failure can be retried
against its existing request. A local deadline ends the wait, and only an
explicit stop asks the queue to cancel. Provider URLs and response bodies
stay out of the recovery messages exposed to the model and the project log.

A refusal of the deployment's own fal account is the operator's to settle.
fal locks an account whose balance is spent and answers 403, the status of
a bad key too, so the two are told apart by the lock its answer names
(`account_locked`). The person is told that the pause is Moody's and not
about their credits (`ACCOUNT_REFUSED`), and either refusal is an ERROR in
the operator's log.
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Callable
from urllib.parse import urlsplit

import httpx

log = logging.getLogger(__name__)
QUEUE_URL = "https://queue.fal.run"
POLL_SECONDS = 3.0
QUEUE_HTTP_SECONDS = 30.0
MAX_BACKOFF_SECONDS = 15.0
QUEUE_ID = re.compile(r"[a-zA-Z0-9_-]{1,200}\Z")
# What the person and the model read when fal refuses the deployment's own account
ACCOUNT_REFUSED = (
    "Moody's own account with the service that makes this is paused until Moody's team restores it. "
    "This has nothing to do with the credits in Moody, and this request was not charged. "
    "Other models on that service are paused too, so try again later with the same settings."
)


class GenerationStopped(Exception):
    """The person stopped the turn and cancellation was requested for its provider job."""

    def __init__(self, *args: str, cancel_accepted: bool | None = None) -> None:
        self.cancel_accepted = cancel_accepted
        super().__init__(*args or ("The person stopped the request.",))


class QueueError(RuntimeError):
    """An actionable queue failure with no provider URL, key, or raw response in its message."""

    def __init__(
        self, category: str, state: str, action: str, message: str, status: int | None = None,
        retry_seconds: float = 0.0,
    ) -> None:
        self.category = category
        self.state = state
        self.action = action
        self.status = status
        self.retry_seconds = retry_seconds
        # The provider's own account of refused inputs or a failed request, never part of the message here
        self.detail: Any = None
        super().__init__(message)

    @property
    def recovery(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "job_state": self.state,
            "next_action": self.action,
            **({"http_status": self.status} if self.status else {}),
            **({"retry_after_seconds": self.retry_seconds} if self.retry_seconds else {}),
        }

    @property
    def can_fallback(self) -> bool:
        return self.state == "failed" and self.category == "provider_failure"


@dataclass(frozen=True, repr=False)
class QueueHandle:
    """The private addresses for one fal request, validated before any key is sent to them."""

    request_id: str
    status_url: str
    response_url: str
    cancel_url: str

    @classmethod
    def read(cls, body: Any) -> QueueHandle:
        """Read fal's acknowledgement or its stored representation and validate each address."""
        if not isinstance(body, dict):
            raise bad_acknowledgement()
        request_id = body.get("request_id")
        if not isinstance(request_id, str) or not QUEUE_ID.fullmatch(request_id):
            raise bad_acknowledgement()
        urls, bases = [], set()
        for field, suffix in (("status_url", "/status"), ("response_url", ""), ("cancel_url", "/cancel")):
            given = body.get(field)
            try:
                parts = urlsplit(given) if isinstance(given, str) else None
                valid = (
                    parts is not None and parts.scheme == "https" and parts.hostname == "queue.fal.run"
                    and parts.port in (None, 443) and parts.username is None and parts.password is None
                    and not parts.fragment and parts.path.endswith(f"/requests/{request_id}{suffix}")
                    and not any(part in (".", "..") for part in parts.path.split("/"))
                )
            except ValueError:
                valid = False
            if not valid:
                raise bad_acknowledgement()
            urls.append(given)
            bases.add(parts.path.removesuffix(suffix) if suffix else parts.path)
        if len(bases) != 1:
            raise bad_acknowledgement()
        return cls(request_id, *urls)

    def stored(self) -> dict[str, str]:
        return asdict(self)


def bad_acknowledgement() -> QueueError:
    return QueueError(
        "submit_uncertain", "uncertain", "reconcile_with_provider",
        "fal gave an incomplete acknowledgement or an address that is not fal's queue. "
        "The request may have been accepted. Reconcile it before submitting another.",
    )


def response_object(response: httpx.Response) -> dict[str, Any] | None:
    try:
        body = response.json()
    except ValueError:
        return None
    return body if isinstance(body, dict) else None


def transient(status: int) -> bool:
    return status in (408, 425, 429) or status >= 500


def retry_after(response: httpx.Response) -> float:
    """Read Retry-After as seconds or an HTTP date, with zero for an unusable hint."""
    hint = response.headers.get("retry-after", "")
    try:
        if re.fullmatch(r"[0-9]{1,9}", hint):
            return float(hint)
        when = parsedate_to_datetime(hint)
        return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return 0.0


def account_locked(status: int, detail: Any) -> bool:
    """Whether fal refused the deployment's account for its money or by a lock, rather than its key or its access to a model."""
    return status == 402 or (status == 403 and isinstance(detail, str) and "user is locked" in detail.lower())


def rejected(status: int, body: dict[str, Any] | None, stage: str) -> QueueError:
    """Classify a provider response without relaying its text or any private addresses."""
    body = body or {}
    detail = body.get("detail")
    codes = [body.get("type"), body.get("error_type"), body.get("error"), *(detail if isinstance(detail, list) else [detail])]
    types = " ".join(
        str(code.get("type") or code.get("code") or "") if isinstance(code, dict) else code
        for code in codes if isinstance(code, (dict, str))
    ).lower()
    state = "rejected" if stage == "submit" else "acknowledged"
    if account_locked(status, detail):
        log.error("fal refused Moody's account at %s (HTTP %d): check its balance and any lock in fal's billing dashboard", stage, status)
        return QueueError("billing", state, "restore_billing", ACCOUNT_REFUSED, status)
    if status in (401, 403):
        log.error("fal denied Moody's key at %s (HTTP %d): check FAL_KEY and its access to the model", stage, status)
        message = "fal denied access to the queue. Restore provider access."
        if stage != "submit":
            message += " Resume the existing request with the same settings."
        return QueueError("authorization", state, "restore_access", message, status)
    if any(word in types for word in ("moderation", "content_policy", "content policy", "nsfw", "safety")):
        return QueueError("moderation", "failed", "revise_content", "fal refused the content under its moderation rules.", status)
    if stage != "status" and status in (400, 422):
        refused = QueueError("input", "rejected" if stage == "submit" else "failed", "revise_input",
                             "fal refused these inputs. Review the endpoint's current schema before changing the request.", status)
        refused.detail = detail
        return refused
    if stage == "submit" and status == 429:
        return QueueError("rate_limited", "rejected", "wait_for_capacity", "fal rate-limited submission. Wait before trying again.", status)
    if stage == "submit" and (transient(status) or status in (0, 409) or status < 400):
        return QueueError("submit_uncertain", "uncertain", "reconcile_with_provider",
                          "fal may have accepted the submission. Reconcile it before submitting another.", status)
    if stage == "submit":
        return QueueError("endpoint_unavailable", state, "check_endpoint", "fal did not accept this endpoint's submission.", status)
    if stage == "terminal":
        category = "canceled" if "cancel" in types else "provider_failure"
        message = "fal reported that the request was canceled." if category == "canceled" else "fal reported that the request failed."
        failed = QueueError(category, "failed", "review_failure", message)
        failed.detail = detail or (body.get("error") if isinstance(body.get("error"), (str, list, dict)) else None)
        return failed
    category = "rate_limited" if status == 429 else "queue_unavailable"
    return QueueError(
        category, state, "resume_existing",
        "fal's queue is temporarily unavailable. Resume the existing request with the same settings.",
        status,
    )


def submit(http: httpx.Client, model: str, arguments: dict[str, Any]) -> QueueHandle:
    """Send a POST once. A lost response cannot establish whether the provider accepted it."""
    try:
        response = http.post(f"{QUEUE_URL}/{model}", json=arguments, timeout=QUEUE_HTTP_SECONDS, follow_redirects=False)
    except httpx.RequestError:
        raise rejected(0, None, "submit") from None
    body = response_object(response)
    if not response.is_success:
        error = rejected(response.status_code, body, "submit")
        if response.status_code == 429:
            error.retry_seconds = max(POLL_SECONDS, retry_after(response))
        # A provider diagnostic may echo the credential. Preserve only the redacted marker.
        detail = (body or {}).get("detail")
        key = http.headers.get("authorization", "")
        if key and isinstance(detail, str) and key in detail:
            error.args = (f"{error} (Key [key])",)
        raise error
    return QueueHandle.read(body)


def wait(
    http: httpx.Client,
    handle: QueueHandle,
    alive: Callable[[], bool],
    limit_seconds: float,
    sleep: Callable[[float], None],
    billed_units: Callable[[str | None], float | None],
    billed_header: str,
) -> tuple[dict[str, Any], float | None]:
    """Poll status then fetch the result with bounded retry, keeping the handle on wait failures."""
    deadline = time.monotonic() + max(0.0, limit_seconds)
    stage, url, attempts = "status", handle.status_url, 0
    while True:
        if not alive():
            try:
                canceled = http.put(handle.cancel_url, timeout=QUEUE_HTTP_SECONDS, follow_redirects=False).is_success
            except httpx.RequestError:
                canceled = False
            raise GenerationStopped(cancel_accepted=canceled)
        response = None
        try:
            response = http.get(
                url, timeout=max(0.1, min(QUEUE_HTTP_SECONDS, deadline - time.monotonic())), follow_redirects=False,
            )
        except httpx.RequestError:
            pass
        status = response.status_code if response is not None else 0
        body = response_object(response) if response is not None else None
        if response is not None and not response.is_success and not transient(status):
            raise rejected(status, body, stage)
        problem = None
        if response is None or transient(status) or body is None:
            problem = rejected(status, body, stage)
        elif stage == "result":
            return body, billed_units(response.headers.get(billed_header))
        elif body.get("status") == "COMPLETED":
            if body.get("error") or body.get("error_type"):
                raise rejected(0, body, "terminal")
            stage, url, attempts = "result", handle.response_url, 0
            continue
        elif body.get("status") in ("FAILED", "CANCELED", "CANCELLED"):
            raise rejected(0, {**body, "type": body["status"]}, "terminal")
        elif body.get("status") not in ("IN_QUEUE", "IN_PROGRESS"):
            problem = rejected(status, body, stage)
        remaining = deadline - time.monotonic()
        delay = POLL_SECONDS
        if problem is not None:
            delay = min(MAX_BACKOFF_SECONDS, POLL_SECONDS * 2 ** min(attempts, 3))
            if response is not None:
                problem.retry_seconds = retry_after(response)
                delay = max(delay, problem.retry_seconds)
            attempts += 1
            if remaining <= delay:
                raise problem
        else:
            attempts = 0
            if remaining <= 0:
                raise QueueError("wait_expired", "acknowledged", "resume_existing",
                                 "The fal request is still running. Resume the existing request with the same settings.")
        until = time.monotonic() + min(delay, remaining)
        while alive() and (left := until - time.monotonic()) > 0:
            sleep(min(left, 1.0))
