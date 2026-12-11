# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The play site: every shared Unreal game's published build, served to anyone under its link's id.

An Unreal project's machine publishes the project for the browser as a folder
of static files, kept in its owner's directory of the workspace Volume
(`Sessions.publish_web`), and this site serves the live build of each shared
project at `/<share>/<path>`, `/<share>/` being its `index.html`. It is an ASGI
app built from two things (`create_site`): the folder the Volume is mounted at,
and a lookup from a link's id and the asking client's address to the build's
folder under it, or nothing. Tests run it against a temporary folder; the
`play` function of `app.py` runs it on the Volume, mounted read-only, with
`Reloading` as the lookup: from the live build's folder and the one before it
(`Sessions.shared_web`, cached and bounded per client like the play route), it
gives the live one where the container sees it, reloads the Volume where it
does not, and gives the one before while the new build has not reached the
container's view, so a new build never takes the link down. A file is opened,
read, and closed for each chunk rather than held open for a whole download, so
slow readers do not keep the Volume from reloading.

The site is an origin of its own, apart from the API and the site's pages, on
purpose: what it serves is each owner's own page and script. Every shared
Unreal game is served from this one origin, so one game's script can read and
write whatever any other game keeps in the browser here, including the Cache
Storage another game's service worker serves its files from, which can put one
owner's code into another game's page for a player who opened both. A service
worker cannot be registered over another game's folder: its script's path
bounds its scope, and the site never sends `Service-Worker-Allowed` to widen
it. Nothing of Moody's lives on this origin: no credential and no cookie. An
origin per link would close the gap between games, and needs a wildcard
domain.

What a request may reach is the point of this module, and is checked in this
order, before a byte is read:

- **The method.** GET and HEAD alone; any other is 405.
- **The health check.** `/healthz` answers 200 `ok`, never stored, with no
  lookup and no file read: an operator's check that an address (the custom
  domain `app.py` attaches) reaches the site.
- **The link.** The first part of the path is a link's id of the shape
  `GAME_SHARE` fixes, or 404 with no lookup; an id that plays no live build
  (unknown, stopped, not published yet) is 404, and a client past its lookups
  this minute is 429. `/<share>` redirects to `/<share>/`, so the page's
  relative links resolve inside its folder.
- **The file.** No part of the path may be empty (no directory is ever
  listed) or start with a dot (no dotfile, no `..`). The build's folder must be
  its own path with no link in it, under the Volume's top, so a symbolic link
  an owner planted on the way to their build does not lead into another
  owner's directory. The file's path is then canonicalized (`os.path.realpath`)
  and checked to start with the build's folder, so a link inside the build
  that points out of it is refused, and must be a regular file, opened without
  following a link and without blocking (a FIFO is refused, never waited on).

What it answers follows the rules Epic gives for hosting a staged web build.
Every answer carries `Cross-Origin-Resource-Policy: cross-origin`,
`X-Robots-Tag: noindex`, and `Referrer-Policy: no-referrer`; an HTML or
JavaScript answer also carries `Cross-Origin-Opener-Policy: same-origin` and
`Cross-Origin-Embedder-Policy: require-corp`, which the page's threads need.
Files are revalidated each time (`Cache-Control: no-cache`) by an `ETag` made
of the file's size and modification time, answered 304 when it matches. A
request with `Range` gets the raw bytes of that range (206, never a
`Content-Encoding`), or 416 where the range lies past the file; the page reads
ranges of its containers. A whole-file request whose `Accept-Encoding` takes
`br`, for a file with a `<file>.br` beside it, gets the `.br`'s bytes with
`Content-Encoding: br`; nothing is compressed here. Files of hundreds of
megabytes are streamed in `CHUNK`s, read in a worker thread.

