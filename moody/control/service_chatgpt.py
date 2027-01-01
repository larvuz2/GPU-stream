# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Sign-in with an account's own ChatGPT plan: the part of `Sessions` that holds its tokens (`chatgpt_plan.py`)."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

import chatgpt_plan
from github_client import seal, unseal
from chatgpt_plan import PlanError
from models import planned
from service_base import Refused, Taken, log, now

if TYPE_CHECKING:
    from typing import Any
    from models import Model
    from service_socials import User

# The purposes a ChatGPT plan's tokens and a sign-in to it under way are sealed under, apart from each other and from
# every other credential (`Sessions.chatgpt_token`, `Sessions.chatgpt_sign_in`)
CHATGPT_TOKENS = "chatgpt plan tokens"
CHATGPT_ATTEMPT = "chatgpt plan sign-in"
# A plan's access token with less than this left is refreshed before it is used; a refresh's lease, which outlasts
# OpenAI's bound on one request (`chatgpt_plan.TIMEOUT`); and how long a caller waits on another's refresh, looking
# again this often, before it gives up as on an OpenAI it could not reach
CHATGPT_MARGIN_SECONDS = 300
CHATGPT_LEASE_SECONDS = 45
CHATGPT_WAIT_SECONDS = 60.0
CHATGPT_LOOK_SECONDS = 0.5
# How old a connection's copy of its plan's models may be before the page's listing reads them afresh
CHATGPT_MODELS_SECONDS = 3600
# What a person is told where the plan cannot be connected here, or its sign-in is not under way
CHATGPT_NOT_OFFERED = "Connecting a ChatGPT plan is not available for this account."
CHATGPT_START_AGAIN = "That ChatGPT sign-in is no longer under way. Start again."


