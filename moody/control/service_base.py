# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the service and the modules split from it share: the refusals a request is answered with, and the constants more than one reads."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Where a charge that could not be made is told, at WARNING, for the operator to settle by its reference
# The one logger of every module split from `service.py`, under its name
log = logging.getLogger("service")


class Refused(Exception):
    """A request the service will not carry out, with the HTTP status that says why.

    `summary` is the line the page shows of an agent's call refused so, where
    it says more than the agent is told: what a failed call was charged, which
    the agent is never told (`Agent.generated`). It is `message` unless given.
    """

    def __init__(self, status: int, message: str, summary: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.summary = message if summary is None else summary


class Taken(Exception):
    """A row the database did not take, because another already holds its place under a unique index."""


def is_id(value: str) -> bool:
    """Whether a string a caller sent is shaped like a row's ID, before it is put in a filter."""
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


def now() -> str:
    """The time, as the database writes it."""
    return datetime.now(timezone.utc).isoformat()


def with_query(url: str, **params: str) -> str:
    """A URL with parameters added to its query, before any fragment."""
    parts = urlsplit(url)
    query = parse_qsl(parts.query, keep_blank_values=True) + list(params.items())
    return urlunsplit(parts._replace(query=urlencode(query)))
