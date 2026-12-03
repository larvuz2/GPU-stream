#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Download the file a link a person pasted points at, Google Drive's share links included.

    selkies-modal-download URL [--to FOLDER]

A link is downloaded into `FOLDER` (the current directory where it is not
given) under the name the server gives the file, and one line of JSON is
printed for each file as it is kept: its `path`, its `bytes`, and its `type`.
A link that cannot be downloaded stops the command with status 1 and one line
on standard error that says why, in words to pass on to the person; the files
kept before it stay, each already printed.

A download never replaces a file. One already there under the same name and
of the size the server announces is the same file, so it is not downloaded
again (`already_there`), which is what asking for the same link twice comes
to; another file of that name is kept beside it as `name-2`.

A Drive link is not the file: the page it opens is a viewer. So a Drive link
is read for the id it names, in every form a share hands out
(`drive.google.com/file/d/ID/view`, `open?id=ID`, `uc?id=ID`,
`drive.usercontent.google.com/download?id=ID`), with the `resourcekey` an
older share carries, and the file is asked of Drive's download address for
that id. Drive hands a small file over at once, and answers a large one, which
it cannot scan for viruses, with a page asking to confirm; that page is a form
on Drive's own host whose action and hidden fields are the download itself, so
the form is followed once. A page that still comes back, or a page whose form
leads elsewhere (the sign-in a file that is not shared answers with), is a
file Drive does not hand over. A folder link
(`drive.google.com/drive/folders/ID`) is read through Drive's embeddable view
of the folder, which lists each entry's link in plain HTML, and each file is
downloaded in turn; a folder inside it, and a Google Docs, Sheets, or Slides
document, which has no file of its own, are named as not downloaded. A link
to such a document alone is refused saying so.

Every other http or https link is downloaded as it is, following redirects.
The file is written beside its final name and moved there once whole, so a
download cut short leaves no file, finished or not. Nothing here bounds how
long or how large a download is: the command that runs it has its own limit.
"""

from __future__ import annotations

import argparse
import http.client
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import BinaryIO, Callable, Iterator, NamedTuple

# Drive's address that hands over a file's bytes by its id
DRIVE_DOWNLOAD = "https://drive.usercontent.google.com/download"
# Drive's embeddable view of a shared folder, which lists its entries as plain links
DRIVE_FOLDER_VIEW = "https://drive.google.com/embeddedfolderview"
DRIVE_HOSTS = ("drive.google.com", "docs.google.com", "drive.usercontent.google.com")
# A Drive id, as every share link spells one
DRIVE_ID = r"[A-Za-z0-9_-]{10,}"
# The editors whose links name a Google document rather than a file
DRIVE_EDITORS = "document|spreadsheets|presentation|forms|drawings"
CHUNK = 1024 * 1024
READ_SECONDS = 120
# The most of a page that is read: Drive's own pages are a few hundred kilobytes
PAGE_BYTES = 4 * 1024 * 1024
# The longest name a file is kept under, in bytes: what a file system allows, less the room its `.part` name takes
NAME_BYTES = 200


@dataclass
class Answer:
    """What a GET was answered with: the address it ended at after redirects, its headers by lowercase name, and its body."""

    url: str
    headers: dict[str, str]
    body: BinaryIO


class Refused(Exception):
    """Why a link could not be downloaded, in words for the person."""


Get = Callable[[str], Answer]


def web_get(url: str) -> Answer:
    """GET `url` over the network, following redirects.

    Raises:
        Refused: The server answered with an error status, or could not be reached.
    """
    request = urllib.request.Request(url, headers={"User-Agent": "selkies-modal-download"})
    try:
        response = urllib.request.urlopen(request, timeout=READ_SECONDS)
    except urllib.error.HTTPError as error:
        raise Refused(f"{urllib.parse.urlsplit(url).hostname} answered {error.code} {error.reason}") from None
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as error:
        raise Refused(f"{urllib.parse.urlsplit(url).hostname} could not be reached: {error}") from None
    return Answer(response.geturl(), {name.lower(): value for name, value in response.headers.items()}, response)


class Target(NamedTuple):
    """What a Drive link names: a `file`, a `folder`, or a Google `document`, its id, and the link's resource key."""

    kind: str
    id: str
    key: str