**Epic's credits.** A link's own page (`/<share>/`, or its `index.html`) is
Epic's generated page, which a game made with Unreal Engine is offered on, so
it carries the two notices Epic's license asks of such a product: the
trademark notice naming the game, and the copyright notice through the current
year (`service.unreal_trademark`, `service.unreal_copyright`, the one copy of
their words on this side). The page is not rewritten on the Volume: the site
reads it (up to `CREDITED_LIMIT`; a bigger one is served as it is) and adds a
small closed "Credits" corner just before its `</body>` (`credited`), which
opens to the two notices and otherwise covers a corner the size of its word,
so the game's canvas and its scripts are left as Epic built them. That page is
answered whole, never from its `.br` sibling or as a range, with an entity tag
of what was sent, so a new year or a renamed game is a new page. The game's
name comes from `named`, which reads the same kept answer as the lookup.
"""

from __future__ import annotations

import hashlib
import html
import logging
import os
import re
import stat
import threading
import time
from pathlib import Path, PurePosixPath
from typing import Any, Awaitable, Callable

from anyio import to_thread

from service import GAME_SHARE, Refused, unreal_copyright, unreal_trademark

log = logging.getLogger(__name__)

Scope = dict[str, Any]
Receive = Callable[[], Awaitable[dict[str, Any]]]
Send = Callable[[dict[str, Any]], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]
# A link's id and the asking client's address, to the build's folder under the site's root, or nothing
Lookup = Callable[[str, str], str | None]
# A link's id and the asking client's address, to the name of the game its build is of, or nothing
Named = Callable[[str, str], str | None]
# A link's id and the asking client's address, to its live build's folder and the one before it or nothing, or nothing
Folders = Callable[[str, str], tuple[str, str | None] | None]

# What one read of a file sends at most
CHUNK = 1024 * 1024
# The page a link's own address opens
INDEX = "index.html"
# The path that answers `ok` with no lookup and no file, by which an operator checks that an address reaches the site
# (a custom domain, before players are sent to it); no link's id has its shape (`GAME_SHARE`)
HEALTH = "/healthz"
# The content type of each kind of file a build holds, by suffix; any other is `OCTETS`, which also covers the
# containers and data (`.ucas`, `.utoc`, `.pak`, `.bin`, `.data`) and a `.br` asked for by its own name
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".wasm": "application/wasm",
    ".json": "application/json",
    ".webmanifest": "application/manifest+json",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".svg": "image/svg+xml",
    ".css": "text/css",
    ".txt": "text/plain; charset=utf-8",
}
OCTETS = "application/octet-stream"
# The types a page's threads need cross-origin isolation on: its HTML and its scripts, the service worker's among them
ISOLATED = ("text/html", "text/javascript")
# The suffix of a file's Brotli-compressed sibling
BROTLI = ".br"
# The headers every answer carries
EVERY = (
    ("cross-origin-resource-policy", "cross-origin"),
    ("x-robots-tag", "noindex"),
    ("referrer-policy", "no-referrer"),
    ("x-content-type-options", "nosniff"),
)
# A request's single byte range: `bytes=first-last`, either end left out
RANGE = re.compile(r"bytes=(\d*)-(\d*)")
# The largest page the credits are added to; Epic's page is a few kilobytes
CREDITED_LIMIT = 1024 * 1024
# The corner a game's page carries Epic's credits in, closed until it is opened, at the bottom left
CREDITS = (
    '<details style="position:fixed;left:6px;bottom:6px;z-index:2147483647;max-width:min(34rem,calc(100vw - 12px));'
    "margin:0;padding:1px 6px;border-radius:4px;background:rgba(0,0,0,.55);color:#c8c8c8;"
    'font:10px/1.4 system-ui,sans-serif">'
    '<summary style="cursor:pointer">Credits</summary>'
    '<p style="margin:3px 0">{trademark}</p><p style="margin:0 0 3px">{copyright}</p></details>'
)
# How often a container reloads its view of the Volume at most, while a build it was asked for is not there yet
RELOAD_SECONDS = 5.0


class Reloading:
    """A lookup that gives a link's live build where the container sees it, else the build before it.

    A Volume mounted in a container shows what was committed when the
    container started or last reloaded, so a build published since is
    missing from it until a reload. Where the live build's folder is not
    there, the Volume is reloaded, at most once every `every` seconds across
    the container's requests; one that fails (the Volume refuses a reload
    while a file of it is open) is logged and tried again at a later
    request. Until the live build shows, the build before it is served where
    the container sees that one, so a link keeps playing through a publish.
    """

    def __init__(
        self, root: Path, find: Folders, reload: Callable[[], None], every: float = RELOAD_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.root = root
        self.find = find
        self.reload = reload
        self.every = every
        self.clock = clock
        # When the last reload was made, so the next waits `every` seconds
        self.last: float | None = None
        self.lock = threading.Lock()

    def __call__(self, share: str, client: str) -> str | None:
        found = self.find(share, client)
        if found is None:
            return None
        folder, previous = found
        if (self.root / folder).is_dir():
            return folder
        with self.lock:
            due = self.last is None or self.clock() - self.last >= self.every
            if due:
                self.last = self.clock()
        if due:
            try:
                self.reload()
            except Exception as error:
                log.info("the workspace Volume could not be reloaded for %s: %s", folder, error)
            if (self.root / folder).is_dir():
                return folder
        return previous if previous and (self.root / previous).is_dir() else folder


def within(folder: str, path: str) -> bool:
    """Whether a canonical path lies inside a canonical folder, with no part of it under the folder a dotfile."""
    if not path.startswith(folder + os.sep):
        return False
    return not any(part.startswith(".") for part in PurePosixPath(path[len(folder) + 1:]).parts)


def build_folder(base: str, folder: str) -> str | None:
    """The canonical path of a build's folder under the site's canonical root, or nothing where a link or a step out leads elsewhere."""
    joined = os.path.normpath(os.path.join(base, folder))
    return joined if os.path.realpath(joined) == joined and joined.startswith(base + os.sep) else None


def resolved(folder: str, inside: str) -> str | None:
    """The canonical path of a file of a build, from the path after its link's id, or nothing where it may not be served."""
    parts = inside.split("/")
    if any(not part or part.startswith(".") or "\\" in part or "\0" in part for part in parts):
        return None
    target = os.path.realpath(os.path.join(folder, *parts))
    return target if within(folder, target) else None


