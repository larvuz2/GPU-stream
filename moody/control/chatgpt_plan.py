# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""ChatGPT plan usage for Moody: OpenAI's side of "Sign in with ChatGPT", from the authorize address to the plan's models.

**The sign-in.** A person lets Moody spend their ChatGPT plan on Responses API
requests by signing in at OpenAI: OAuth's authorization code flow with PKCE, for
a public client (no secret), whose redirect is a loopback address on
`127.0.0.1`. OpenAI registers the client during the first sign-in: the authorize
address names the registration entry point `dynamic_agent_client` with the app's
name (`agent_name_hint`) and the host's stable id (`ext_agent_host_id`, a
`urn:uuid:` the service keeps per connection, `new_host_id`), and the person's
return carries the `client_id` OpenAI issued, which every later request uses. A
returning sign-in names that issued id instead, never the name hint, and may
carry the retained ID token (`id_token_hint`) and email (`login_hint`) so OpenAI
skips its account selector (`authorize_url`).

Moody is hosted, so the loopback redirect cannot reach it: it lands in the
person's own browser on a page that does not load. The person copies that
address into Moody's Settings page, and the server reads it (`returned`) and
finishes the exchange with the PKCE verifier it kept. An address is taken only
when it is the answer to the attempt under way: no older than `SIGN_IN_SECONDS`,
carrying the attempt's `state` (compared in constant time), a code, and the
client id the attempt expects, and, where it names a host, on `127.0.0.1:1455`
at `/auth/callback`, so something pasted from another site is never taken for
OpenAI's answer. A sign-in under way is an `Attempt`: the verifier, `state`,
and `nonce` drawn fresh for it (`begin`), the host id, and when it started,
which the service stores between the two requests (`Attempt.to_json`).

**Trust in the answer.** The code is exchanged at the token endpoint with the
issued client id, the verifier, and the same redirect and resource
(`ChatGPT.exchange`). The ID token that comes back is checked here rather than
by a JWT library (`identity`): three parts, the header's algorithm `RS256` and
nothing else, a `kid` the published JWKS holds, the RSA PKCS#1 v1.5 SHA-256
signature, the issuer, an audience that holds the issued client id, an expiry
in the future (with a minute of leeway for clocks), and the attempt's `nonce`.
Keys rotate, so `identity` raises `UnknownKey` for a `kid` the document it was
given lacks, and the caller reads the keys afresh once and asks again:

    try:
        who = identity(token, plan.keys(), client_id, attempt.nonce, now)
    except UnknownKey:
        who = identity(token, plan.keys(fresh=True), client_id, attempt.nonce, now)

A valid ID token says who signed in, not that the plan may be used: that is the
granted `scope` of the token answer, which must hold `chatgpt.tokens.use.direct`
(`granted`); a sign-in without it is kept but cannot run inference. Signing in
again with `consent` set asks OpenAI to show the consent screen, which an
ordinary returning sign-in skips.

**Keeping it.** The access token lasts an hour and the refresh token thirty
days; every refresh rotates the refresh token (`ChatGPT.refresh`), so the
service stores the new pair before it uses it. A refresh asks for no `scope`,
which keeps the grant as it was. Signing out revokes the refresh token
(`ChatGPT.revoke`), which OpenAI answers with 200 even for a token already
invalid. The plan's models come from `/models` with the access token
(`ChatGPT.models`), the ones meant for display, in OpenAI's order.

**Failures.** Every failure is one of three kinds, each with words fit to show
the person: `Rejected`, the sign-in cannot be finished as given and is started
again; `Unusable`, OpenAI no longer takes this grant and the person signs in
again; `Unreachable`, OpenAI could not be asked or answered with a server
error, and the same request may succeed later. OpenAI's token endpoint answers
errors in the OAuth shape (`{"error": "invalid_grant"}`) and its API in its own
(`{"error": {"code": ...}}`); both are read (`_error_code`).

