# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Refusals of Moody's own accounts with the services it pays, logged for the operator.

A service that denies Moody's key or its billing (fal's queue, `fal_queue.rejected`; the agent's model on Moody's
key, `turn.BaseTurn.failed`) refuses every person until the operator acts, so it is logged as one ERROR line that
begins with `MARK`, to be searched for. The line names the service and the kind of refusal and nothing of any
person or request. It is paced: once per service and reason in `PACE_SECONDS`, in each process, so a worker that
starts later says it again.

What the operator's page shows of it is read from the project log (`admin.Period.outages`), not from here.
"""

from __future__ import annotations

import logging
import threading
import time

log = logging.getLogger("moody.outage")
MARK = "MOODY OUTAGE"
PACE_SECONDS = 900.0
_said: dict[tuple[str, str], float] = {}
_lock = threading.Lock()


def refused(service: str, reason: str) -> None:
    """Log that a service refused Moody's account, unless this process said so of it within `PACE_SECONDS`."""
    with _lock:
        now = time.monotonic()
        last = _said.get((service, reason))
        if last is not None and now - last < PACE_SECONDS:
            return
        _said[(service, reason)] = now
    log.error("%s: %s refused Moody's account (%s); it needs the operator", MARK, service, reason)
