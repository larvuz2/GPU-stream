# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""ChatGPT plan usage: the authorize address, the pasted answer, the token endpoint, the ID token, and the model list.

OpenAI is an `httpx.MockTransport` that records each request and answers from
a table, and its signing key an RSA key made here, whose public half is the
JWKS document the ID tokens are checked against.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from typing import Any, Callable
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.hashes import SHA256

import chatgpt_plan as plan
from chatgpt_plan import (
    EFFORTS, ISSUER, PLAN_SCOPE, REDIRECT_URI, REGISTRATION_CLIENT, RESOURCE, SCOPES, SIGN_IN_SECONDS, Attempt, ChatGPT,
    Listed, Rejected, Tokens, UnknownKey, Unreachable, Unusable, authorize_url, begin, challenge, granted, identity,
    new_host_id, returned,
)

NOW = 1_790_000_000.0
CLIENT = "oaiapp_issued"
ENTRY = {
    "authorize_url": "https://auth.example/api/accounts/authorize",
    "token_url": "https://auth.example/api/accounts/oauth/token",
    "revoke_url": "https://auth.example/api/accounts/oauth/revoke",
    "jwks_url": "https://auth.example/.well-known/jwks.json",
    "base_url": "https://api.example/v1/",
}
TOKEN_ANSWER = {
    "access_token": "access-secret",
    "refresh_token": "refresh-secret",
    "id_token": "id-secret",
    "token_type": "Bearer",
    "expires_in": 3600,
    "scope": " ".join(SCOPES),
    "earliest_refresh_at": 1_790_000_100,
}
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def jwk(key: rsa.RSAPrivateKey, kid: str) -> dict[str, str]:
    numbers = key.public_key().public_numbers()
    size = (numbers.n.bit_length() + 7) // 8
    return {
        "kty": "RSA", "use": "sig", "alg": "RS256", "kid": kid,
        "n": b64(numbers.n.to_bytes(size, "big")), "e": b64(numbers.e.to_bytes(3, "big")),
    }


JWKS = {"keys": [jwk(KEY, "k1")]}


def claims(**changes: Any) -> dict[str, Any]:
    """An ID token's claims for `CLIENT` and the nonce `n0`, an hour from expiry, with changes."""
    found = {"iss": ISSUER, "aud": CLIENT, "sub": "user-1", "email": "a@example.com", "nonce": "n0",
             "iat": int(NOW), "exp": int(NOW) + 3600}
    found.update(changes)
    return found


def signed(payload: dict[str, Any], header: dict[str, Any] | None = None, key: rsa.RSAPrivateKey = KEY) -> str:
    """A JWT of the claims, signed RS256 with the key unless the header names another algorithm."""
    header = header if header is not None else {"alg": "RS256", "kid": "k1", "typ": "JWT"}
    head = b64(json.dumps(header).encode())
    body = b64(json.dumps(payload).encode())
    message = f"{head}.{body}".encode()
    if header.get("alg") == "RS256":
        signature = key.sign(message, padding.PKCS1v15(), SHA256())
    elif header.get("alg") == "HS256":
        signature = hmac.new(b"anything", message, hashlib.sha256).digest()
    else:
        signature = b""
    return f"{head}.{body}.{b64(signature)}"