def on_drive(url: str) -> bool:
    """Whether an address is on one of Drive's own hosts."""
    return (urllib.parse.urlsplit(url).hostname or "").lower() in DRIVE_HOSTS


def drive_target(url: str) -> Target | None:
    """What a Drive link names, or nothing for a link that is not Drive's."""
    if not on_drive(url):
        return None
    parts = urllib.parse.urlsplit(url)
    query = urllib.parse.parse_qs(parts.query)
    key = query.get("resourcekey", [""])[0]
    paths = (("folder", "/folders/"), ("file", "/file/d/"), ("document", rf"/(?:{DRIVE_EDITORS})/d/"))
    for kind, before in paths:
        found = re.search(rf"{before}({DRIVE_ID})", parts.path)
        if found:
            return Target(kind, found.group(1), key)
    if query.get("id"):
        return Target("folder" if parts.path.endswith("folderview") else "file", query["id"][0], key)
    return None


def asked(address: str, target: Target, **more: str) -> str:
    """One of Drive's addresses asked for a target, with the resource key its link carried."""
    query = {"id": target.id, **more, **({"resourcekey": target.key} if target.key else {})}
    return f"{address}?{urllib.parse.urlencode(query)}"


class Page(HTMLParser):
    """The parts of an HTML page this reads: its forms' actions and hidden fields, and its links."""

    def __init__(self) -> None:
        super().__init__()
        self.action: str | None = None
        self.fields: dict[str, str] = {}
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        given = {name: value or "" for name, value in attrs}
        if tag == "form" and self.action is None:
            self.action = given.get("action", "")
        elif tag == "input" and given.get("type") == "hidden" and given.get("name"):
            self.fields[given["name"]] = given.get("value", "")
        elif tag == "a" and given.get("href"):
            self.links.append(given["href"])


def page_of(answer: Answer) -> Page | None:
    """The answer read as a page where it is one, else nothing.

    A page is HTML the server shows rather than hands over: an answer with a
    `Content-Disposition` is a file, an HTML file among them.
    """
    if "content-disposition" in answer.headers or not answer.headers.get("content-type", "").lower().startswith("text/html"):
        return None
    page = Page()
    page.feed(answer.body.read(PAGE_BYTES).decode("utf-8", "replace"))
    return page


def file_name(answer: Answer) -> str:
    """The name to keep a download under: the one the server gives it, else the last part of its address.

    Only the name's last part is kept, without control characters and cut to
    `NAME_BYTES` before its suffix, so a name a server chose never reaches
    outside the folder it is downloaded into nor fails to be written.
    """
    disposition = answer.headers.get("content-disposition", "")
    encoded = re.search(r"filename\*\s*=\s*[^']*'[^']*'([^;]+)", disposition)
    plain = re.search(r'filename\s*=\s*"([^"]+)"|filename\s*=\s*([^;]+)', disposition)
    if encoded:
        name = urllib.parse.unquote(encoded.group(1).strip())
    elif plain:
        name = (plain.group(1) or plain.group(2) or "").strip().strip('"')
    else:
        name = urllib.parse.unquote(urllib.parse.urlsplit(answer.url).path.rsplit("/", 1)[-1])
    name = "".join(character for character in name if character.isprintable())
    name = name.replace("\\", "/").rsplit("/", 1)[-1].strip().lstrip(".")
    suffix = Path(name).suffix[:16]
    stem = name[: len(name) - len(suffix)].encode()[: NAME_BYTES - len(suffix.encode())].decode("utf-8", "ignore")
    return stem + suffix or "download"