No message here ever holds a token, a code, a verifier, or an authorize
address carrying `id_token_hint`, and `Tokens` and `Attempt` leave their
secrets out of `repr`. Time comes in as arguments, and the JWKS cache reads a
clock it is given, so nothing here sleeps or reads the wall clock behind a
caller's back.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import re
import secrets
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Callable
from urllib.parse import parse_qs, quote, urlencode, urlsplit

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicNumbers
from cryptography.hazmat.primitives.hashes import SHA256

NAME = "chatgpt"
ISSUER = "https://auth.openai.com"
REGISTRATION_CLIENT = "dynamic_agent_client"
REDIRECT_URI = "http://127.0.0.1:1455/auth/callback"
RESOURCE = "https://api.openai.com/v1"
PLAN_SCOPE = "chatgpt.tokens.use.direct"
SCOPES = ("openid", "profile", "email", "offline_access", "resource.invoke", PLAN_SCOPE)
SIGN_IN_SECONDS = 900
EFFORTS = ("max", "xhigh", "high", "medium", "low", "minimal", "none")
# How long a call to OpenAI may take, in seconds
TIMEOUT = 20
# How long the JWKS document is kept before it is read again, in seconds
KEYS_SECONDS = 3600
# The clock skew an ID token's `exp` and `nbf` are allowed, in seconds
LEEWAY = 60
# Where the person's browser lands, which a pasted address that names a host must be
_CALLBACK = urlsplit(REDIRECT_URI)
# The refresh errors OpenAI lists as a refresh token that can no longer be used, and the one for a client it no longer knows
UNUSABLE_REFRESH = (
    "invalid_grant",
    "invalid_refresh_token",
    "token_expired",
    "refresh_token_expired",
    "refresh_token_invalidated",
    "refresh_token_reused",
    "invalid_client",
)
# What an error code must look like to be repeated in a message to the person
_CODE = re.compile(r"[a-z0-9_.\-]{1,64}")

_UNREACHABLE = "OpenAI could not be reached. Try again in a moment."
_UNREADABLE = "OpenAI answered in a way Moody could not read. Try again in a moment."
_SIGN_IN_AGAIN = "OpenAI no longer accepts this ChatGPT sign-in. Sign in with ChatGPT again."
_UNCHECKED = "OpenAI's sign-in answer did not check out. Start the sign-in again."