class OpenAI:
    """A stand-in for OpenAI's endpoints: each request recorded, each answered by the handler set for its URL."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.answers: dict[str, Callable[[httpx.Request], httpx.Response]] = {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.answers[str(request.url)](request)

    def answer(self, url: str, status: int = 200, body: Any = None) -> None:
        self.answers[url] = lambda request: httpx.Response(status, json=body) if body is not None else httpx.Response(status)

    def form(self, index: int = -1) -> dict[str, list[str]]:
        return parse_qs(self.requests[index].content.decode())


@pytest.fixture
def openai() -> OpenAI:
    return OpenAI()


@pytest.fixture
def clock() -> list[float]:
    return [NOW]


@pytest.fixture
def client(openai: OpenAI, clock: list[float]) -> ChatGPT:
    return ChatGPT(ENTRY, http=httpx.Client(transport=httpx.MockTransport(openai)), clock=lambda: clock[0])


def attempt(started: float = NOW) -> Attempt:
    return Attempt("v" * 43, "state-1", "n0", "urn:uuid:00000000-0000-4000-8000-000000000000", started)


def callback(**query: str) -> str:
    return f"{REDIRECT_URI}?" + "&".join(f"{key}={value}" for key, value in query.items())


# The authorize address


def test_the_challenge_is_the_s256_of_the_verifier():
    assert challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk") == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_a_new_attempt_draws_a_fresh_pkce_verifier_state_and_nonce_and_a_host_id_is_a_uuid_urn():
    one, two = begin("urn:uuid:x", NOW), begin("urn:uuid:x", NOW)
    assert 43 <= len(one.verifier) <= 128 and set(one.verifier) <= set(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"
    )
    assert len({one.verifier, two.verifier, one.state, two.state, one.nonce, two.nonce}) == 6
    assert (one.host_id, one.started) == ("urn:uuid:x", NOW)
    host = new_host_id()
    assert host.startswith("urn:uuid:") and host[len("urn:uuid:"):][14] == "4" and host != new_host_id()


def test_a_first_sign_ins_address_registers_a_client_with_the_apps_name_and_host_and_every_documented_parameter():
    tried = attempt()
    url = authorize_url(ENTRY["authorize_url"], tried, "Moody")
    parts = urlsplit(url)
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == ENTRY["authorize_url"]
    query = {key: values[0] for key, values in parse_qs(parts.query).items()}
    assert query == {
        "client_id": REGISTRATION_CLIENT,
        "agent_name_hint": "Moody",
        "ext_agent_host_id": tried.host_id,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct",
        "resource": RESOURCE,
        "state": tried.state,
        "nonce": tried.nonce,
        "code_challenge_method": "S256",
        "code_challenge": challenge(tried.verifier),
    }
    assert "+" not in parts.query, "spaces are percent-encoded"


def test_a_returning_sign_ins_address_uses_the_issued_id_omits_the_name_and_carries_the_hints():
    tried = attempt()
    url = authorize_url(ENTRY["authorize_url"], tried, "Moody", CLIENT, id_token="old.id.token", email="a@example.com")
    query = {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}
    assert query["client_id"] == CLIENT and "agent_name_hint" not in query
    assert (query["id_token_hint"], query["login_hint"], query["ext_agent_host_id"]) == (
        "old.id.token", "a@example.com", tried.host_id,
    )
    assert "prompt" not in query
    bare = parse_qs(urlsplit(authorize_url(ENTRY["authorize_url"], tried, "Moody", CLIENT)).query)
    assert "id_token_hint" not in bare and "login_hint" not in bare


def test_asking_for_consent_again_adds_prompt_consent():
    url = authorize_url(ENTRY["authorize_url"], attempt(), "Moody", CLIENT, consent=True)
    assert parse_qs(urlsplit(url).query)["prompt"] == ["consent"]


def test_an_attempt_round_trips_through_json_and_anything_else_reads_as_none():
    tried = attempt()
    assert Attempt.from_json(tried.to_json()) == tried
    for text in ("", "[]", "{}", "not json", json.dumps({**json.loads(tried.to_json()), "started": True}),
                 json.dumps({**json.loads(tried.to_json()), "state": 3})):
        assert Attempt.from_json(text) is None


# The pasted address


@pytest.mark.parametrize(
    "pasted",
    [
        callback(code="the-code", state="state-1", client_id=CLIENT),
        "  \n" + callback(code="the-code", state="state-1", client_id=CLIENT) + "  \t",
        f"127.0.0.1:1455/auth/callback?code=the-code&state=state-1&client_id={CLIENT}",
        f"/auth/callback?code=the-code&state=state-1&client_id={CLIENT}",
        f"?code=the-code&state=state-1&client_id={CLIENT}",
        f"code=the-code&scope=openid+email&state=state-1&client_id={CLIENT}",
    ],
)
def test_a_first_sign_in_takes_the_address_whole_without_its_scheme_or_as_its_query_alone(pasted):
    assert returned(attempt(), pasted, None, NOW + 10) == ("the-code", CLIENT)


def test_a_returning_sign_in_takes_an_address_without_a_client_id_as_the_saved_one():
    assert returned(attempt(), callback(code="c", state="state-1"), CLIENT, NOW) == ("c", CLIENT)
    assert returned(attempt(), callback(code="c", state="state-1", client_id=CLIENT), CLIENT, NOW) == ("c", CLIENT)


@pytest.mark.parametrize(
    ("pasted", "client_id", "words"),
    [
        (callback(error="access_denied", state="state-1"), None, "You declined"),
        (callback(error="server_error", error_description="Something+broke", state="state-1"), None, "server_error"),
        (callback(state="state-1", client_id=CLIENT), None, "no sign-in code"),
        (callback(code="the-code", state="state-2", client_id=CLIENT), None, "another sign-in"),
        (callback(code="the-code", client_id=CLIENT), None, "another sign-in"),
        (callback(code="the-code", state="state-1"), None, "registering"),
        (callback(code="the-code", state="state-1", client_id=REGISTRATION_CLIENT), None, "registering"),
        (callback(code="the-code", state="state-1", client_id="oaiapp_other"), CLIENT, "another ChatGPT connection"),
        (f"https://evil.example/auth/callback?code=the-code&state=state-1&client_id={CLIENT}", None, "not the address"),
        (f"http://127.0.0.1:9999/auth/callback?code=the-code&state=state-1&client_id={CLIENT}", None, "not the address"),
        (f"http://localhost:1455/auth/callback?code=the-code&state=state-1&client_id={CLIENT}", None, "not the address"),
        (f"http://127.0.0.1:1455/callback?code=the-code&state=state-1&client_id={CLIENT}", None, "not the address"),
        (f"evil.example/auth/callback?code=the-code&state=state-1&client_id={CLIENT}", None, "not the address"),
        (callback(code="the-code", state="state-1", client_id=CLIENT) + "&state=state-1", None, "does not look"),
    ],
)
def test_an_address_that_is_not_this_attempts_answer_is_refused_without_echoing_the_code(pasted, client_id, words):
    with pytest.raises(Rejected) as refused:
        returned(attempt(), pasted, client_id, NOW)
    assert refused.value.status == 400 and words in refused.value.message
    assert "the-code" not in refused.value.message and "the-code" not in str(refused.value)


def test_an_attempt_older_than_the_sign_in_window_is_refused():
    pasted = callback(code="the-code", state="state-1", client_id=CLIENT)
    assert returned(attempt(), pasted, None, NOW + SIGN_IN_SECONDS)[0] == "the-code"
    with pytest.raises(Rejected, match="too long"):
        returned(attempt(), pasted, None, NOW + SIGN_IN_SECONDS + 1)


# The token endpoint


def test_the_exchange_posts_the_documented_form_with_no_secret_and_reads_the_tokens(client, openai):
    openai.answer(ENTRY["token_url"], body=TOKEN_ANSWER)
    tokens = client.exchange(CLIENT, "the-code", "the-verifier")
    assert tokens == Tokens("access-secret", "refresh-secret", "id-secret", " ".join(SCOPES), 3600)
    request = openai.requests[-1]
    assert request.method == "POST" and request.headers["content-type"] == "application/x-www-form-urlencoded"
    assert openai.form() == {
        "grant_type": ["authorization_code"],
        "client_id": [CLIENT],
        "code": ["the-code"],
        "code_verifier": ["the-verifier"],
        "redirect_uri": [REDIRECT_URI],
        "resource": [RESOURCE],
    }
    assert "secret" not in request.content.decode() and "authorization" not in request.headers


@pytest.mark.parametrize(
    "change",
    [
        {"access_token": ""},
        {"refresh_token": None},
        {"id_token": ""},
        {"expires_in": 0},
        {"expires_in": "3600"},
        {"expires_in": True},
        {"token_type": "MAC"},
        {"scope": ["openid"]},
    ],
)
def test_a_token_answer_missing_a_token_or_a_positive_integer_lifetime_is_not_taken(client, openai, change):
    openai.answer(ENTRY["token_url"], body={**TOKEN_ANSWER, **change})
    with pytest.raises(Unreachable):
        client.exchange(CLIENT, "the-code", "the-verifier")


def test_an_exchange_whose_code_is_spent_is_rejected_with_a_fresh_start_and_others_say_their_code(client, openai):
    openai.answer(ENTRY["token_url"], 400, {"error": "invalid_grant", "error_description": "code the-code is used"})
    with pytest.raises(Rejected, match="already used or has expired") as refused:
        client.exchange(CLIENT, "the-code", "the-verifier")
    assert "the-code" not in refused.value.message
    openai.answer(ENTRY["token_url"], 401, {"error": {"code": "invalid_client", "message": "no"}})
    with pytest.raises(Rejected, match="invalid_client"):
        client.exchange(CLIENT, "the-code", "the-verifier")
    openai.answer(ENTRY["token_url"], 502)
    with pytest.raises(Unreachable):
        client.exchange(CLIENT, "the-code", "the-verifier")


def test_a_refresh_posts_the_refresh_grant_without_scope_and_may_come_back_without_an_id_token(client, openai):
    answer = {key: value for key, value in TOKEN_ANSWER.items() if key not in ("id_token", "scope")}
    openai.answer(ENTRY["token_url"], body=answer)
    tokens = client.refresh(CLIENT, "old-refresh")
    assert (tokens.id_token, tokens.scope, tokens.refresh_token) == ("", "", "refresh-secret")
    assert openai.form() == {
        "grant_type": ["refresh_token"],
        "client_id": [CLIENT],
        "refresh_token": ["old-refresh"],
        "resource": [RESOURCE],
    }


def test_a_refresh_that_names_no_replacement_still_brings_its_access_token(client, openai):
    answer = {key: value for key, value in TOKEN_ANSWER.items() if key != "refresh_token"}
    openai.answer(ENTRY["token_url"], body=answer)
    tokens = client.refresh(CLIENT, "old-refresh")
    assert (tokens.access_token, tokens.refresh_token) == (TOKEN_ANSWER["access_token"], "")
    openai.answer(ENTRY["token_url"], body=answer)
    with pytest.raises(Unreachable):
        client.exchange(CLIENT, "the-code", "the-verifier")


@pytest.mark.parametrize("code", [*plan.UNUSABLE_REFRESH])
@pytest.mark.parametrize("shape", ["oauth", "openai"])
@pytest.mark.parametrize("status", [400, 401, 403])
def test_each_refresh_code_openai_lists_as_unusable_is_unusable_in_either_error_shape(client, openai, code, shape, status):
    body = {"error": code, "error_description": "no"} if shape == "oauth" else {"error": {"code": code, "message": "no"}}
    openai.answer(ENTRY["token_url"], status, body)
    with pytest.raises(Unusable) as refused:
        client.refresh(CLIENT, "old-refresh")
    assert "old-refresh" not in refused.value.message
    assert refused.value.client_gone is (code == "invalid_client")


@pytest.mark.parametrize(
    ("status", "body", "kind"),
    [
        (400, {"error": "invalid_request"}, Unusable),
        (401, {"detail": "nope"}, Unusable),
        (403, {"error": {"code": "something_else"}}, Unreachable),
        (429, {"error": "slow_down"}, Unreachable),
        (500, {"error": "invalid_grant"}, Unreachable),
        (503, None, Unreachable),
    ],
)
def test_another_refresh_refusal_is_unusable_only_for_400_or_401_and_a_server_error_is_unreachable(
    client, openai, status, body, kind
):
    openai.answer(ENTRY["token_url"], status, body)
    with pytest.raises(kind):
        client.refresh(CLIENT, "old-refresh")


@pytest.mark.parametrize("failure", [httpx.ConnectError("down"), httpx.ReadTimeout("slow")])
def test_a_transport_error_or_timeout_is_unreachable_without_the_token_in_its_words(failure):
    def fail(request: httpx.Request) -> httpx.Response:
        raise failure

    client = ChatGPT(ENTRY, http=httpx.Client(transport=httpx.MockTransport(fail)))
    for call in (lambda: client.refresh(CLIENT, "old-refresh"), lambda: client.exchange(CLIENT, "the-code", "v"),
                 lambda: client.revoke(CLIENT, "old-refresh"), lambda: client.models("access-secret"), client.keys):
        with pytest.raises(Unreachable) as unreachable:
            call()
        assert not {"old-refresh", "the-code", "access-secret"} & set(unreachable.value.message.split())


def test_revoking_posts_the_refresh_token_its_hint_and_the_client_and_takes_200_as_done(client, openai):
    openai.answer(ENTRY["revoke_url"], 200)
    assert client.revoke(CLIENT, "old-refresh") is None
    assert openai.form() == {"token": ["old-refresh"], "token_type_hint": ["refresh_token"], "client_id": [CLIENT]}
    openai.answer(ENTRY["revoke_url"], 503)
    with pytest.raises(Unreachable):
        client.revoke(CLIENT, "old-refresh")


def test_the_plan_scope_is_granted_only_as_a_whole_word():
    assert granted(" ".join(SCOPES)) and not granted("openid profile email")
    assert not granted(f"{PLAN_SCOPE}.more openid")


# The ID token


def test_an_id_token_that_checks_out_gives_its_subject_and_email():
    assert identity(signed(claims()), JWKS, CLIENT, "n0", NOW) == plan.Identity("user-1", "a@example.com")
    found = identity(signed(claims(aud=["other", CLIENT], email=7)), JWKS, CLIENT, "n0", NOW + 3600 + 59)
    assert found == plan.Identity("user-1", None)


@pytest.mark.parametrize(
    "token",
    [
        signed(claims(iss="https://auth.example")),
        signed(claims(aud="oaiapp_other")),
        signed(claims(aud=["oaiapp_other"])),
        signed(claims(nonce="n1")),
        signed(claims(nonce=None)),
        signed(claims(exp=int(NOW) - 61)),
        signed(claims(exp="never")),
        signed(claims(nbf=int(NOW) + 120)),
        signed(claims(sub="")),
        signed(claims(), key=rsa.generate_private_key(public_exponent=65537, key_size=2048)),
        signed(claims(), {"alg": "none", "kid": "k1"}),
        signed(claims(), {"alg": "HS256", "kid": "k1"}),
        signed(claims(), {"alg": "RS256"}),
        "only.two",
        "a.b.c",
    ],
)
def test_an_id_token_that_does_not_check_out_is_rejected(token):
    with pytest.raises(Rejected) as refused:
        identity(token, JWKS, CLIENT, "n0", NOW)
    assert refused.value.status == 400 and not isinstance(refused.value, UnknownKey)


def test_a_tampered_payload_fails_the_signature():
    head, _, signature = signed(claims()).split(".")
    forged = b64(json.dumps(claims(sub="someone-else")).encode())
    with pytest.raises(Rejected):
        identity(f"{head}.{forged}.{signature}", JWKS, CLIENT, "n0", NOW)


def test_an_unknown_key_is_read_afresh_once_and_still_refused_when_openai_does_not_hold_it(client, openai):
    openai.answer(ENTRY["jwks_url"], body=JWKS)
    token = signed(claims(), {"alg": "RS256", "kid": "k9"})
    with pytest.raises(UnknownKey):
        identity(token, client.keys(), CLIENT, "n0", NOW)
    with pytest.raises(UnknownKey):
        identity(token, client.keys(fresh=True), CLIENT, "n0", NOW)
    assert [str(request.url) for request in openai.requests] == [ENTRY["jwks_url"]] * 2


def test_a_rotated_key_is_found_on_the_fresh_read(client, openai):
    rotated = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    openai.answer(ENTRY["jwks_url"], body=JWKS)
    old = client.keys()
    openai.answer(ENTRY["jwks_url"], body={"keys": [*JWKS["keys"], jwk(rotated, "k2")]})
    token = signed(claims(), {"alg": "RS256", "kid": "k2"}, key=rotated)
    with pytest.raises(UnknownKey):
        identity(token, old, CLIENT, "n0", NOW)
    assert identity(token, client.keys(fresh=True), CLIENT, "n0", NOW).subject == "user-1"


def test_the_keys_are_kept_for_an_hour_and_then_read_again(client, openai, clock):
    openai.answer(ENTRY["jwks_url"], body=JWKS)
    client.keys()
    clock[0] += 3599
    client.keys()
    assert len(openai.requests) == 1
    clock[0] += 1
    client.keys()
    assert len(openai.requests) == 2
    openai.answer(ENTRY["jwks_url"], body={"keys": "none"})
    with pytest.raises(Unreachable):
        client.keys(fresh=True)


# The model list


def test_the_model_list_keeps_only_listed_models_in_openais_order(client, openai):
    openai.answer(
        "https://api.example/v1/models",
        body={
            "models": [
                {"slug": "gpt-b", "display_name": "GPT B", "visibility": "list"},
                {"slug": "gpt-hidden", "display_name": "Hidden", "visibility": "hide"},
                {"slug": "gpt-a", "display_name": "GPT A", "visibility": "list"},
                {"display_name": "No slug", "visibility": "list"},
                "not a model",
            ]
        },
    )
    assert client.models("access-secret") == [
        Listed("gpt-b", "GPT B", 0, None, ()),
        Listed("gpt-a", "GPT A", 0, None, ()),
    ]
    assert openai.requests[-1].headers["authorization"] == "Bearer access-secret"


def test_the_optional_model_fields_are_read_where_present_and_well_typed(client, openai):
    openai.answer(
        "https://api.example/v1/models",
        body={
            "models": [
                {
                    "slug": "gpt-full", "display_name": "Full", "visibility": "list", "context_window": 400000,
                    "input_modalities": ["text", "image"],
                    "supported_reasoning_levels": [{"effort": "low"}, {"effort": "xhigh"}, {"effort": "turbo"}],
                },
                {
                    "slug": "gpt-text", "display_name": "Text", "visibility": "list", "context_window": 128000,
                    "input_modalities": ["text"], "supported_reasoning_levels": ["none", "high", "minimal"],
                },
                {
                    "slug": "gpt-odd", "visibility": "list", "context_window": -1,
                    "input_modalities": ["text", 3], "supported_reasoning_levels": [{"effort": "low"}, 5],
                },
                {"slug": "gpt-typed-wrong", "visibility": "list", "context_window": True,
                 "input_modalities": "image", "supported_reasoning_levels": "high"},
            ]
        },
    )
    assert client.models("access-secret") == [
        Listed("gpt-full", "Full", 400000, True, ("xhigh", "low")),
        Listed("gpt-text", "Text", 128000, False, ("high", "minimal", "none")),
        Listed("gpt-odd", "gpt-odd", 0, None, ()),
        Listed("gpt-typed-wrong", "gpt-typed-wrong", 0, None, ()),
    ]
    assert EFFORTS == ("max", "xhigh", "high", "medium", "low", "minimal", "none")


@pytest.mark.parametrize(("status", "kind"), [(401, Unusable), (403, Unusable), (500, Unreachable), (404, Unreachable)])
def test_a_refused_model_list_is_unusable_for_401_and_403_and_unreachable_otherwise(client, openai, status, kind):
    openai.answer("https://api.example/v1/models", status, {"error": {"message": "no", "type": "x", "param": None,
                                                                      "code": "invalid_api_key"}})
    with pytest.raises(kind) as failed:
        client.models("access-secret")
    assert "access-secret" not in failed.value.message


# Secrets


def test_tokens_and_attempts_keep_their_secrets_out_of_repr():
    tokens = Tokens("access-secret", "refresh-secret", "id-secret", "openid", 3600)
    shown = repr(tokens) + str(tokens)
    assert not {"access-secret", "refresh-secret", "id-secret"} & set(shown.replace("'", " ").split())
    assert "access-secret" not in shown and "refresh-secret" not in shown and "id-secret" not in shown
    assert "openid" in shown and "3600" in shown
    tried = Attempt("verifier-secret", "state-secret", "nonce-secret", "urn:uuid:host", NOW)
    shown = repr(tried)
    assert "verifier-secret" not in shown and "state-secret" not in shown and "nonce-secret" not in shown
    assert "urn:uuid:host" in shown


def test_a_client_made_here_closes_its_own_http_client_and_leaves_a_passed_one_open(openai):
    own = ChatGPT(ENTRY)
    own.close()
    assert own.http.is_closed
    passed = httpx.Client(transport=httpx.MockTransport(openai))
    ChatGPT(ENTRY, http=passed).close()
    assert not passed.is_closed
    assert ChatGPT(ENTRY, http=passed).authorize_url == ENTRY["authorize_url"]