def keep(answer: Answer, folder: Path) -> dict[str, object]:
    """Write a file's bytes into `folder`, whole or not at all, and say what was kept.

    A file already there under the name and of the size the server announces is
    said to be there and not read again; the name is otherwise the first of
    `name`, `name-2`, `name-3` that no file has.
    """
    target = folder / file_name(answer)
    kind = answer.headers.get("content-type", "application/octet-stream").split(";", 1)[0].strip()
    length = answer.headers.get("content-length", "")
    if target.is_file() and length.isdigit() and target.stat().st_size == int(length):
        return {"path": str(target), "bytes": int(length), "type": kind, "already_there": True}
    count = 1
    while target.exists():
        count += 1
        target = target.with_name(f"{Path(file_name(answer)).stem}-{count}{target.suffix}")
    partial = target.with_name(f".{target.name}.part")
    size = 0
    try:
        with partial.open("wb") as written:
            while chunk := answer.body.read(CHUNK):
                written.write(chunk)
                size += len(chunk)
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    return {"path": str(target), "bytes": size, "type": kind}


def drive_file(target: Target, folder: Path, get: Get) -> dict[str, object]:
    """Download one Drive file, confirming once where Drive asks to.

    Raises:
        Refused: Drive answered with a page it offers no confirmation for on its own host, or with a page again
            once confirmed: it does not hand the file over.
    """
    answer = get(asked(DRIVE_DOWNLOAD, target, export="download"))
    page = page_of(answer)
    if page is not None and page.action:
        action = urllib.parse.urljoin(answer.url, page.action)
        if on_drive(action):
            answer = get(f"{action}?{urllib.parse.urlencode(page.fields)}")
            page = page_of(answer)
    if page is not None:
        raise Refused(
            f"Drive did not hand over the file {target.id}: it is not shared with anyone who has the link, its owner "
            "turned downloads off, Drive is limiting its downloads for now, or it is a Google document rather than a "
            "file. Ask the person to share the file as Anyone with the link."
        )
    return keep(answer, folder)


def drive_folder(target: Target, folder: Path, get: Get) -> Iterator[dict[str, object]]:
    """Download every file of a shared Drive folder, and name what in it is not a file.

    Raises:
        Refused: The folder lists nothing: it is empty, or not shared with anyone who has the link.
    """
    page = page_of(get(asked(DRIVE_FOLDER_VIEW, target)))
    listed = {link: drive_target(link) for link in (page.links if page else [])}
    entries = {found.id: (link, found) for link, found in listed.items() if found and found.id != target.id}
    if not entries:
        raise Refused(f"The Drive folder {target.id} lists nothing: it is empty, or not shared with anyone who has the link.")
    for link, found in entries.values():
        if found.kind == "file":
            yield drive_file(found, folder, get)
        else:
            yield {"not_downloaded": link, "what": "a folder" if found.kind == "folder" else "a Google document"}


def download(url: str, folder: Path, get: Get = web_get) -> Iterator[dict[str, object]]:
    """Download what `url` points at into `folder`, as the module docblock says, giving each file as it is kept.

    Raises:
        Refused: The link is not an http or https address, or it could not be downloaded, with why.
    """
    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        raise Refused(f"{url} is not an http or https link")
    folder.mkdir(parents=True, exist_ok=True)
    target = drive_target(url)
    if target is None:
        yield keep(get(url), folder)
    elif target.kind == "folder":
        yield from drive_folder(target, folder, get)
    elif target.kind == "document":
        raise Refused(
            "That link is a Google Docs, Sheets, or Slides document, which has no file to download. Ask the person to "
            "export it (File > Download) and share that file."
        )
    else:
        yield drive_file(target, folder, get)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="selkies-modal-download", description="Download the file a link points at.")
    parser.add_argument("url")
    parser.add_argument("--to", default=".", help="the folder to download into")
    arguments = parser.parse_args(argv)
    try:
        for kept in download(arguments.url, Path(arguments.to), web_get):
            print(json.dumps(kept), flush=True)
    except Refused as reason:
        print(f"selkies-modal-download: {reason}", file=sys.stderr)
        return 1
    except (OSError, http.client.HTTPException, ValueError) as error:
        print(f"selkies-modal-download: the download stopped: {error or type(error).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