class ChatGPTPlan:
    """An account's own ChatGPT plan: signed in, its tokens kept and refreshed, and its models listed."""

    # The person's own ChatGPT plan (`chatgpt_plan.py`)

    def chatgpt_offered(self, profile: dict[str, Any]) -> bool:
        """Whether an account may connect its own ChatGPT plan, and have a plan it connected used.

        One person's plan serves only that person, and for now only accounts
        the operator names may connect one: a team address
        (`on_team`), or an account an operator marked
        (`chatgpt_plan` on its profile); and only on a deployment with a
        secret to seal the tokens with. It is asked as a plan is connected and
        every time it would be used, so an account that leaves the team or
        loses its mark stops using a plan it kept.
        """
        return bool(self.config.secret_key) and (self.on_team(profile) or bool(profile.get("chatgpt_plan")))

    def chatgpt_connection(self, user_id: str) -> dict[str, Any] | None:
        """An account's row of `chatgpt_connections`, which holds a sign-in under way or a plan it connected, if any."""
        rows = self.store.rows("chatgpt_connections", user_id=f"eq.{user_id}")
        return rows[0] if rows else None

    def chatgpt_tokens(self, row: dict[str, Any] | None) -> dict[str, str] | None:
        """A connection's tokens, unsealed (`access`, `refresh`, `id`), or nothing where it keeps none this deployment opens."""
        sealed = (row or {}).get("credentials_encrypted")
        opened = unseal(self.config.secret_key, sealed, CHATGPT_TOKENS) if sealed and self.config.secret_key else None
        return json.loads(opened) if opened else None

    def chatgpt_status(self, profile: dict[str, Any]) -> dict[str, Any]:
        """The plan's connection as the page shows it: `{offered, connected, email}`, the email being the ChatGPT account's.

        Only an offered account's row is read, so every other account's `me`
        costs nothing more.
        """
        offered = self.chatgpt_offered(profile)
        row = self.chatgpt_connection(profile["id"]) if offered else None
        connected = self.chatgpt_tokens(row) is not None
        return {"offered": offered, "connected": connected, "email": row.get("email") if row and connected else None}

    def chatgpt_profile(self, user_id: str) -> dict[str, Any]:
        """What of an account `chatgpt_offered` reads, for a caller that holds only its id; `{}` for none."""
        rows = self.store.rows("profiles", id=f"eq.{user_id}", select="id,email,chatgpt_plan")
        return rows[0] if rows else {}

    def chatgpt_sign_in(self, user: User) -> dict[str, Any]:
        """Begin a sign-in with ChatGPT for the person's plan, and answer OpenAI's address for it as `{url}`.

        The row's host id is made once and kept across sign-ins. A sign-in
        under way is an `chatgpt_plan.Attempt` kept sealed on the row, in
        place of any earlier one, until it is finished (`chatgpt_finish`). A
        first sign-in registers a client under the catalog's brand; a row that
        already has the client OpenAI issued signs in as it, with the ID token
        and email it kept as hints where its credentials still open, and asks
        OpenAI to show its consent screen again where the last grant lacked
        plan usage, which a returning sign-in otherwise never shows. Each
        begun sign-in counts against the account's `CHATGPT_SIGN_INS_PER_HOUR`.

        Raises:
            Refused: 404 where the account is not offered a plan (`chatgpt_offered`), 429 past its sign-ins this hour.
        """
        profile = self.profile(user)
        if not self.chatgpt_offered(profile):
            raise Refused(404, CHATGPT_NOT_OFFERED)
        self.chatgpt_tries.take(user.id)
        row = self.chatgpt_connection(user.id)
        attempt = chatgpt_plan.begin(row["host_id"] if row else chatgpt_plan.new_host_id(), self.chatgpt_clock())
        sealed = seal(self.config.secret_key, attempt.to_json(), CHATGPT_ATTEMPT)
        if row is None:
            try:
                self.store.insert("chatgpt_connections", {"user_id": user.id, "host_id": attempt.host_id, "attempt_encrypted": sealed})
            except Taken:
                # Begun at the same moment by another request: sign in for the row it made, under its host id
                row = self.chatgpt_connection(user.id)
                if row is None:
                    raise
        if row is not None:
            attempt = replace(attempt, host_id=row["host_id"])
            sealed = seal(self.config.secret_key, attempt.to_json(), CHATGPT_ATTEMPT)
            self.store.update("chatgpt_connections", {"attempt_encrypted": sealed, "updated_at": now()}, user_id=f"eq.{user.id}")
        client_id = row.get("client_id") if row else None
        tokens = self.chatgpt_tokens(row) or {}
        url = chatgpt_plan.authorize_url(
            self.chatgpt.authorize_url,
            attempt,
            self.brand(),
            client_id,
            tokens.get("id") or None,
            (row or {}).get("email") if tokens else None,
            consent=bool(client_id) and row.get("scope") is not None and not chatgpt_plan.granted(row.get("scope") or ""),
        )
        return {"url": url}

    def chatgpt_finish(self, user: User, pasted: str) -> dict[str, Any]:
        """Finish the sign-in under way with the address the person pasted from their browser; answer `{chatgpt: status}`.

        The address is taken only as the answer to the attempt kept sealed on
        the row, within `chatgpt_plan.SIGN_IN_SECONDS` of its start
        (`chatgpt_plan.returned`). Its code is exchanged with the attempt's
        verifier, and the grant must hold plan usage (`chatgpt_plan.granted`):
        one that does not stores no credentials, keeping only the issued
        client and the scope, so the next sign-in asks OpenAI for consent
        again. The ID token is checked against OpenAI's keys, read afresh once
        where it names one they lack. While the row holds a live connection
        (credentials that open), a sign-in of another ChatGPT account than its
        own is refused, so a connection never changes hands unseen; a row
        whose grant was cleared, or that never connected, takes whichever
        account signs in. Then the tokens are kept sealed, at the next version and with
        no lease or attempt left, and the plan's models are listed into the
        row; a list that cannot be read leaves the connection made and its
        models empty until the next listing reads them. A grant refused after
        the exchange is revoked at OpenAI where it can be.

        Raises:
            Refused: 404 where the account is not offered a plan; 400 where no sign-in is under way or it is too old,
                or for what `chatgpt_plan.Rejected` refuses at its status; 409 for a grant without plan usage, another
                ChatGPT account, or a grant OpenAI no longer takes; 502 where OpenAI could not be asked.
        """
        profile = self.profile(user)
        if not self.chatgpt_offered(profile):
            raise Refused(404, CHATGPT_NOT_OFFERED)
        row = self.chatgpt_connection(user.id)
        sealed = (row or {}).get("attempt_encrypted")
        opened = unseal(self.config.secret_key, sealed, CHATGPT_ATTEMPT) if sealed else None
        attempt = chatgpt_plan.Attempt.from_json(opened) if opened else None
        moment = self.chatgpt_clock()
        if row is None or attempt is None or moment - attempt.started > chatgpt_plan.SIGN_IN_SECONDS:
            raise Refused(400, CHATGPT_START_AGAIN)
        try:
            code, client_id = chatgpt_plan.returned(attempt, pasted, row.get("client_id"), moment)
            tokens = self.chatgpt.exchange(client_id, code, attempt.verifier)
        except PlanError as error:
            raise self.plan_refusal(error) from None
        if not chatgpt_plan.granted(tokens.scope):
            self.forget_grant(client_id, tokens.refresh_token)
            self.store.update(
                "chatgpt_connections",
                {"client_id": client_id, "scope": tokens.scope, "attempt_encrypted": None, "updated_at": now()},
                user_id=f"eq.{user.id}",
            )
            raise Refused(
                409, "Your ChatGPT account did not allow its plan to be used here. Sign in again and allow it."
            )
        try:
            try:
                who = chatgpt_plan.identity(tokens.id_token, self.chatgpt.keys(), client_id, attempt.nonce, moment)
            except chatgpt_plan.UnknownKey:
                who = chatgpt_plan.identity(tokens.id_token, self.chatgpt.keys(fresh=True), client_id, attempt.nonce, moment)
        except PlanError as error:
            self.forget_grant(client_id, tokens.refresh_token)
            raise self.plan_refusal(error) from None
        if self.chatgpt_tokens(row) is not None and who.subject != row.get("subject"):
            self.forget_grant(client_id, tokens.refresh_token)
            raise Refused(
                409, "That is a different ChatGPT account from the one connected here. Disconnect it first to connect another."
            )
        self.store.update(
            "chatgpt_connections",
            {
                **self.sealed_plan_tokens(tokens.access_token, tokens.refresh_token, tokens.id_token, tokens.expires_in),
                "scope": tokens.scope,
                "subject": who.subject,
                "email": who.email,
                "client_id": client_id,
                "version": int(row["version"]) + 1,
                "refreshing_until": None,
                "attempt_encrypted": None,
            },
            user_id=f"eq.{user.id}",
        )
        self.list_plan_models(user.id, tokens.access_token)
        return {"chatgpt": self.chatgpt_status(profile)}

    @staticmethod
    def plan_refusal(error: PlanError) -> Refused:
        """What the person is told of a failure on OpenAI's side, in its own words, at the status its kind gives."""
        if isinstance(error, chatgpt_plan.Rejected):
            return Refused(error.status, error.message)
        return Refused(409 if isinstance(error, chatgpt_plan.Unusable) else 502, error.message)

    def forget_grant(self, client_id: str, refresh_token: str) -> None:
        """Revoke at OpenAI a grant Moody will not keep, where OpenAI can be asked; one it cannot be is left to expire."""
        if not refresh_token:
            return
        try:
            self.chatgpt.revoke(client_id, refresh_token)
        except PlanError:
            log.warning("a ChatGPT grant that was not kept could not be revoked at OpenAI")

    def sealed_plan_tokens(self, access: str, refresh: str, id_token: str, expires_in: int) -> dict[str, Any]:
        """A token set as a connection's row keeps it: sealed together, with when the access token expires."""
        expires = datetime.fromtimestamp(self.chatgpt_clock() + expires_in, timezone.utc)
        return {
            "credentials_encrypted": seal(
                self.config.secret_key, json.dumps({"access": access, "refresh": refresh, "id": id_token}), CHATGPT_TOKENS
            ),
            "access_expires_at": expires.isoformat(),
            "updated_at": now(),
        }

    def list_plan_models(self, user_id: str, access_token: str) -> None:
        """Read the plan's models into its connection's row; a list that cannot be read leaves the copy it had."""
        try:
            listed = self.chatgpt.models(access_token)
        except PlanError as error:
            log.info("the ChatGPT plan's models of account %s could not be listed: %s", user_id, error.message)
            return
        self.store.update(
            "chatgpt_connections",
            {
                "models": [
                    {"slug": one.slug, "label": one.label, "context": one.context, "images": one.images, "efforts": list(one.efforts)}
                    for one in listed
                ],
                "models_at": now(),
            },
            user_id=f"eq.{user_id}",
        )

    def chatgpt_disconnect(self, user: User) -> None:
        """Forget the person's ChatGPT plan: revoke its refresh token at OpenAI, then delete the connection.

        Where OpenAI cannot be reached the row is kept and the disconnect is
        refused, so the person tries again and a grant is never left live
        without their knowing. A row with no credentials, a sign-in begun or
        a grant already cleared, is simply deleted. An account no longer
        offered the plan may still disconnect it.

        Raises:
            Refused: 502 where OpenAI could not be asked to revoke the grant.
        """
        row = self.chatgpt_connection(user.id)
        tokens = self.chatgpt_tokens(row)
        if row is not None and tokens is not None and tokens.get("refresh") and row.get("client_id"):
            try:
                self.chatgpt.revoke(row["client_id"], tokens["refresh"])
            except PlanError as error:
                raise Refused(502, error.message) from None
        self.store.delete("chatgpt_connections", user_id=f"eq.{user.id}")

    def chatgpt_token(self, user_id: str) -> str:
        """An access token of the account's ChatGPT plan good for the next request, refreshed first where it is near expiry.

        A turn's worker calls this before every request to a plan's model,
        and several processes may call it at once for one account. OpenAI's
        refresh tokens rotate: each refresh answers a replacement and retires
        the token it used, so two refreshes racing on one token lose the
        grant. So one caller refreshes a token set and the rest wait for it:

        - The row is read. An account not offered the plan (`chatgpt_offered`),
          or with no credentials that open, has none to use.
        - An access token with more than `CHATGPT_MARGIN_SECONDS` left is
          answered as it is.
        - Otherwise the caller claims the lease of a refresh of the row's
          token set, by its `version`, on the database's clock
          (`moody_chatgpt_claim`), for `CHATGPT_LEASE_SECONDS`. The claimer
          refreshes, stores the new set at the next version under a filter on
          the version it read, so it never overwrites a newer set, clears the
          lease, and answers the new token. A refresh that names no new
          refresh token, ID token, or scope keeps the ones stored.
        - A caller that does not get the lease waits `CHATGPT_LOOK_SECONDS`
          and reads the row again, since another is refreshing, until the
          token it reads is fresh, the lease runs out and it claims it
          itself, or `CHATGPT_WAIT_SECONDS` have passed.
        - A refresh OpenAI refuses as unusable is read against the row once
          more: where its version moved, another caller won a race this one
          lost (its lease ran out mid-refresh), so it goes round again; else
          the grant is dead, and its credentials are cleared while the issued
          client and the host id are kept, so the next sign-in is a
          returning one, unless OpenAI no longer knows the client
          (`Unusable.client_gone`), whose id is then cleared too so the next
          sign-in registers anew. A refresh OpenAI could not be asked for releases the
          lease, so the next caller tries at once.

        No token is in an exception's message or a log line. `chatgpt_clock`
        and `chatgpt_sleep` are the clock and the wait, which a test moves.

        Raises:
            chatgpt_plan.Unusable: The account is not offered the plan, has none connected, or OpenAI no longer takes
                its grant: the person signs in again.
            chatgpt_plan.Unreachable: OpenAI could not be asked, or another caller's refresh did not end in time.
        """
        deadline = self.chatgpt_clock() + CHATGPT_WAIT_SECONDS
        while True:
            row = self.chatgpt_connection(user_id) if self.chatgpt_offered(self.chatgpt_profile(user_id)) else None
            tokens = self.chatgpt_tokens(row)
            if row is None or tokens is None:
                raise chatgpt_plan.Unusable("Your ChatGPT plan is not connected. Connect it again in Settings.")
            expires = row.get("access_expires_at")
            if expires and datetime.fromisoformat(expires).timestamp() - self.chatgpt_clock() > CHATGPT_MARGIN_SECONDS:
                return tokens["access"]
            version = int(row["version"])
            if self.store.rpc("moody_chatgpt_claim", p_user=user_id, p_version=version, p_seconds=CHATGPT_LEASE_SECONDS):
                renewed = self.refresh_plan(user_id, row, tokens)
                if renewed is not None:
                    return renewed
                continue
            if self.chatgpt_clock() >= deadline:
                raise chatgpt_plan.Unreachable("Your ChatGPT plan's sign-in could not be renewed in time. Try again in a moment.")
            self.chatgpt_sleep(CHATGPT_LOOK_SECONDS)

    def refresh_plan(self, user_id: str, row: dict[str, Any], tokens: dict[str, str]) -> str | None:
        """Refresh a token set whose lease this caller holds (`chatgpt_token`); the new access token, or nothing to go round.

        Nothing is answered where another caller's set took this one's place
        meanwhile: the version moved under a refusal, or the store found no
        row at the version read.

        A grant OpenAI no longer takes has its credentials cleared, and its
        client id as well where OpenAI no longer knows the client
        (`Unusable.client_gone`), the host id kept either way.

        Raises:
            chatgpt_plan.Unusable: OpenAI no longer takes the grant, whose credentials are cleared.
            chatgpt_plan.Unreachable: OpenAI could not be asked; the lease is released.
        """
        version = int(row["version"])
        at_version = {"user_id": f"eq.{user_id}", "version": f"eq.{version}"}
        try:
            fresh = self.chatgpt.refresh(row["client_id"], tokens["refresh"])
        except chatgpt_plan.Unusable as error:
            again = self.chatgpt_connection(user_id)
            if again is not None and int(again["version"]) != version:
                return None
            cleared = {"credentials_encrypted": None, "access_expires_at": None, "refreshing_until": None, "updated_at": now()}
            self.store.update(
                "chatgpt_connections", {**cleared, **({"client_id": None} if error.client_gone else {})}, **at_version
            )
            raise
        except chatgpt_plan.Unreachable:
            self.store.update("chatgpt_connections", {"refreshing_until": None}, **at_version)
            raise
        stored = self.store.update(
            "chatgpt_connections",
            {
                **self.sealed_plan_tokens(
                    fresh.access_token, fresh.refresh_token or tokens["refresh"], fresh.id_token or tokens.get("id", ""), fresh.expires_in
                ),
                "scope": fresh.scope or row.get("scope"),
                "version": version + 1,
                "refreshing_until": None,
            },
            **at_version,
        )
        return fresh.access_token if stored else None

    def plan_connection(self, user_id: str) -> dict[str, Any] | None:
        """An account's connection where it is offered the plan and its credentials open, else nothing."""
        if not self.chatgpt_offered(self.chatgpt_profile(user_id)):
            return None
        row = self.chatgpt_connection(user_id)
        return row if self.chatgpt_tokens(row) is not None else None

    @staticmethod
    def listed_models(row: dict[str, Any]) -> dict[str, Model]:
        """The models a connection's last listing kept, by Moody id (`models.planned`); an entry not shaped as one is passed over."""
        found: dict[str, Model] = {}
        for entry in row.get("models") or []:
            try:
                model = planned(
                    chatgpt_plan.Listed(
                        str(entry["slug"]), str(entry.get("label") or ""), int(entry.get("context") or 0),
                        entry.get("images"), tuple(entry.get("efforts") or ()),
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue
            found[model.id] = model
        return found

    def plan_models(self, user_id: str) -> dict[str, Model]:
        """The account's ChatGPT plan's models by Moody id, from its connection's last listing; none where it is not offered or connected.

        A caller looks up only an id of the plan's form here
        (`models.planned_id`), so an account that never chose one pays no
        read for it.
        """
        row = self.plan_connection(user_id)
        return self.listed_models(row) if row is not None else {}

    def fresh_plan_models(self, user_id: str) -> dict[str, Model]:
        """The account's plan's models as `plan_models` gives them, listed afresh first where the copy is over an hour old.

        The listing is best effort: a token or a list that cannot be had
        keeps the copy, and the page is never failed for it.
        """
        row = self.plan_connection(user_id)
        if row is None:
            return {}
        listed_at = row.get("models_at")
        if listed_at and datetime.now(timezone.utc) - datetime.fromisoformat(listed_at) < timedelta(seconds=CHATGPT_MODELS_SECONDS):
            return self.listed_models(row)
        try:
            token = self.chatgpt_token(user_id)
        except PlanError:
            return self.listed_models(row)
        self.list_plan_models(user_id, token)
        return self.plan_models(user_id)
