#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The work page of an engine with no application: the newest picture or video in the project folder, on the screen.

    selkies-modal-work NAME LINE FOLDER [--port PORT]

The Cut Room and HyperFrames are driven with commands, so what a person
watching their screen wants to see is what the commands make. This command is
their autostart's whole session: it serves one page on the machine's loopback,
shows it in the session's browser window as the page the window goes back to
(`selkies-modal-kiosk --home`, hyperframes/kiosk.sh), and stays. NAME and LINE
are the only words the page says while FOLDER holds nothing to show.

**Which file.** A thread walks FOLDER without following links, skipping hidden
folders and the ones tools regenerate (`SKIPPED`), and lists the newest
pictures and videos by modification time. A file is listed only once it is
finished: unchanged in size and time across two looks, and whole by its own
format, which a half-written file is not (an MP4 has no `moov` box and an
`mdat` of no length until its writer closes it; a PNG, GIF, WebP, or WebM
states where it ends). Where a format cannot say (a WebM recorded live, a JPEG
with data after its end marker) a file is taken once it has lain unchanged for
`QUIET_SECONDS`. While the file on the screen is being written again it stays
listed, so a re-render does not put an older file up in the meantime.

**Cost.** One look at a tree of 20,000 files, 3,000 of them media, took 30 to
50 ms of one core on a local disk with the folder's entries cached. Looks are
`INTERVAL` apart, and further apart where a look is slow (a network volume, a
folder far larger), so looking takes at most about a fortieth of a core. A new
file is on the screen two looks and one asking of the page after its writer
closes it.