def opened(path: str) -> int | None:
    """A regular file opened for reading without following a link or blocking, or nothing.

    `O_NONBLOCK` makes opening a FIFO return at once rather than wait for a
    writer, and the regular-file check then refuses it.
    """
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    except OSError:
        return None
    if not stat.S_ISREG(os.fstat(descriptor).st_mode):
        os.close(descriptor)
        return None
    return descriptor


def examined(path: str) -> os.stat_result | None:
    """What a file of a build is (its size and modification time), opened as `opened` opens it, or nothing."""
    descriptor = opened(path)
    if descriptor is None:
        return None
    try:
        return os.fstat(descriptor)
    finally:
        os.close(descriptor)


def piece(path: str, offset: int, size: int) -> bytes:
    """Up to `size` bytes of a file of a build from `offset`, opened and closed for this read alone; none where it is gone."""
    descriptor = opened(path)
    if descriptor is None:
        return b""
    try:
        return os.pread(descriptor, size, offset)
    finally:
        os.close(descriptor)


def takes_brotli(accepted: str) -> bool:
    """Whether an `Accept-Encoding` lists `br` without refusing it (`q=0`)."""
    for item in accepted.split(","):
        name, _, parameters = item.partition(";")
        if name.strip().lower() != "br":
            continue
        quality = parameters.strip().lower().removeprefix("q=")
        try:
            return not parameters.strip() or float(quality) > 0
        except ValueError:
            return False
    return False


def matches(asked: str, tag: str) -> bool:
    """Whether an `If-None-Match` names this entity tag, or any (`*`); a weak tag compares by its value."""
    return any(one.strip() in ("*", tag) or one.strip().removeprefix("W/") == tag for one in asked.split(","))


def byte_range(asked: str, size: int) -> tuple[int, int] | bool | None:
    """The first and last byte a `Range` asks of a file of `size` bytes, `False` where it lies past the file, or nothing to ignore.

    One range alone is served; several, or a header that does not read as a
    range of bytes, are ignored and the whole file is the answer, as HTTP
    allows.
    """
    found = RANGE.fullmatch(asked.strip())
    if found is None or found.group(1) == found.group(2) == "":
        return None
    first, last = found.groups()
    if first == "":
        wanted = int(last)
        return (max(0, size - wanted), size - 1) if wanted and size else False
    start = int(first)
    if last and int(last) < start:
        return None
    return (start, min(int(last) if last else size - 1, size - 1)) if start < size else False


