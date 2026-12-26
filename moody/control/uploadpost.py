# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Upload-Post: the service through which a project posts to Instagram, TikTok, YouTube, and X.

Upload-Post (`API_URL`) holds the platforms' sign-ins and posts with them; the
control plane reaches it with the deployment's API key (`Authorization:
Apikey`), which never leaves the control plane. Each Moody project is one
Upload-Post *profile*, named from the project's id (`profile_name`) and made
the first time the project connects one of these networks
(`UploadPost.ensure_profile`), so the accounts signed in to on it are that
project's alone and nothing the page or the model writes names another
profile. A profile holds one account of each platform.

A person connects an account on Upload-Post's own page (`UploadPost.connect_url`),
a link good for 48 hours that Upload-Post makes for one profile and the
platforms it is asked for, and that sends the person back to the page they
left. What is connected is read from the profile (`UploadPost.accounts`): an
entry per platform, an object for a connected account and an empty string or
nothing for none. `preserve_settings` is never sent beside the page's other
settings, which Upload-Post refuses (`preserve_settings_conflict`).

A post (`UploadPost.publish`) is one upload of the kind `check_post` tells from
its files: a video (`/api/upload`) or images (`/api/upload_photos`) as a
multipart form, or text alone (`/api/upload_text`, X's alone of these networks),
each with `async_upload` so Upload-Post answers at once with a request id; its status (`/api/uploadposts/status`) is then read
every `POLL_SECONDS` until it is `completed` or `failed`, or `WAIT_SECONDS`
have gone by, when the post is reported as still publishing rather than as a
failure. A short upload may be answered at once instead, with each platform's
result. The fields each network reads (`post_fields`) follow Upload-Post's
documentation: YouTube's title and description and `privacyStatus`, TikTok's
caption as `title` on a video and `tiktok_description` beside a short `title`
on images, with `privacy_level` sent only for a private post (a video without
one keeps the account's own default), Instagram's caption as `description`, and
X's post as `title`, which X reads as the post's text on every kind of upload.

An X post is one post of up to `X_TEXT_MOST` characters. Upload-Post splits
longer text into a thread of its own accord, and publishes it as one long post
for X Premium (`x_long_text_as_post`), which is never sent: a longer text is
refused with its count instead, so what the person approved is what goes out.
The count is the text's length in code points, where X weighs some characters
(most emoji and CJK) as two and a link as 23; and Upload-Post strips links from
X posts unless the deployment's plan has its X Links add-on, so a post's links
may not appear.

What a post did is read from `/api/uploadposts/post-analytics/{request_id}`, filtered to the one network
(`UploadPost.post_analytics`), or, for a post with no request id, from the same path with `?platform_post_id=` and
the profile. Upload-Post asks the platform live, caches the answer for 5 minutes, and allows 100 such reads in 5
minutes (a 429 past that). A post it does not know yet, or has not published yet, is no error: a TikTok draft has no
post id until its creator publishes it, and a network that would not give its figures says so in
`post_metrics_error` beside the ids.

Upload-Post's refusals come back as `UploadPostError` with its status, what it
said (its `message` or `error`, never the advice it appends for agents), and
its `error_code` where it gave one; an answer that is not JSON is a 502.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, NamedTuple
from urllib.parse import quote

import httpx

API_URL = "https://api.upload-post.com/api"
# The networks Upload-Post connects for Moody, by the id Moody and Upload-Post both give them, and their names
INSTAGRAM, TIKTOK, YOUTUBE, X = "instagram", "tiktok", "youtube", "x"
TITLES = {INSTAGRAM: "Instagram", TIKTOK: "TikTok", YOUTUBE: "YouTube", X: "X"}
NETWORKS = tuple(TITLES)
# How a social of these networks is connected, as the database's `social_accounts.via` takes it
VIA = "upload-post"
# The prefix of a project's profile name, before the project's id
PROFILE_PREFIX = "moody-"
# How long one request may take: a post's files go up in it
REQUEST_SECONDS = 600.0
# A read of a post's status or analytics, which nothing but the answer waits on
READ_SECONDS = 10.0
# How often a post's status is read, and how long the tool waits for it before saying it is still publishing
POLL_SECONDS = 5.0
WAIT_SECONDS = 180.0
# The statuses of a post that is still on its way, and of one that is done, as Upload-Post reports them
PENDING = frozenset({"pending", "queued", "processing", "in_progress"})
DONE = frozenset({"completed", "failed"})
# What one post reads of its files in all. The tool runs in the agent's worker (2 GiB, `app.AGENT_TURN_MEMORY_MB`),
# whose own program peaks near 760 MiB; this leaves room for the files and a copy of them as the form is sent, and
# takes any file the library keeps (`service.MEDIA_LIMIT_BYTES`, 200 MB)
UPLOAD_MOST_BYTES = 300 * 1024 * 1024
# The longest handle kept, as the database takes it
HANDLE_MOST = 100
# The longest title YouTube takes, and its description
TITLE_MOST = 100
YOUTUBE_TEXT_MOST = 5000
# The longest caption Instagram and a TikTok video take, a TikTok photo post's title, and its description
CAPTION_MOST = 2200
TIKTOK_PHOTO_TITLE_MOST = 90
TIKTOK_PHOTO_TEXT_MOST = 4000
# The longest X post, one post rather than a thread
X_TEXT_MOST = 280
# The most images one post carries on each network that takes images; X puts more than four in a thread
IMAGES_MOST = {INSTAGRAM: 10, TIKTOK: 35, X: 4}
# The files each network takes, by extension: videos everywhere, and images where a network posts them
VIDEO_EXTENSIONS = frozenset({".mp4", ".mov", ".m4v", ".webm"})
IMAGE_EXTENSIONS = {
    INSTAGRAM: frozenset({".jpg", ".jpeg", ".png", ".webp"}),
    TIKTOK: frozenset({".jpg", ".jpeg", ".webp"}),
    X: frozenset({".jpg", ".jpeg", ".png", ".gif", ".webp"}),
}
# The kinds of post, by what they carry, and the endpoint each goes to
VIDEO, PHOTOS, TEXT = "video", "photos", "text"
ENDPOINTS = {VIDEO: "/upload", PHOTOS: "/upload_photos", TEXT: "/upload_text"}
# The privacy a post may ask for, and what each network calls it; Instagram and X have none
PRIVACIES = ("public", "unlisted", "private")
TIKTOK_PRIVATE = "SELF_ONLY"
# What Upload-Post says of a profile the plan has no room for
PROFILE_LIMIT = "PROFILE_LIMIT_REACHED"
# What Upload-Post says of an X post past the account's daily limit, or past the plan's daily X allowance: nothing
# was sent; and of one X did not confirm, which may have gone out and is never sent again
X_DAILY_LIMIT = frozenset({"x_daily_write_limit", "x_daily_budget_reached"})
X_UNKNOWN_OUTCOME = frozenset({"x_unknown_outcome", "x_write_outcome_unknown"})

log = logging.getLogger("socials")


class UploadPostError(Exception):
    """A request Upload-Post refused or did not answer as it should, with its status, what it said, and its code."""

    def __init__(self, status: int, message: str, code: str = "") -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code


class MaybePosted(UploadPostError):
    """A post Upload-Post may have taken, though nothing says what came of it, so it is not to be sent again unchecked.

    The upload's own request failed in a way that leaves that open (no answer
    once it was sent, a 5xx, or an answer that says neither), or the network
    did not confirm it (`X_UNKNOWN_OUTCOME`). A request that never reached
    Upload-Post, and one it refused, are not this.
    """


@dataclass(frozen=True)
class Account:
    """One account connected on a profile, as Upload-Post reports it.

    `external_id` is the platform's own id of the account (Upload-Post's
    `username`), and `handle` its public name as Upload-Post gave it (empty
    where it did not), which keeps a YouTube handle's `@` (`profile_url`).
    """

    network: str
    external_id: str
    handle: str
    display_name: str
    needs_reconnect: bool


class Upload(NamedTuple):
    """A file a post carries: its name, its bytes, and its media type."""

    name: str
    data: bytes
    media_type: str


@dataclass(frozen=True)
class PostAnalytics:
    """What Upload-Post says of one post on one network.

    `post_metrics` is the network's own object, `None` where it gave none,
    and `error` why (`post_metrics_error`). `failed` is why the network did
    not publish the post, empty for one that it did or has not yet.
    `original_publish_id` is TikTok's id of the upload, which a draft has
    before it has a post id.
    """

    platform_post_id: str
    url: str | None
    post_metrics: dict[str, Any] | None
    error: str
    failed: str
    original_publish_id: str


@dataclass(frozen=True)
class Published:
    """What came of a post: its link where Upload-Post gave one, whether it is still publishing, and its request id."""

    url: str | None
    pending: bool
    request_id: str


def profile_name(project_id: str) -> str:
    """The Upload-Post profile of a project: its id behind `PROFILE_PREFIX`, in the letters Upload-Post allows."""
    return f"{PROFILE_PREFIX}{project_id}"


def is_video(name: str) -> bool:
    """Whether a file is a video Upload-Post posts, by its extension."""
    return PurePosixPath(name).suffix.lower() in VIDEO_EXTENSIONS


def is_image(network: str, name: str) -> bool:
    """Whether a file is an image the network posts, by its extension."""
    return PurePosixPath(name).suffix.lower() in IMAGE_EXTENSIONS.get(network, frozenset())


def profile_url(network: str, handle: str) -> str | None:
    """The address of an account's public profile, from its handle as Upload-Post gave it; nothing where it cannot be told.

    Instagram's, TikTok's, and X's follow from the handle. A YouTube channel's
    follows only from a handle Upload-Post gave with its `@`, since a channel
    is otherwise named by its title, which is no address.
    """
    handle = handle.strip()
    bare = handle.removeprefix("@")
    if not bare or any(character in bare for character in "/?#& "):
        return None
    if network == INSTAGRAM:
        return f"https://www.instagram.com/{bare}/"
    if network == TIKTOK:
        return f"https://www.tiktok.com/@{bare}"
    if network == X:
        return f"https://x.com/{bare}"
    if network == YOUTUBE and handle.startswith("@"):
        return f"https://www.youtube.com/{handle}"
    return None


def check_post(network: str, files: list[str], text: str, title: str, privacy: str) -> str:
    """Refuse a post the network would, by its files' names, before any file is read; the kind of post it is.

    YouTube takes one video and a title. Instagram, TikTok, and X take one
    video, or images of the kinds each posts, up to `IMAGES_MOST`; a video and
    images together are not one post. X alone takes text with no file, and
    has no title: its post is the text (`post_fields`), so a title given
    there is refused rather than dropped unseen. Instagram and X have no
    privacy, and TikTok no unlisted post.

    Returns:
        `VIDEO`, `PHOTOS`, or `TEXT`, which says the endpoint the post goes to.

    Raises:
        ValueError: what is wrong with the post, in words the agent acts on.
    """
    name = TITLES[network]
    if privacy not in PRIVACIES:
        raise ValueError(f"privacy is one of {', '.join(PRIVACIES)}.")
    if network in (INSTAGRAM, X) and privacy != "public":
        raise ValueError(f"{name} posts are public; it has no unlisted or private post.")
    if network == TIKTOK and privacy == "unlisted":
        raise ValueError("TikTok has no unlisted post: post it public, or private (only the account sees it).")
    if network == X and title.strip():
        raise ValueError("X has no title: put the post's words in text.")
    if not files and network != X:
        raise ValueError(f"A {name} post carries a video{'' if network == YOUTUBE else ' or images'}: give its files.")
    if not files and not text.strip():
        raise ValueError("An X post of text alone needs its words: give text.")
    videos = [one for one in files if is_video(one)]
    if network == YOUTUBE:
        if len(files) != 1 or not videos:
            raise ValueError("A YouTube post is one video (MP4, MOV, M4V, or WebM).")
        if not title.strip():
            raise ValueError("A YouTube video needs a title: give title, up to 100 characters.")
    elif videos:
        if len(files) != 1:
            raise ValueError(f"A {name} post is one video, or images alone: post the video by itself.")
    elif files:
        wrong = [one for one in files if not is_image(network, one)]
        if wrong:
            kinds = ", ".join(sorted(extension.lstrip(".").upper() for extension in IMAGE_EXTENSIONS[network]))
            raise ValueError(f"{name} takes a video (MP4, MOV, M4V, or WebM) or images ({kinds}); not {', '.join(wrong)}.")
        if len(files) > IMAGES_MOST[network]:
            raise ValueError(f"A {name} post carries up to {IMAGES_MOST[network]} images; this has {len(files)}.")
    if len(title) > TITLE_MOST or (network == TIKTOK and not videos and len(title) > TIKTOK_PHOTO_TITLE_MOST):
        most = TIKTOK_PHOTO_TITLE_MOST if network == TIKTOK and not videos else TITLE_MOST
        raise ValueError(f"The title holds {most} characters here; this has {len(title)}.")
    if network == X and len(text) > X_TEXT_MOST:
        raise ValueError(f"An X post holds {X_TEXT_MOST} characters; this has {len(text):,}. Shorten it to one post.")
    most = YOUTUBE_TEXT_MOST if network == YOUTUBE else TIKTOK_PHOTO_TEXT_MOST if network == TIKTOK and not videos else CAPTION_MOST
    if len(text) > most:
        raise ValueError(f"A {name} {'description' if network == YOUTUBE else 'caption'} holds {most:,} characters; this has {len(text):,}.")
    return VIDEO if videos else PHOTOS if files else TEXT


def post_fields(network: str, kind: str, text: str, title: str, privacy: str) -> dict[str, str]:
    """The form fields a post sends beside its files, as Upload-Post reads them for the network (the module's docblock)."""
    if network == YOUTUBE:
        return {"title": title, "description": text or title, "privacyStatus": privacy}
    if network == INSTAGRAM:
        fields = {"description": text}
        return {**fields, "title": title} if title else fields
    if network == X:
        return {"title": text} if text else {}
    fields = {"title": text or title} if kind == VIDEO else {"tiktok_description": text, **({"title": title} if title else {})}
    return {**fields, "privacy_level": TIKTOK_PRIVATE} if privacy == "private" else fields


def _refusal(response: httpx.Response, service: str = "Upload-Post") -> UploadPostError:
    """What a refusal of Upload-Post's says, from its JSON where it gave one."""
    said, code = "", ""
    try:
        body = response.json()
        if isinstance(body, dict):
            found = body.get("message") or body.get("error") or body.get("detail") or ""
            said = found if isinstance(found, str) else ""
            code = str(body.get("error_code") or "")
    except (ValueError, RecursionError):
        pass
    return UploadPostError(response.status_code, said or response.reason_phrase or f"{service} refused the request.", code)


def _answer(response: httpx.Response) -> dict[str, Any]:
    """The JSON object of an answer of Upload-Post's that succeeded.

    Raises:
        UploadPostError: 502 where the answer is not a JSON object, as a proxy's page in Upload-Post's place is not.
    """
    try:
        body = response.json()
    except (ValueError, RecursionError) as error:
        raise UploadPostError(502, "Upload-Post answered with something other than JSON.") from error
    if not isinstance(body, dict):
        raise UploadPostError(502, "Upload-Post answered with something other than an object.")
    return body


def _account(network: str, found: Any) -> Account | None:
    """An account from a profile's entry for a platform; nothing for an entry that is not a connected account."""
    if not isinstance(found, dict):
        return None
    external_id = found.get("username")
    if not isinstance(external_id, str) or not external_id:
        return None
    handle = found.get("handle") if isinstance(found.get("handle"), str) else ""
    shown = found.get("display_name") if isinstance(found.get("display_name"), str) else ""
    return Account(
        network=network,
        external_id=external_id,
        handle=handle.strip()[:HANDLE_MOST],
        display_name=" ".join(shown.split()),
        needs_reconnect=found.get("reauth_required") is True,
    )


def _says(result: Any) -> bool:
    """Whether a platform's result says what came of the post: that it succeeded, failed, or was skipped."""
    return isinstance(result, dict) and (isinstance(result.get("success"), bool) or result.get("skipped") is True)


def _link(result: dict[str, Any]) -> str | None:
    """A platform result's link to the post, where it gave one as an address."""
    for key in ("url", "post_url"):
        found = result.get(key)
        if isinstance(found, str) and found.startswith("https://"):
            return found
    return None


class UploadPost:
    """Upload-Post's API, as far as a social reaches it: a project's profile, its connect page, its accounts, and posts.

    `transport` stands in for the network, and `sleep` and `clock` for the
    wait between reads of a post's status, which is how the tests answer as
    Upload-Post does without waiting.
    """

    def __init__(
        self,
        api_key: str,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.http = httpx.Client(
            base_url=API_URL, timeout=REQUEST_SECONDS, transport=transport, headers={"Authorization": f"Apikey {api_key}"}
        )
        self.sleep = sleep
        self.clock = clock

    def _sent(self, response: httpx.Response) -> dict[str, Any]:
        """An answer's JSON, or Upload-Post's refusal raised."""
        if response.is_error:
            raise _refusal(response)
        return _answer(response)

    def ensure_profile(self, username: str, display_name: str) -> None:
        """Make a profile where there is none yet; one Upload-Post has already (409) is the project's.

        Raises:
            UploadPostError: Upload-Post's refusal, 403 with `PROFILE_LIMIT` where the plan has no profile left.
            httpx.HTTPError: Upload-Post did not answer.
        """
        response = self.http.post("/uploadposts/users", json={"username": username, "display_name": display_name})
        if response.status_code == 409:
            return
        self._sent(response)

    def connect_url(
        self, username: str, network: str, redirect_url: str, title: str, description: str, button: str
    ) -> str:
        """The address of Upload-Post's page, good for 48 hours, that connects one network to a profile.

        Raises:
            UploadPostError: Upload-Post's refusal, or 502 for an answer without the address.
            httpx.HTTPError: Upload-Post did not answer.
        """
        made = self._sent(
            self.http.post(
                "/uploadposts/users/generate-jwt",
                json={
                    "username": username,
                    "platforms": [network],
                    "redirect_url": redirect_url,
                    "connect_title": title,
                    "connect_description": description,
                    "redirect_button_text": button,
                    "show_calendar": False,
                },
            )
        )
        url = made.get("access_url")
        if not isinstance(url, str) or not url.startswith("https://"):
            raise UploadPostError(502, "Upload-Post did not give the page to connect on.")
        return url

    def accounts(self, username: str) -> dict[str, Account]:
        """The accounts connected on a profile, by network, of the networks Moody connects; none for a profile not made yet.

        Raises:
            UploadPostError: Upload-Post's refusal other than 404, or 502 for an answer that is not a profile.
            httpx.HTTPError: Upload-Post did not answer.
        """
        response = self.http.get(f"/uploadposts/users/{username}")
        if response.status_code == 404:
            return {}
        profile = self._sent(response).get("profile")
        if not isinstance(profile, dict):
            raise UploadPostError(502, "Upload-Post did not describe the profile.")
        found = profile.get("social_accounts")
        found = found if isinstance(found, dict) else {}
        accounts = {network: _account(network, found.get(network)) for network in NETWORKS}
        return {network: account for network, account in accounts.items() if account is not None}

    def disconnect(self, username: str, network: str) -> None:
        """Disconnect a network's account from a profile; one not connected there is gone already.

        Raises:
            UploadPostError: any other refusal.
            httpx.HTTPError: Upload-Post did not answer.
        """
        response = self.http.request(
            "DELETE", "/uploadposts/users/social", json={"profile_username": username, "social_platform": network}
        )
        if response.is_error and response.status_code != 404:
            raise _refusal(response)

    def delete_profile(self, username: str) -> None:
        """Delete a profile and the accounts connected on it; one Upload-Post does not have is gone already.

        Raises:
            UploadPostError: any other refusal.
            httpx.HTTPError: Upload-Post did not answer.
        """
        response = self.http.request("DELETE", "/uploadposts/users", json={"username": username})
        if response.is_error and response.status_code != 404:
            raise _refusal(response)

    def post_analytics(
        self, username: str, network: str, request_id: str = "", platform_post_id: str = ""
    ) -> PostAnalytics | None:
        """What a post did on one network, by its upload's request id, else by the platform's id of it.

        Returns:
            Nothing for a post Upload-Post does not know yet (404), has no
            entry for on this network yet, or was given neither id.

        Raises:
            UploadPostError: Upload-Post's refusal, 429 past its reads in 5 minutes, or 502 for an answer that is not one.
            httpx.HTTPError: Upload-Post did not answer.
        """
        if request_id:
            response = self.http.get(
                f"/uploadposts/post-analytics/{quote(request_id, safe='')}", params={"platform": network}, timeout=READ_SECONDS
            )
        elif platform_post_id:
            response = self.http.get(
                "/uploadposts/post-analytics",
                params={"platform_post_id": platform_post_id, "platform": network, "user": username},
                timeout=READ_SECONDS,
            )
        else:
            return None
        if response.status_code == 404:
            return None
        platforms = self._sent(response).get("platforms")
        found = platforms.get(network) if isinstance(platforms, dict) else None
        if not isinstance(found, dict):
            return None

        def said(key: str) -> str:
            value = found.get(key)
            text = value if isinstance(value, str) else str(value) if isinstance(value, int) else ""
            return text.replace("\0", "")

        url = found.get("post_url")
        metrics = found.get("post_metrics")
        return PostAnalytics(
            platform_post_id=said("platform_post_id")[:200],
            url=url[:2000] if isinstance(url, str) and url.startswith("https://") and "/@_/" not in url and "\0" not in url else None,
            post_metrics=metrics if isinstance(metrics, dict) else None,
            error=said("post_metrics_error")[:500],
            failed=said("error_message")[:500] if found.get("success") is False else "",
            original_publish_id=said("original_publish_id")[:200],
        )

    def publish(self, username: str, network: str, files: list[Upload], fields: dict[str, str], kind: str) -> Published:
        """Post to a profile's account of one network, and wait up to `WAIT_SECONDS` for what came of it.

        `kind` is what `check_post` said of the post: a video and images go up
        in a multipart form, and text alone as the form's fields.

        Once Upload-Post has taken the upload and given its request id, only the
        network's own refusal is raised: a status that cannot be read leaves
        the post pending under that id, to be settled by a later read.

        Raises:
            UploadPostError: Upload-Post's refusal of the upload, or the network's refusal of the post (502, what it
                said, and its `error_code`).
            MaybePosted: the post may be out though nothing says so (its own docblock).
            httpx.HTTPError: the upload never reached Upload-Post.
        """
        form = {"user": username, "platform[]": network, "async_upload": "true", **fields}
        try:
            if kind == TEXT:
                sent = self.http.post(ENDPOINTS[TEXT], data=form)
            else:
                parts = (
                    [("video", (files[0].name, files[0].data, files[0].media_type))]
                    if kind == VIDEO
                    else [("photos[]", (one.name, one.data, one.media_type)) for one in files]
                )
                sent = self.http.post(ENDPOINTS[kind], data=form, files=parts)
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout):
            raise
        except httpx.HTTPError as error:
            raise MaybePosted(502, "Upload-Post did not answer after the post was sent.") from error
        if sent.is_error and sent.status_code < 500:
            raise _refusal(sent)
        if sent.is_error:
            refused = _refusal(sent)
            raise MaybePosted(refused.status, refused.message, refused.code)
        try:
            answered = _answer(sent)
        except UploadPostError as error:
            raise MaybePosted(error.status, error.message) from error
        request_id = answered.get("request_id")
        request_id = request_id if isinstance(request_id, str) else ""
        results = answered.get("results")
        if isinstance(results, dict) and _says(results.get(network)):
            return Published(self._outcome(network, results[network]), False, request_id)
        if not request_id:
            raise MaybePosted(502, "Upload-Post did not say what came of the post.")
        return self.wait(request_id, network)

    def result_of(self, request_id: str, network: str) -> dict[str, Any] | None:
        """One read of a post's status: the network's result once the upload is done, else nothing.

        A result says `success`. An upload that failed with no entry for the
        network answers one that says it did not succeed, with Upload-Post's
        words.

        Raises:
            UploadPostError: Upload-Post's refusal of the read, or an answer that is not one.
            httpx.HTTPError: Upload-Post did not answer.
        """
        response = self.http.get("/uploadposts/status", params={"request_id": request_id}, timeout=READ_SECONDS)
        if response.status_code == 404:
            return None
        status = self._sent(response)
        state = str(status.get("status") or "")
        if state not in DONE:
            return None
        results = status.get("results") if isinstance(status.get("results"), list) else []
        mine = next((one for one in results if isinstance(one, dict) and one.get("platform") == network), None)
        if mine is None and state == "failed":
            said = status.get("message") or f"Upload-Post did not post it to {TITLES[network]}."
            return {"success": False, "error": str(said)}
        return mine if _says(mine) else None

    def wait(self, request_id: str, network: str) -> Published:
        """Read a post's status every `POLL_SECONDS` until it is done or `WAIT_SECONDS` have gone by.

        A read that fails is read again until then, and what never reads is a
        post still publishing.

        Raises:
            UploadPostError: the network's refusal of the post.
            MaybePosted: the network did not confirm it (`X_UNKNOWN_OUTCOME`).
        """
        until = self.clock() + WAIT_SECONDS
        while True:
            try:
                mine = self.result_of(request_id, network)
            except (UploadPostError, httpx.HTTPError, ValueError, RecursionError) as error:
                log.warning("the status of upload %s could not be read: %s", request_id, error)
                mine = None
            if mine is not None:
                return Published(self._outcome(network, mine), False, request_id)
            if self.clock() + POLL_SECONDS > until:
                return Published(None, True, request_id)
            self.sleep(POLL_SECONDS)

    @staticmethod
    def _outcome(network: str, result: Any) -> str | None:
        """The link of a platform's result that succeeded, or its refusal raised."""
        if not isinstance(result, dict):
            raise UploadPostError(502, f"Upload-Post did not say what came of the post to {TITLES[network]}.")
        if result.get("success") is not True or result.get("skipped") is True:
            said = result.get("error") or result.get("message") or f"{TITLES[network]} did not take the post."
            code = str(result.get("error_code") or "")
            refused = MaybePosted if code in X_UNKNOWN_OUTCOME else UploadPostError
            raise refused(502, f"{TITLES[network]} refused the post: {said}", code)
        return _link(result)