class PlanError(Exception):
    """A failure on OpenAI's side of ChatGPT plan usage, with `message` in words fit to show the person."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class Rejected(PlanError):
    """The sign-in cannot be finished as given; the person starts it again.

    `status` is what the service answers with: 400, or 409 where the sign-in
    worked but did not grant plan usage.
    """

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


class UnknownKey(Rejected):
    """An ID token names a signing key the JWKS given lacks: read the keys afresh once and check it again."""


class Unusable(PlanError):
    """OpenAI no longer takes this grant; the person signs in again.

    `client_gone` is whether OpenAI no longer knows the client either
    (`invalid_client`), so the next sign-in must register one anew rather
    than return as it.
    """

    def __init__(self, message: str, client_gone: bool = False) -> None:
        super().__init__(message)
        self.client_gone = client_gone


class Unreachable(PlanError):
    """OpenAI could not be asked, or answered with a server error; the same request may succeed later."""


@dataclass(frozen=True)
class Attempt:
    """One sign-in under way: its PKCE verifier, `state`, and `nonce`, the host it is for, and when it began.

    `started` is in epoch seconds. The three secrets stay out of `repr`.
    """

    verifier: str = field(repr=False)
    state: str = field(repr=False)
    nonce: str = field(repr=False)
    host_id: str
    started: float

    def to_json(self) -> str:
        """The attempt as JSON, for the service to keep until the person pastes the address."""
        return json.dumps(asdict(self), separators=(",", ":"))

    @staticmethod
    def from_json(text: str) -> Attempt | None:
        """An attempt read back from `to_json`, or nothing for anything that is not one."""
        try:
            found = json.loads(text)
        except (TypeError, ValueError):
            return None
        if not isinstance(found, dict):
            return None
        texts = [found.get(key) for key in ("verifier", "state", "nonce", "host_id")]
        if not all(isinstance(value, str) and value for value in texts):
            return None
        started = found.get("started")
        if not isinstance(started, (int, float)) or isinstance(started, bool):
            return None
        verifier, state, nonce, host_id = texts
        return Attempt(verifier, state, nonce, host_id, float(started))


@dataclass(frozen=True)
class Tokens:
    """What OpenAI's token endpoint answered; the three tokens stay out of `repr`.

    `id_token` is `""` for a refresh that sent none, and `scope` is `""` where
    the answer did not restate the granted scopes.
    """

    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    id_token: str = field(repr=False)
    scope: str
    expires_in: int


@dataclass(frozen=True)
class Identity:
    """Who a validated ID token says signed in: its `sub`, and its `email` where it carries one."""

    subject: str
    email: str | None


@dataclass(frozen=True)
class Listed:
    """One model of the plan's list, as the model picker shows it.

    `context` is in tokens, 0 where the list states none; `images` is whether
    the model takes pictures, `None` where the list does not say; `efforts` are
    the reasoning efforts the list names for it, in `EFFORTS` order.
    """

    slug: str
    label: str
    context: int
    images: bool | None
    efforts: tuple[str, ...]


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    """Bytes from unpadded base64url; raises `ValueError` for anything else."""
    if not re.fullmatch(r"[A-Za-z0-9_\-]*", text):
        raise ValueError("not base64url")
    try:
        return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except binascii.Error as error:
        raise ValueError("not base64url") from error


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def new_host_id() -> str:
    """A fresh host id, `urn:uuid:` and a random UUID, which the service keeps for the life of a connection."""
    return f"urn:uuid:{uuid.uuid4()}"


def begin(host_id: str, now: float) -> Attempt:
    """A new sign-in for a host: a PKCE verifier of 86 unreserved characters, and a fresh `state` and `nonce`."""
    return Attempt(secrets.token_urlsafe(64), secrets.token_urlsafe(32), secrets.token_urlsafe(32), host_id, now)


def challenge(verifier: str) -> str:
    """The PKCE `S256` challenge of a verifier: base64url of its SHA-256 digest, without padding."""
    return _b64(hashlib.sha256(verifier.encode("ascii")).digest())


def authorize_url(
    endpoint: str,
    attempt: Attempt,
    name: str,
    client_id: str | None = None,
    id_token: str | None = None,
    email: str | None = None,
    *,
    consent: bool = False,
) -> str:
    """The address at OpenAI where the person signs in for an attempt.

    Without `client_id` it is a first sign-in, which registers a client under
    the app's `name`; with one it is a returning sign-in for that issued
    client, which sends no name and sends the retained ID token and email as
    `id_token_hint` and `login_hint` where given. Both name the attempt's host.
    `consent` asks OpenAI to show its consent screen again (`prompt=consent`),
    for a person turning plan usage on after declining it.

    An address carrying `id_token_hint` is a secret of its own: it goes only to
    the person's browser, never to a log.
    """
    query: dict[str, str] = {}
    if client_id is None:
        query.update(client_id=REGISTRATION_CLIENT, agent_name_hint=name)
    else:
        query["client_id"] = client_id
    query["ext_agent_host_id"] = attempt.host_id
    if client_id is not None and id_token:
        query["id_token_hint"] = id_token
    if client_id is not None and email:
        query["login_hint"] = email
    query.update(
        response_type="code",
        redirect_uri=REDIRECT_URI,
        scope=" ".join(SCOPES),
        resource=RESOURCE,
        state=attempt.state,
        nonce=attempt.nonce,
        code_challenge_method="S256",
        code_challenge=challenge(attempt.verifier),
    )
    if consent:
        query["prompt"] = "consent"
    joiner = "&" if "?" in endpoint else "?"
    return f"{endpoint}{joiner}{urlencode(query, quote_via=quote)}"


def _pasted_query(pasted: str) -> str:
    """The query of what a person pasted: a whole address, one without its scheme, or the query string alone.

    Raises:
        Rejected: The address names a host, scheme, or path other than the loopback callback's.
    """
    text = pasted.strip()
    if text.startswith("?"):
        return text[1:]
    head = text.split("?", 1)[0]
    if "?" not in text or "=" in head:
        return text
    parts = urlsplit(text if "://" in head or head.startswith("/") else f"http://{text}")
    elsewhere = (parts.scheme or parts.netloc) and (parts.scheme, parts.netloc) != (_CALLBACK.scheme, _CALLBACK.netloc)
    if elsewhere or parts.path != _CALLBACK.path:
        raise Rejected(f"That is not the address OpenAI sent you back to. Copy the one that starts with {REDIRECT_URI}.")
    return parts.query


def returned(attempt: Attempt, pasted: str, client_id: str | None, now: float) -> tuple[str, str]:
    """The code and the issued client id in the address the person pasted after signing in.

    `client_id` is the connection's issued id on a returning sign-in, and
    `None` on a first one, whose address must carry the id OpenAI issued. A
    returning address that names no client id means the saved one; one that
    names another is refused rather than taken for this connection.

    Raises:
        Rejected: With status 400, for an attempt older than `SIGN_IN_SECONDS`, an address that is not the
            callback's, a `state` not the attempt's, a declined or failed sign-in, no code, or a client id that
            is missing on a first sign-in or differs on a returning one. The message never holds the code.
    """
    if now - attempt.started > SIGN_IN_SECONDS:
        raise Rejected("This sign-in took too long. Start it again.")
    query = parse_qs(_pasted_query(pasted), keep_blank_values=True)
    if any(len(query.get(key, ())) > 1 for key in ("code", "state", "client_id", "error")):
        raise Rejected("That address does not look like OpenAI's answer. Start the sign-in again.")
    found = {key: values[0] for key, values in query.items() if values}
    state = found.get("state", "")
    if not state or not hmac.compare_digest(state.encode(), attempt.state.encode()):
        raise Rejected("That address belongs to another sign-in. Copy the address from the sign-in you just "
                       "finished, or start again.")
    error = found.get("error")
    if error == "access_denied":
        raise Rejected("You declined the sign-in at OpenAI. Start it again to connect your ChatGPT plan.")
    if error is not None:
        named = f" ({error})" if _CODE.fullmatch(error) else ""
        description = "".join(ch for ch in found.get("error_description", "") if ch.isprintable())[:200]
        said = f" OpenAI said: {description}" if description else ""
        raise Rejected(f"OpenAI did not finish the sign-in{named}.{said} Start it again.")
    code = found.get("code")
    if not code:
        raise Rejected("That address has no sign-in code. Copy the whole address from your browser.")
    issued = found.get("client_id")
    if client_id is None:
        if not issued or issued == REGISTRATION_CLIENT:
            raise Rejected("OpenAI did not finish registering Moody. Start the sign-in again.")
        return code, issued
    if issued and issued != client_id:
        raise Rejected("That address is for another ChatGPT connection. Start the sign-in again.")
    return code, client_id


def _rsa_key(keys: dict[str, Any], kid: str) -> Any:
    """The RSA public key a JWKS document holds under a `kid`, or nothing where it holds none fit for RS256."""
    listed = keys.get("keys") if isinstance(keys, dict) else None
    for jwk in listed if isinstance(listed, list) else ():
        if not isinstance(jwk, dict) or jwk.get("kid") != kid or jwk.get("kty") != "RSA":
            continue
        if jwk.get("use", "sig") != "sig" or jwk.get("alg", "RS256") != "RS256":
            continue
        n, e = jwk.get("n"), jwk.get("e")
        if not isinstance(n, str) or not isinstance(e, str):
            continue
        try:
            numbers = RSAPublicNumbers(int.from_bytes(_unb64(e), "big"), int.from_bytes(_unb64(n), "big"))
            return numbers.public_key()
        except ValueError:
            continue
    return None


def identity(id_token: str, keys: dict[str, Any], client_id: str, nonce: str, now: float) -> Identity:
    """Who an ID token says signed in, once it checks out against a JWKS document, the issued client, and the nonce.

    Only `RS256` is taken: `none`, an HMAC, and every other algorithm are
    refused before any key is looked at, so a token cannot choose how it is
    checked.

    Raises:
        UnknownKey: The token names a key `keys` lacks; read the keys afresh and check it once more.
        Rejected: The token is malformed, its signature fails, or its issuer, audience, expiry, or nonce is
            not the one expected.
    """
    parts = id_token.split(".")
    if len(parts) != 3:
        raise Rejected(_UNCHECKED)
    try:
        header = json.loads(_unb64(parts[0]))
        payload = json.loads(_unb64(parts[1]))
        signature = _unb64(parts[2])
    except ValueError as error:
        raise Rejected(_UNCHECKED) from error
    if not isinstance(header, dict) or not isinstance(payload, dict) or header.get("alg") != "RS256":
        raise Rejected(_UNCHECKED)
    kid = header.get("kid")
    if not isinstance(kid, str):
        raise Rejected(_UNCHECKED)
    key = _rsa_key(keys, kid)
    if key is None:
        raise UnknownKey(_UNCHECKED)
    try:
        key.verify(signature, f"{parts[0]}.{parts[1]}".encode("ascii"), padding.PKCS1v15(), SHA256())
    except InvalidSignature as error:
        raise Rejected(_UNCHECKED) from error
    audience = payload.get("aud")
    audiences = [audience] if isinstance(audience, str) else audience if isinstance(audience, list) else []
    expiry, not_before = payload.get("exp"), payload.get("nbf")
    claimed_nonce, subject = payload.get("nonce"), payload.get("sub")
    if (
        payload.get("iss") != ISSUER
        or client_id not in audiences
        or not _number(expiry)
        or expiry + LEEWAY <= now
        or (not_before is not None and (not _number(not_before) or not_before - LEEWAY > now))
        or not isinstance(claimed_nonce, str)
        or not hmac.compare_digest(claimed_nonce.encode(), nonce.encode())
        or not isinstance(subject, str)
        or not subject
    ):
        raise Rejected(_UNCHECKED)
    email = payload.get("email")
    return Identity(subject, email if isinstance(email, str) else None)


def granted(scope: str) -> bool:
    """Whether a token answer's space-separated `scope` grants ChatGPT plan usage."""
    return PLAN_SCOPE in scope.split()