Playing a video costs the browser far more than looking does (decode and draw
in software where there is no GPU, taken from the agent's encodes), and nobody
may be watching, so the page plays one for three minutes after it appears and
then rests it on a frame until it is clicked (`page.html`).

**What is served.** `GET /` is the page, `GET /latest` the list, and
`GET /media/<path>?v=<version>` a listed file, with byte ranges so a video
loops and seeks. A media request is looked up in the list and never turned
into a path, so nothing outside FOLDER, hidden, or unlisted can be asked for;
the listed file is resolved again and must still lie under FOLDER and still be
the version listed. The server listens on the loopback interface only and
answers no request named for another host, so a page elsewhere that resolves
its own name to this address reads nothing.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import stat
import struct
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import BinaryIO, NamedTuple
from urllib.parse import parse_qs, quote, unquote, urlsplit

PORT = 3020
# The pause between two looks at the folder, at least
INTERVAL = 2.0
# A look taking longer than this fraction of the interval stretches it
SCAN_SHARE = 0.025
QUIET_SECONDS = 30.0
# How many finished files the page is told of, so one the browser cannot decode has others behind it
LISTED = 8
MAX_DEPTH = 12
# Folders that hold what a tool regenerates, never a person's work
SKIPPED = frozenset({"node_modules", "__pycache__", "venv", "cache", "Intermediate", "Saved", "DerivedDataCache", "Binaries"})
VIDEOS = {".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".mkv": "video/x-matroska"}
PICTURES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif", ".avif": "image/avif"}
TYPES = {**VIDEOS, **PICTURES}
PAGE = Path(__file__).with_name("page.html")
INSTALLED_PAGE = Path("/usr/local/share/selkies-modal/work/page.html")
KIOSK = "selkies-modal-kiosk"


class Found(NamedTuple):
    """A picture or video in the folder: its path relative to the folder, and what says it changed."""

    path: str
    size: int
    mtime_ns: int

    @property
    def version(self) -> str:
        """What a media URL names, so a file written again is another URL."""
        return f"{self.mtime_ns}-{self.size}"


def media(folder: str) -> list[Found]:
    """Every picture and video under `folder`, newest first, with links, hidden entries, and `SKIPPED` left out."""
    found: list[Found] = []
    pending = [("", 0)]
    while pending:
        relative, depth = pending.pop()
        try:
            entries = os.scandir(os.path.join(folder, relative))
        except OSError:
            continue
        with entries:
            for entry in entries:
                name = entry.name
                if name.startswith("."):
                    continue
                try:
                    if entry.is_dir(follow_symlinks=False):
                        if depth < MAX_DEPTH and name not in SKIPPED:
                            pending.append((relative + name + "/", depth + 1))
                    elif os.path.splitext(name)[1].lower() in TYPES and entry.is_file(follow_symlinks=False):
                        status = entry.stat(follow_symlinks=False)
                        if status.st_size:
                            found.append(Found(relative + name, status.st_size, status.st_mtime_ns))
                except OSError:
                    continue
    found.sort(key=lambda item: (item.mtime_ns, item.path), reverse=True)
    return found


def boxes_close(file: BinaryIO, size: int, needed: bytes) -> bool:
    """Whether the ISO media boxes of `file` tile its `size` bytes exactly and one of them is `needed`."""
    offset, seen = 0, False
    while offset < size:
        file.seek(offset)
        head = file.read(16)
        if len(head) < 8:
            return False
        length, kind = struct.unpack(">I4s", head[:8])
        if length == 1 and len(head) == 16:
            length = struct.unpack(">Q", head[8:])[0]
        if length < 8 or offset + length > size:
            return False
        seen = seen or kind == needed
        offset += length
    return seen


def vint(file: BinaryIO) -> tuple[int, bool]:
    """An EBML variable-length integer's value, and whether it is the reserved "unknown size"."""
    first = file.read(1)
    if not first or not first[0]:
        raise ValueError("no integer")
    length = 9 - first[0].bit_length()
    value = first[0] & (0xFF >> length)
    rest = file.read(length - 1)
    if len(rest) != length - 1:
        raise ValueError("cut short")
    for byte in rest:
        value = value << 8 | byte
    return value, value == (1 << 7 * length) - 1


def segment_closes(file: BinaryIO, size: int) -> bool | None:
    """Whether a Matroska or WebM file holds the whole Segment its header states; `None` where it states no length."""
    try:
        if file.read(4) != b"\x1a\x45\xdf\xa3":
            return False
        length, _ = vint(file)
        file.seek(length, os.SEEK_CUR)
        if file.read(4) != b"\x18\x53\x80\x67":
            return False
        length, unknown = vint(file)
    except ValueError:
        return False
    return None if unknown else file.tell() + length <= size


def whole(path: str, size: int) -> bool | None:
    """Whether the file says it is complete; `None` where its format cannot say, so only its quiet can."""
    suffix = os.path.splitext(path)[1].lower()
    try:
        with open(path, "rb") as file:
            if suffix in (".mp4", ".m4v", ".mov"):
                return boxes_close(file, size, b"moov")
            if suffix == ".avif":
                return boxes_close(file, size, b"meta")
            if suffix in (".webm", ".mkv"):
                return segment_closes(file, size)
            head = file.read(12)
            file.seek(max(0, size - 12))
            tail = file.read(12)
            if suffix == ".png":
                return head.startswith(b"\x89PNG") and tail.endswith(b"IEND\xae\x42\x60\x82")
            if suffix == ".gif":
                return head.startswith(b"GIF8") and tail.endswith(b";")
            if suffix == ".webp":
                return head[:4] == b"RIFF" and head[8:12] == b"WEBP" and struct.unpack("<I", head[4:8])[0] + 8 <= size
            if not head.startswith(b"\xff\xd8"):
                return False
            return True if tail.endswith(b"\xff\xd9") else None
    except OSError:
        return False


class Watch:
    """What the folder has to show, settled look by look (the module docblock's **Which file**)."""

    def __init__(self, folder: str) -> None:
        self.folder = os.path.realpath(folder)
        self.listing: list[Found] = []
        # The versions a media request may name: this look's and the one before, which a page may still be loading
        self.served: dict[tuple[str, str], Found] = {}
        # Each file's version as last seen and when it was first seen so, and whether it said it was whole
        self.seen: dict[str, tuple[str, float]] = {}
        self.verdicts: dict[str, tuple[str, bool | None]] = {}

    def finished(self, item: Found, before: dict[str, tuple[str, float]], now: float) -> bool:
        """Whether `item` is unchanged since the look before and complete."""
        earlier = before.get(item.path)
        if earlier is None or earlier[0] != item.version:
            return False
        verdict = self.verdicts.get(item.path)
        if verdict is None or verdict[0] != item.version:
            verdict = (item.version, whole(os.path.join(self.folder, item.path), item.size))
            self.verdicts[item.path] = verdict
        return verdict[1] is True or (verdict[1] is None and now - earlier[1] >= QUIET_SECONDS)

    def look(self, now: float) -> list[Found]:
        """Walk the folder once, at monotonic time `now`, and return the finished files, newest first."""
        found = media(self.folder)
        before = self.seen
        self.seen = {}
        for item in found:
            earlier = before.get(item.path)
            self.seen[item.path] = earlier if earlier and earlier[0] == item.version else (item.version, now)
        listing: list[Found] = []
        for item in found:
            if self.finished(item, before, now):
                listing.append(item)
                if len(listing) == LISTED:
                    break
        shown = self.listing[0] if self.listing else None
        if shown and shown.path in self.seen and all(item.path != shown.path for item in listing):
            # The file on the screen is being written again: nothing older takes its place
            if not listing or listing[0].mtime_ns < shown.mtime_ns:
                listing.insert(0, shown)
        self.served = {(item.path, item.version): item for item in [*self.listing, *listing]}
        self.listing = listing
        return listing

    def run(self, stop: threading.Event) -> None:
        """Look until `stop` is set, no more often than `INTERVAL` and `SCAN_SHARE` allow."""
        while not stop.is_set():
            began = time.monotonic()
            self.look(began)
            stop.wait(max(INTERVAL, (time.monotonic() - began) / SCAN_SHARE))

    def file(self, path: str, version: str) -> str | None:
        """Where the listed file of this path and version is, if it is still that and still inside the folder."""
        item = self.served.get((path, version))
        if item is None:
            return None
        resolved = os.path.realpath(os.path.join(self.folder, item.path))
        if not resolved.startswith(self.folder + os.sep):
            return None
        try:
            status = os.stat(resolved)
        except OSError:
            return None
        if not stat.S_ISREG(status.st_mode) or (status.st_size, status.st_mtime_ns) != (item.size, item.mtime_ns):
            return None
        return resolved


def described(item: Found) -> dict[str, str]:
    """A listed file as the page reads it: its name alone, where to fetch it, and what to show it in."""
    suffix = os.path.splitext(item.path)[1].lower()
    return {
        "name": os.path.basename(item.path),
        "url": f"/media/{quote(os.fsencode(item.path))}?v={item.version}",
        "kind": "video" if suffix in VIDEOS else "picture",
    }


def byte_range(header: str | None, size: int) -> tuple[int, int] | None:
    """The first and last byte a `Range` header asks for, or `None` for the whole file.

    A header this does not read (another unit, several ranges, not numbers) asks
    for the whole file, as HTTP has a server treat one it ignores.

    Raises:
        ValueError: The range starts past the file's end.
    """
    if not header or not header.startswith("bytes=") or "," in header:
        return None
    first, _, last = header[6:].strip().partition("-")
    if not (first or last) or not all(part.isdigit() for part in (first, last) if part):
        return None
    if not first:
        if not int(last) or not size:
            raise ValueError("no bytes")
        return max(0, size - int(last)), size - 1
    start = int(first)
    if start >= size:
        raise ValueError("past the end")
    end = min(int(last), size - 1) if last else size - 1
    return None if end < start else (start, end)


class Server(ThreadingHTTPServer):
    """The loopback server of one folder's work page."""

    daemon_threads = True

    def __init__(self, watch: Watch, name: str, line: str, port: int) -> None:
        super().__init__(("127.0.0.1", port), Handler)
        self.watch = watch
        template = PAGE if PAGE.is_file() else INSTALLED_PAGE
        text = template.read_text(encoding="utf-8")
        self.page = text.replace("{{name}}", html.escape(name)).replace("{{line}}", html.escape(line)).encode()
        self.hosts = {f"127.0.0.1:{self.server_port}", f"localhost:{self.server_port}"}

    def handle_error(self, request: object, client_address: object) -> None:
        """A browser that drops a range it no longer wants is no error."""
        if not isinstance(sys.exc_info()[1], OSError):
            super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    """One request of the page, the list, or a listed file."""

    server: Server
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: object) -> None:
        """Nothing is logged: the page asks every second."""

    def head(self, status: int, kind: str, length: int, extra: dict[str, str] | None = None) -> None:
        """Send a response's status and headers."""
        self.send_response(status)
        headers = {
            "Content-Type": kind,
            "Content-Length": str(length),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Cross-Origin-Resource-Policy": "same-origin",
            **(extra or {}),
        }
        for header, value in headers.items():
            self.send_header(header, value)
        self.end_headers()

    def answer(self, status: int, kind: str, body: bytes) -> None:
        """Send a whole response held in memory."""
        self.head(status, kind, len(body))
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self) -> None:
        """The page, the list, or a listed file, to a request named for this machine."""
        if self.headers.get("Host") not in self.server.hosts:
            self.answer(403, "text/plain", b"Forbidden\n")
            return
        url = urlsplit(self.path)
        if url.path == "/":
            self.answer(200, "text/html; charset=utf-8", self.server.page)
        elif url.path == "/latest":
            items = [described(item) for item in self.server.watch.listing]
            self.answer(200, "application/json", json.dumps({"items": items}).encode())
        elif url.path.startswith("/media/"):
            self.send_media(os.fsdecode(unquote_bytes(url.path[len("/media/") :])), parse_qs(url.query).get("v", [""])[0])
        else:
            self.answer(404, "text/plain", b"Not found\n")

    do_HEAD = do_GET

    def send_media(self, path: str, version: str) -> None:
        """A listed file, or the byte range of it asked for."""
        resolved = self.server.watch.file(path, version)
        if resolved is None:
            self.answer(404, "text/plain", b"Not found\n")
            return
        kind = TYPES[os.path.splitext(path)[1].lower()]
        with open(resolved, "rb") as file:
            size = os.fstat(file.fileno()).st_size
            try:
                wanted = byte_range(self.headers.get("Range"), size)
            except ValueError:
                self.head(416, kind, 0, {"Content-Range": f"bytes */{size}"})
                return
            start, end = wanted or (0, size - 1)
            extra = {"Accept-Ranges": "bytes"}
            if wanted:
                extra["Content-Range"] = f"bytes {start}-{end}/{size}"
            self.head(206 if wanted else 200, kind, end - start + 1, extra)
            if self.command == "HEAD":
                return
            file.seek(start)
            left = end - start + 1
            while left:
                block = file.read(min(left, 1 << 18))
                if not block:
                    # The file shrank under the read: the length promised cannot be kept, so neither can the connection
                    self.close_connection = True
                    return
                self.wfile.write(block)
                left -= len(block)