def credited(page: bytes, name: str, year: int) -> bytes:
    """A game's page with Epic's credits for it, naming the game, in a corner added before its `</body>`, or at its end."""
    corner = CREDITS.format(
        trademark=html.escape(unreal_trademark(name)), copyright=html.escape(unreal_copyright(year))
    ).encode()
    end = page.lower().rfind(b"</body>")
    return page[:end] + corner + page[end:] if end >= 0 else page + corner


def page_of(path: str) -> bytes | None:
    """A build's page whole, opened as `opened` opens it, or nothing where it is gone or larger than `CREDITED_LIMIT`."""
    descriptor = opened(path)
    if descriptor is None:
        return None
    try:
        if os.fstat(descriptor).st_size > CREDITED_LIMIT:
            return None
        return os.pread(descriptor, CREDITED_LIMIT, 0)
    finally:
        os.close(descriptor)


def create_site(root: Path, lookup: Lookup, named: Named | None = None) -> ASGIApp:
    """The play site over the folder a Volume is mounted at, serving each link's build from the folder `lookup` names under it.

    With `named`, a link's own page carries Epic's credits under the game's name (`credited`).
    """
    base = os.path.realpath(root)

    async def site(scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await lifespan(receive, send)
            return
        if scope["type"] != "http":
            return
        if scope["method"] not in ("GET", "HEAD"):
            await plain(send, 405, "Only GET and HEAD are answered.", [("allow", "GET, HEAD")])
            return
        if scope["path"] == HEALTH:
            await plain(send, 200, "ok", [("cache-control", "no-store")])
            return
        share, slash, inside = scope["path"].removeprefix("/").partition("/")
        if not GAME_SHARE.fullmatch(share):
            await plain(send, 404, "Not found.")
            return
        client = scope["client"][0] if scope.get("client") else ""
        try:
            folder = await to_thread.run_sync(lookup, share, client)
        except Refused as refused:
            await plain(send, refused.status, refused.message)
            return
        build = build_folder(base, folder) if folder else None
        if build is None:
            await plain(send, 404, "Not found.")
            return
        if not slash:
            await plain(send, 301, "Moved.", [("location", f"/{share}/")])
            return
        target = resolved(build, inside or INDEX)
        headers = {name.decode("latin-1").lower(): value.decode("latin-1") for name, value in scope["headers"]}
        if named is not None and target is not None and (inside or INDEX) == INDEX:
            try:
                game = await to_thread.run_sync(named, share, client)
            except Refused as refused:
                await plain(send, refused.status, refused.message)
                return
            page = await to_thread.run_sync(page_of, target) if game else None
            if game and page is not None:
                await answer_page(send, credited(page, game, time.gmtime().tm_year), scope["method"] == "HEAD", headers)
                return
        await serve(send, build, target, scope["method"] == "HEAD", headers)

    return site


async def lifespan(receive: Receive, send: Send) -> None:
    """Answer the server's lifespan messages: nothing is started or stopped."""
    while True:
        message = await receive()
        if message["type"] == "lifespan.startup":
            await send({"type": "lifespan.startup.complete"})
        elif message["type"] == "lifespan.shutdown":
            await send({"type": "lifespan.shutdown.complete"})
            return


async def plain(send: Send, status: int, text: str, extra: list[tuple[str, str]] | None = None) -> None:
    """Answer with a status and a short text, as every answer that is no file is."""
    body = text.encode()
    headers = [*EVERY, ("content-type", "text/plain; charset=utf-8"), ("content-length", str(len(body))), *(extra or [])]
    await send({"type": "http.response.start", "status": status, "headers": encoded(headers)})
    await send({"type": "http.response.body", "body": body})


def encoded(headers: list[tuple[str, str]]) -> list[tuple[bytes, bytes]]:
    """Headers as ASGI sends them."""
    return [(name.encode("latin-1"), value.encode("latin-1")) for name, value in headers]


async def serve(send: Send, build: str, target: str | None, head: bool, asked: dict[str, str]) -> None:
    """Answer a request for one file of a build: whole, compressed, a range of it, not modified, or not found."""
    info = await to_thread.run_sync(examined, target) if target else None
    if target is None or info is None:
        await plain(send, 404, "Not found.")
        return
    kind = TYPES.get(PurePosixPath(target).suffix.lower(), OCTETS)
    sibling = await to_thread.run_sync(brotli_sibling, build, target)
    headers = [*EVERY, ("content-type", kind), ("cache-control", "no-cache")]
    if kind.startswith(ISOLATED):
        headers += [("cross-origin-opener-policy", "same-origin"), ("cross-origin-embedder-policy", "require-corp")]
    if sibling is not None:
        headers.append(("vary", "Accept-Encoding"))
    ranged = asked.get("range")
    if sibling is not None and ranged is None and takes_brotli(asked.get("accept-encoding", "")):
        compressed = await to_thread.run_sync(examined, sibling)
        if compressed is not None:
            target, info = sibling, compressed
            headers.append(("content-encoding", "br"))
    tag = f'"{info.st_size:x}-{info.st_mtime_ns:x}' + ("-br" if ("content-encoding", "br") in headers else "") + '"'
    headers.append(("etag", tag))
    if "if-none-match" in asked and matches(asked["if-none-match"], tag):
        await send({"type": "http.response.start", "status": 304, "headers": encoded(headers)})
        await send({"type": "http.response.body", "body": b""})
        return
    if ranged is not None and asked.get("if-range", tag) == tag:
        span = byte_range(ranged, info.st_size)
        if span is False:
            headers += [("content-range", f"bytes */{info.st_size}"), ("content-length", "0")]
            await send({"type": "http.response.start", "status": 416, "headers": encoded(headers)})
            await send({"type": "http.response.body", "body": b""})
            return
        if isinstance(span, tuple):
            first, last = span
            headers += [("accept-ranges", "bytes"), ("content-range", f"bytes {first}-{last}/{info.st_size}")]
            await stream(send, 206, headers, target, first, last - first + 1, head)
            return
    headers.append(("accept-ranges", "bytes"))
    await stream(send, 200, headers, target, 0, info.st_size, head)


async def answer_page(send: Send, body: bytes, head: bool, asked: dict[str, str]) -> None:
    """Answer with a game's page as the site made it: whole, isolated as every page is, or not modified."""
    tag = f'"{hashlib.sha256(body).hexdigest()[:32]}"'
    headers = [
        *EVERY, ("content-type", TYPES[".html"]), ("cache-control", "no-cache"),
        ("cross-origin-opener-policy", "same-origin"), ("cross-origin-embedder-policy", "require-corp"), ("etag", tag),
    ]
    if "if-none-match" in asked and matches(asked["if-none-match"], tag):
        await send({"type": "http.response.start", "status": 304, "headers": encoded(headers)})
        await send({"type": "http.response.body", "body": b""})
        return
    headers.append(("content-length", str(len(body))))
    await send({"type": "http.response.start", "status": 200, "headers": encoded(headers)})
    await send({"type": "http.response.body", "body": b"" if head else body})


def brotli_sibling(build: str, target: str | None) -> str | None:
    """The canonical path of the `.br` file beside a file of a build, where one lies inside the build, or nothing."""
    if not target or target.endswith(BROTLI):
        return None
    sibling = os.path.realpath(target + BROTLI)
    return sibling if within(build, sibling) and os.path.isfile(sibling) else None


async def stream(send: Send, status: int, headers: list[tuple[str, str]], path: str, offset: int, length: int, head: bool) -> None:
    """Send `length` bytes of a file from `offset`, a `CHUNK` at a time (`piece`), or only the headers for a HEAD."""
    headers = [*headers, ("content-length", str(length))]
    await send({"type": "http.response.start", "status": status, "headers": encoded(headers)})
    if head or length == 0:
        await send({"type": "http.response.body", "body": b""})
        return
    sent = 0
    while sent < length:
        read = await to_thread.run_sync(piece, path, offset + sent, min(CHUNK, length - sent))
        if not read:
            break
        sent += len(read)
        await send({"type": "http.response.body", "body": read, "more_body": sent < length})
    if sent < length:
        # The file shrank or went away while it was sent: the length announced cannot be kept, so the answer ends short
        log.warning("a file of the play site ended %s bytes short of its length", length - sent)
        await send({"type": "http.response.body", "body": b""})
