# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Upload-Post: the service through which a project posts to Instagram, TikTok, and YouTube.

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

A post (`UploadPost.publish`) is one multipart upload, a video (`/api/upload`)
or images (`/api/upload_photos`), with `async_upload` so Upload-Post answers at
once with a request id; its status (`/api/uploadposts/status`) is then read
every `POLL_SECONDS` until it is `completed` or `failed`, or `WAIT_SECONDS`
have gone by, when the post is reported as still publishing rather than as a
failure. A short upload may be answered at once instead, with each platform's
result. The fields each network reads (`post_fields`) follow Upload-Post's
documentation: YouTube's title and description and `privacyStatus`, TikTok's
caption as `title` on a video and `tiktok_description` beside a short `title`
on images, with `privacy_level` sent only for a private post (a video without
one keeps the account's own default), and Instagram's caption as `description`.

Upload-Post's refusals come back as `UploadPostError` with its status, what it
said (its `message` or `error`, never the advice it appends for agents), and
its `error_code` where it gave one; an answer that is not JSON is a 502.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, NamedTuple

import httpx

API_URL = "https://api.upload-post.com/api"
# The networks Upload-Post connects for Moody, by the id Moody and Upload-Post both give them, and their names
INSTAGRAM, TIKTOK, YOUTUBE = "instagram", "tiktok", "youtube"
TITLES = {INSTAGRAM: "Instagram", TIKTOK: "TikTok", YOUTUBE: "YouTube"}
NETWORKS = tuple(TITLES)
# How a social of these networks is connected, as the database's `social_accounts.via` takes it
VIA = "upload-post"
# The prefix of a project's profile name, before the project's id
PROFILE_PREFIX = "moody-"
# How long one request may take: a post's files go up in it
REQUEST_SECONDS = 600.0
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
# The most images one post carries on each network that takes images
IMAGES_MOST = {INSTAGRAM: 10, TIKTOK: 35}
# The files each network takes, by extension: videos everywhere, and images where a network posts them
VIDEO_EXTENSIONS = frozenset({".mp4", ".mov", ".m4v", ".webm"})
IMAGE_EXTENSIONS = {INSTAGRAM: frozenset({".jpg", ".jpeg", ".png", ".webp"}), TIKTOK: frozenset({".jpg", ".jpeg", ".webp"})}
# The privacy a post may ask for, and what each network calls it; Instagram has none
PRIVACIES = ("public", "unlisted", "private")
TIKTOK_PRIVATE = "SELF_ONLY"
# What Upload-Post says of a profile the plan has no room for
PROFILE_LIMIT = "PROFILE_LIMIT_REACHED"


class UploadPostError(Exception):
    """A request Upload-Post refused or did not answer as it should, with its status, what it said, and its code."""

    def __init__(self, status: int, message: str, code: str = "") -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code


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

    Instagram's and TikTok's follow from the handle. A YouTube channel's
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
    if network == YOUTUBE and handle.startswith("@"):
        return f"https://www.youtube.com/{handle}"
    return None


def check_post(network: str, files: list[str], text: str, title: str, privacy: str) -> bool:
    """Refuse a post the network would, by its files' names, before any file is read; whether it is a video.

    YouTube takes one video and a title. Instagram and TikTok take one video,
    or images of the kinds each posts, up to `IMAGES_MOST`; a video and
    images together are not one post. Instagram has no privacy, and TikTok
    no unlisted post.

    Raises:
        ValueError: what is wrong with the post, in words the agent acts on.
    """
    name = TITLES[network]
    if privacy not in PRIVACIES:
        raise ValueError(f"privacy is one of {', '.join(PRIVACIES)}.")
    if network == INSTAGRAM and privacy != "public":
        raise ValueError("Instagram posts are public; it has no unlisted or private post.")
    if network == TIKTOK and privacy == "unlisted":
        raise ValueError("TikTok has no unlisted post: post it public, or private (only the account sees it).")
    if not files:
        raise ValueError(f"A {name} post carries a video{'' if network == YOUTUBE else ' or images'}: give its files.")
    videos = [one for one in files if is_video(one)]
    if network == YOUTUBE:
        if len(files) != 1 or not videos:
            raise ValueError("A YouTube post is one video (MP4, MOV, M4V, or WebM).")
        if not title.strip():
            raise ValueError("A YouTube video needs a title: give title, up to 100 characters.")
    elif videos:
        if len(files) != 1:
            raise ValueError(f"A {name} post is one video, or images alone: post the video by itself.")
    else:
        wrong = [one for one in files if not is_image(network, one)]
        if wrong:
            kinds = ", ".join(sorted(extension.lstrip(".").upper() for extension in IMAGE_EXTENSIONS[network]))
            raise ValueError(f"{name} takes a video (MP4, MOV, M4V, or WebM) or images ({kinds}); not {', '.join(wrong)}.")
        if len(files) > IMAGES_MOST[network]:
            raise ValueError(f"A {name} post carries up to {IMAGES_MOST[network]} images; this has {len(files)}.")
    if len(title) > TITLE_MOST or (network == TIKTOK and not videos and len(title) > TIKTOK_PHOTO_TITLE_MOST):
        most = TIKTOK_PHOTO_TITLE_MOST if network == TIKTOK and not videos else TITLE_MOST
        raise ValueError(f"The title holds {most} characters here; this has {len(title)}.")
    most = YOUTUBE_TEXT_MOST if network == YOUTUBE else TIKTOK_PHOTO_TEXT_MOST if network == TIKTOK and not videos else CAPTION_MOST
    if len(text) > most:
        raise ValueError(f"A {name} {'description' if network == YOUTUBE else 'caption'} holds {most:,} characters; this has {len(text):,}.")
    return bool(videos)


def post_fields(network: str, video: bool, text: str, title: str, privacy: str) -> dict[str, str]:
    """The form fields a post sends beside its files, as Upload-Post reads them for the network (the module's docblock)."""
    if network == YOUTUBE:
        return {"title": title, "description": text or title, "privacyStatus": privacy}
    if network == INSTAGRAM:
        fields = {"description": text}
        return {**fields, "title": title} if title else fields
    fields = {"title": text or title} if video else {"tiktok_description": text, **({"title": title} if title else {})}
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
    except ValueError:
        pass
    return UploadPostError(response.status_code, said or response.reason_phrase or f"{service} refused the request.", code)


def _answer(response: httpx.Response) -> dict[str, Any]:
    """The JSON object of an answer of Upload-Post's that succeeded.

    Raises:
        UploadPostError: 502 where the answer is not a JSON object, as a proxy's page in Upload-Post's place is not.
    """
    try:
        body = response.json()
    except ValueError as error:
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

    def publish(self, username: str, network: str, files: list[Upload], fields: dict[str, str], video: bool) -> Published:
        """Post files to a profile's account of one network, and wait up to `WAIT_SECONDS` for what came of it.

        Raises:
            UploadPostError: Upload-Post's refusal of the upload, 502 for the network's refusal of the post (what it
                said, and its `error_code`), or 502 for an answer that is neither.
            httpx.HTTPError: Upload-Post did not answer.
        """
        form = {"user": username, "platform[]": network, "async_upload": "true", **fields}
        parts = (
            [("video", (files[0].name, files[0].data, files[0].media_type))]
            if video
            else [("photos[]", (one.name, one.data, one.media_type)) for one in files]
        )
        answered = self._sent(self.http.post("/upload" if video else "/upload_photos", data=form, files=parts))
        results = answered.get("results")
        if isinstance(results, dict) and network in results:
            return Published(self._outcome(network, results[network]), False, str(answered.get("request_id") or ""))
        request_id = answered.get("request_id")
        if not isinstance(request_id, str) or not request_id:
            raise UploadPostError(502, "Upload-Post did not say what came of the post.")
        return self.wait(request_id, network)

    def wait(self, request_id: str, network: str) -> Published:
        """Read a post's status every `POLL_SECONDS` until it is done or `WAIT_SECONDS` have gone by.

        Raises:
            UploadPostError: as `publish` does.
            httpx.HTTPError: Upload-Post did not answer.
        """
        until = self.clock() + WAIT_SECONDS
        while True:
            response = self.http.get("/uploadposts/status", params={"request_id": request_id})
            status = self._sent(response) if response.status_code != 404 else {"status": "pending"}
            state = str(status.get("status") or "")
            if state in DONE:
                results = status.get("results") if isinstance(status.get("results"), list) else []
                mine = next((one for one in results if isinstance(one, dict) and one.get("platform") == network), None)
                if mine is None:
                    said = str(status.get("message") or f"Upload-Post did not post it to {TITLES[network]}.")
                    raise UploadPostError(502, said)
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
            raise UploadPostError(502, f"{TITLES[network]} refused the post: {said}", str(result.get("error_code") or ""))
        return _link(result)