def unquote_bytes(path: str) -> bytes:
    """A URL path's bytes, percent escapes undone, so a file name that is not UTF-8 comes back as it is on disk."""
    return unquote(path, errors="surrogateescape").encode("utf-8", "surrogateescape")


def serve(folder: str, name: str, line: str, port: int) -> tuple[Server, threading.Event]:
    """Start the server and the watch of `folder` on threads of their own; setting the event ends the watch.

    Raises:
        OSError: The port is taken.
    """
    watch = Watch(folder)
    server = Server(watch, name, line, port)
    stop = threading.Event()
    threading.Thread(target=watch.run, args=(stop,), daemon=True).start()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, stop


def keep_shown(url: str) -> None:
    """Have the session's window show `url` whenever no other page is on it, for as long as the session lasts."""
    failing = False
    while True:
        shown = subprocess.run([KIOSK, "--home", url], capture_output=True, text=True, check=False)
        if shown.returncode and not failing:
            print(f"selkies-modal-work: {shown.stderr.strip()}", file=sys.stderr, flush=True)
        failing = shown.returncode != 0
        time.sleep(5.0 if failing else 1.0)


def main() -> None:
    """Serve the folder's work page and keep it on the screen."""
    parser = argparse.ArgumentParser(prog="selkies-modal-work", description="Show a project's newest picture or video.")
    parser.add_argument("name", help="the engine's name, said while there is nothing to show")
    parser.add_argument("line", help="the one line under it")
    parser.add_argument("folder", help="the project folder")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    while True:
        try:
            serve(args.folder, args.name, args.line, args.port)
            break
        except OSError as error:
            # Waiting rather than ending, so the session's application is never given up on for exiting repeatedly
            print(f"selkies-modal-work: cannot listen on port {args.port}: {error}", file=sys.stderr, flush=True)
            time.sleep(5.0)
    keep_shown(f"http://127.0.0.1:{args.port}/")


if __name__ == "__main__":
    main()