def _error_code(response: httpx.Response) -> str:
    """The machine-readable error code of a refusal, in the OAuth shape or OpenAI's API shape, or `""`."""
    try:
        body = response.json()
    except ValueError:
        return ""
    error = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, str):
        return error
    if isinstance(error, dict) and isinstance(error.get("code"), str):
        return error["code"]
    return ""


def _named(code: str) -> str:
    """An error code as it may appear in a message to the person: in parentheses, or nothing where it looks odd."""
    return f" ({code})" if _CODE.fullmatch(code) else ""


def _read_tokens(response: httpx.Response, with_id: bool) -> Tokens:
    """A token answer read strictly: each token a nonempty string and `expires_in` a positive integer.

    `with_id` is the authorization code grant's answer, which must hold an ID
    token and a refresh token. A refresh's answer may omit the ID token, and
    one that names no replacement refresh token is taken too, with `""` for
    it: the access token it brings is good for its hour either way, so the
    caller keeps the refresh token it asked with rather than lose the answer.

    Raises:
        Unreachable: The answer is not one.
    """
    try:
        body = response.json()
    except ValueError as error:
        raise Unreachable(_UNREADABLE) from error
    if not isinstance(body, dict):
        raise Unreachable(_UNREADABLE)
    access, refresh, id_token = body.get("access_token"), body.get("refresh_token", ""), body.get("id_token", "")
    expires, scope = body.get("expires_in"), body.get("scope", "")
    token_type = body.get("token_type", "Bearer")
    if (
        not isinstance(access, str)
        or not access
        or not isinstance(refresh, str)
        or (with_id and not refresh)
        or not isinstance(id_token, str)
        or (with_id and not id_token)
        or not isinstance(expires, int)
        or isinstance(expires, bool)
        or expires <= 0
        or not isinstance(scope, str)
        or not isinstance(token_type, str)
        or token_type.lower() != "bearer"
    ):
        raise Unreachable(_UNREADABLE)
    return Tokens(access, refresh, id_token, scope, expires)


