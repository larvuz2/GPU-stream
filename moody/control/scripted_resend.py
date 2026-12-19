# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A stand-in for Resend, for tests: its send endpoint, its idempotency keys, and the failures a test asks for.

A real `mail.Resend` is handed it as its transport (`ScriptedResend.transport`),
so what is tested is the client's own request and its reading of Resend's
answers. A mail is taken only at `POST /emails` with the key as a bearer token
and the fields Resend requires (`from`, `to`, `subject`); each mail taken is
kept (`sent`) with its idempotency key, and a second request with a key
already taken is answered with the first mail's id and sends nothing, as
Resend answers within its 24 hours. A test makes the next requests fail with
`fail_next`: an HTTP status and Resend's error name, or status 0 for a request
that never gets an answer. Every request is kept (`requests`).
"""

from __future__ import annotations

import itertools
import json
from typing import Any

import httpx

KEY = "re_scripted_not_a_key"


class ScriptedResend:
    """Resend's send endpoint as a transport, with every mail it took kept for the test to read."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.sent: list[dict[str, Any]] = []
        self.taken: dict[str, str] = {}
        # The failures the next requests meet, in order: (status, Resend's error name), status 0 for no answer
        self.failures: list[tuple[int, str]] = []
        self.ids = itertools.count(1)
        self.transport = httpx.MockTransport(self.answer)

    def fail_next(
        self, status: int, name: str = "application_error", times: int = 1
    ) -> None:
        """Have the next `times` requests fail with this status and Resend's error name; 0 drops the connection."""
        self.failures += [(status, name)] * times

    def answer(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.failures:
            status, name = self.failures.pop(0)
            if status == 0:
                raise httpx.ConnectError("scripted: no answer", request=request)
            to = json.loads(request.content).get("to") if request.content else None
            # Resend's message can name the recipient, which the client masks before anything keeps it
            return httpx.Response(
                status,
                json={
                    "statusCode": status,
                    "name": name,
                    "message": f"scripted {name} for {to}",
                },
            )
        if request.headers.get("authorization") != f"Bearer {KEY}":
            return httpx.Response(
                401,
                json={
                    "statusCode": 401,
                    "name": "missing_api_key",
                    "message": "Missing API key",
                },
            )
        if (request.method, request.url.path) != ("POST", "/emails"):
            return httpx.Response(
                404,
                json={"statusCode": 404, "name": "not_found", "message": "Not found"},
            )
        body = json.loads(request.content)
        if not all(body.get(field) for field in ("from", "to", "subject")):
            return httpx.Response(
                422,
                json={
                    "statusCode": 422,
                    "name": "missing_required_field",
                    "message": "Missing field",
                },
            )
        key = request.headers.get("idempotency-key")
        if key and key in self.taken:
            return httpx.Response(200, json={"id": self.taken[key]})
        made = f"email_{next(self.ids):06d}"
        self.sent.append({**body, "id": made, "idempotency_key": key})
        if key:
            self.taken[key] = made
        return httpx.Response(200, json={"id": made})