def _listed(entry: Any) -> Listed | None:
    """One model of the list, or nothing where it is not meant for display or has no slug.

    Beyond the documented `slug` and `display_name`, the context window, the
    input modalities, and the reasoning levels are read where the list states
    them and they are well typed, and left unknown otherwise.
    """
    if not isinstance(entry, dict) or entry.get("visibility") != "list":
        return None
    slug = entry.get("slug")
    if not isinstance(slug, str) or not slug:
        return None
    label = entry.get("display_name")
    window = entry.get("context_window")
    context = window if isinstance(window, int) and not isinstance(window, bool) and window > 0 else 0
    modalities = entry.get("input_modalities")
    images = None
    if isinstance(modalities, list) and all(isinstance(kind, str) for kind in modalities):
        images = "image" in modalities
    levels = entry.get("supported_reasoning_levels")
    named: list[str] = []
    if isinstance(levels, list):
        for level in levels:
            effort = level.get("effort") if isinstance(level, dict) else level
            if not isinstance(effort, str):
                named = []
                break
            named.append(effort)
    efforts = tuple(effort for effort in EFFORTS if effort in named)
    return Listed(slug, label if isinstance(label, str) and label else slug, context, images, efforts)


class ChatGPT:
    """OpenAI's token, revocation, and JWKS endpoints and the plan's model list, as Moody's catalog entry names them.

    `entry` is the provider's entry in Moody's catalog, with the keys
    `authorize_url`, `token_url`, `revoke_url`, `jwks_url`, and `base_url`.
    `http` is a client to call through, which the caller then closes; without
    one, the class makes its own with a bounded timeout. `clock` gives the time
    the JWKS cache is kept by.
    """

    def __init__(
        self, entry: dict[str, Any], http: httpx.Client | None = None, clock: Callable[[], float] = time.time
    ) -> None:
        self.authorize_url: str = entry["authorize_url"]
        self.token_url: str = entry["token_url"]
        self.revoke_url: str = entry["revoke_url"]
        self.jwks_url: str = entry["jwks_url"]
        self.base_url: str = entry["base_url"].rstrip("/")
        self._owned = http is None
        self.http = http if http is not None else httpx.Client(timeout=TIMEOUT)
        self.clock = clock
        self._keys: dict[str, Any] | None = None
        self._keys_at = 0.0

    def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        """One call to OpenAI, with a failure to reach it as `Unreachable`."""
        try:
            return self.http.request(method, url, timeout=TIMEOUT, **kwargs)
        except httpx.HTTPError as error:
            raise Unreachable(_UNREACHABLE) from error

    def exchange(self, client_id: str, code: str, verifier: str) -> Tokens:
        """The tokens a code is worth, for the issued client and the verifier of its attempt.

        Raises:
            Rejected: OpenAI refused the code: already used or expired (`invalid_grant`), or otherwise.
            Unreachable: OpenAI could not be asked, answered with a server error or 429, or sent no token answer.
        """
        response = self._request(
            "POST",
            self.token_url,
            data={
                "grant_type": "authorization_code",
                "client_id": client_id,
                "code": code,
                "code_verifier": verifier,
                "redirect_uri": REDIRECT_URI,
                "resource": RESOURCE,
            },
        )
        if response.status_code == 200:
            return _read_tokens(response, with_id=True)
        if response.status_code >= 500 or response.status_code == 429:
            raise Unreachable(_UNREACHABLE)
        code_said = _error_code(response)
        if code_said == "invalid_grant":
            raise Rejected("That address was already used or has expired. Start the sign-in again.")
        raise Rejected(f"OpenAI refused the sign-in{_named(code_said)}. Start it again.")

    def refresh(self, client_id: str, refresh_token: str) -> Tokens:
        """A new access token and a replacement refresh token, which retires the one given.

        No `scope` is sent, which keeps the grant as it was.

        Raises:
            Unusable: The refresh token or the client is one OpenAI no longer takes, or it refused with 400 or 401;
                `client_gone` where it is the client.
            Unreachable: OpenAI could not be asked, answered with a server error (whatever code it names) or
                another refusal, or sent no token answer; the refresh token is kept.
        """
        response = self._request(
            "POST",
            self.token_url,
            data={
                "grant_type": "refresh_token",
                "client_id": client_id,
                "refresh_token": refresh_token,
                "resource": RESOURCE,
            },
        )
        if response.status_code == 200:
            return _read_tokens(response, with_id=False)
        code_said = _error_code(response)
        if response.status_code < 500 and (code_said in UNUSABLE_REFRESH or response.status_code in (400, 401)):
            raise Unusable(_SIGN_IN_AGAIN, client_gone=code_said == "invalid_client")
        raise Unreachable(_UNREACHABLE)

    def revoke(self, client_id: str, refresh_token: str) -> None:
        """End the renewable session of a refresh token; OpenAI answers 200, also for a token already invalid.

        Raises:
            Unreachable: OpenAI could not be asked or did not confirm the revocation.
        """
        response = self._request(
            "POST",
            self.revoke_url,
            data={"token": refresh_token, "token_type_hint": "refresh_token", "client_id": client_id},
        )
        if response.status_code != 200:
            raise Unreachable("OpenAI did not confirm the sign-out. Try again in a moment.")

    def keys(self, fresh: bool = False) -> dict[str, Any]:
        """OpenAI's JWKS document, kept for an hour, or read again now with `fresh` (after `UnknownKey`).

        Raises:
            Unreachable: OpenAI could not be asked or sent no JWKS document.
        """
        if not fresh and self._keys is not None and self.clock() - self._keys_at < KEYS_SECONDS:
            return self._keys
        response = self._request("GET", self.jwks_url)
        if response.status_code != 200:
            raise Unreachable(_UNREACHABLE)
        try:
            body = response.json()
        except ValueError as error:
            raise Unreachable(_UNREADABLE) from error
        if not isinstance(body, dict) or not isinstance(body.get("keys"), list):
            raise Unreachable(_UNREADABLE)
        self._keys, self._keys_at = body, self.clock()
        return body

    def models(self, access_token: str) -> list[Listed]:
        """The models the plan offers for display (`visibility` `list`), in OpenAI's order.

        Raises:
            Unusable: OpenAI refused the access token (401 or 403).
            Unreachable: OpenAI could not be asked, answered otherwise, or sent no model list.
        """
        response = self._request(
            "GET", f"{self.base_url}/models", headers={"Authorization": f"Bearer {access_token}"}
        )
        if response.status_code in (401, 403):
            raise Unusable(_SIGN_IN_AGAIN)
        if response.status_code != 200:
            raise Unreachable(_UNREACHABLE)
        try:
            body = response.json()
        except ValueError as error:
            raise Unreachable(_UNREADABLE) from error
        entries = body.get("models") if isinstance(body, dict) else None
        if not isinstance(entries, list):
            raise Unreachable(_UNREADABLE)
        return [listed for listed in map(_listed, entries) if listed is not None]

    def close(self) -> None:
        """Close the HTTP client this made; one the caller passed in stays the caller's to close."""
        if self._owned:
            self.http.close()
