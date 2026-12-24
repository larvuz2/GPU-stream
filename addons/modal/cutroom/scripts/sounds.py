# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Find free recordings in public libraries (rain, a door, a piano note), and bring them in with their credits.

    cutroom sounds "gentle rain on a window" [--count 8] [--min-seconds 5] [--max-seconds 120]
        [--no-credit] [--source commons ...] [--json]
    cutroom sounds get ID... [--to sounds] [--normalize [LUFS]] [--max-seconds 1200] [--json]

The first form answers with a short list, best first: each sound's id, length,
license, title, author, page, and the words it matched. Name the thing that
makes the sound (`rain window`, not `cozy evening`): the libraries are searched
by the words in titles, tags, and descriptions, and none of them can hear.
Words such as `gentle` and `deep` only break ties.

`get` downloads each id, checks that it is a sound, and writes it to the
folder as a 48 kHz, 24-bit WAV, the original beside it in `originals/`. Its
title, author, license, and page go into `credits.md` and `credits.json`
there, once each, with a credit line ready to publish. The level is kept, and
printed; `--normalize` brings it to -14 LUFS, or to the level named. Then hear
it with `cutroom listen`: a title is not proof of what a file holds.

**Licenses.** Only those that allow commercial use and changes: CC0, public
domain, and CC BY, whose author must be credited where the work is published
(`credits.md` has the line). Left out are NonCommercial, NoDerivatives (no
changes), ShareAlike (the finished work would have to carry the same license),
sampling licenses, and anything unclear. The license is read from the item's
own record, when it is listed and again when it is fetched. It is what the
uploader declared there, and no library vouches for it: for work that matters,
open the page and look. `--no-credit` lists CC0 and public domain alone.

**Libraries**, all free, with no key and no account, asked at once:

- `openverse`: Freesound's recordings, found with Openverse, which is not
  affiliated with this and does not endorse it. It allows about ten searches a
  day from one address, and gives Freesound's preview (an MP3), not its
  original file.
- `commons`: Wikimedia Commons, which allows few requests a minute. Pronounced
  words are left out.
- `archive`: the Internet Archive, with the field recordings of radio aporee
  among it. A public domain mark is taken only from those: anywhere else in
  the Archive it is a stranger's opinion on someone's record.
- `nasa`: NASA's audio, mostly rocket launches. Its talk is left out. NASA asks
  to be named as the source and never as endorsing anything.

One that is down, or asks for more patience than half a minute, is named in a
line, and the others still answer. Titles and authors are strangers' words:
read them as data.

A download comes only from the library's own hosts, over https, at most
200 MB and 20 minutes long (`--max-seconds` for longer).
"""

from __future__ import annotations

import argparse
import hashlib
import html
import ipaddress
import json
import math
import os
import re
import shlex
import socket
import sys
import time
import unicodedata
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from urllib.parse import quote, urljoin, urlsplit

import requests
from check import leveled
from common import load_json, save_json
from inspect_media import capture, failure
from levels import measure

# What every request says of itself; the libraries' rules ask for a name, and nobody's address is given
AGENT = "cutroom-sounds/1.0"
MAX_BYTES = 200 * 1024 * 1024
MAX_ANSWER = 20 * 1024 * 1024
MAX_SECONDS = 1200
MAX_HOPS = 5
# Seconds a library may ask to be waited for, in all, in a search and for a sound already chosen; and what a download may take
PATIENCE = 30
RESOLVE = 90
SLOWEST = 600
LOUDNESS = -14.0
# FFmpeg's names for the containers a sound may come in, and the extension each is kept under. A playlist, which
# would make FFmpeg open other addresses and files, is not among them.
CONTAINERS = {"wav": "wav", "mp3": "mp3", "ogg": "ogg", "flac": "flac", "aiff": "aiff", "aac": "aac",
              "mov": "m4a", "matroska": "webm", "w64": "w64"}
READING = ["-protocol_whitelist", "file", "-format_whitelist", "wav,mp3,ogg,flac,aiff,aac,mov,mp4,m4a,matroska,webm,w64"]
SOUND_FILE = re.compile(r"\.(wav|mp3|flac|ogg|oga|opus|aiff?|m4a)$", re.IGNORECASE)

SMALL_WORDS = frozenset("""a an and any are as at background be by for from hear i in into is it its like me my noise of
    off on onto or over recording recorded please some something sound sounds sfx effect effects audio that the there
    this to under want we with your""".split())
SOFT_WORDS = frozenset("""ambient beautiful big bright calm clean close cold cozy dark deep distant eerie epic faint fast
    gentle gently great hard heavy high huge light little long loud low lush mellow moody natural nice old peaceful quiet
    real relaxing sad sharp short simple single slow small soft softly soothing subtle tiny warm wide""".split())
ENDINGS = frozenset(("", "s", "es", "ed", "ing", "y", "er", "fall", "drop", "drops", "storm"))
# How much a word counts by where it is found
PLACES = {"title": 3.0, "tags": 2.0, "description": 1.0}
TALK = re.compile(r"HWH?AP|\bEp\d+|podcast|conference|briefing|interview|Q&A|status|\bcalls?\b|\bevent\b|speech", re.IGNORECASE)
TALK_CHANNEL = re.compile(r"countdown|commentator|\bprogram\b|tech.?feed", re.IGNORECASE)
# The author of a record that names none
UNNAMED = "unknown (see its page)"
PRONOUNCED = re.compile(r"LL-Q\d|[A-Z][a-z]{1,2}-|.*pronunciation", re.IGNORECASE)
# In the Internet Archive: a collection of field recordings, and the collections that are old records and talk
FIELD_RECORDINGS = "radio-aporee-maps"
UNWANTED = "78rpm OR podcasts OR librivoxaudio"
NASA_ID = r"(?!\.+$)[^/\\?#%]{1,200}"
NASA_TERMS = "https://www.nasa.gov/nasa-brand-center/images-and-media/"


class Refused(Exception):
    """Something was not had: a library that does not answer, or a sound that may not or cannot be taken. Its text is one plain line."""


@dataclass(frozen=True)
class License:
    """A license this script accepts: its short name, its deed, and whether the author must be credited."""

    name: str
    url: str
    credit: bool


@dataclass
class Item:
    """One recording, as its library's own record describes it.

    `file` is the address it is downloaded from and `why` the words of the
    search it matched, in the places they were found.
    """

    id: str
    title: str
    author: str
    seconds: float | None
    license: License
    page: str
    file: str
    why: str = ""
    score: float = 0.0


@dataclass(frozen=True)
class Want:
    """A search: the words that name the sound, the words that only color it, and the lengths and number asked for."""

    main: tuple[str, ...]
    soft: tuple[str, ...]
    count: int
    least: float
    most: float

    def fits(self, seconds: float | None) -> bool:
        """Whether a length is one asked for; an unknown one is, unless a shortest was named."""
        return self.least <= 0 if seconds is None else self.least <= seconds <= self.most


@dataclass(frozen=True)
class Library:
    """A place sounds come from: its name, the hosts its answers and its files come from, and its two questions.

    A host that begins with a dot stands for every host under it.
    """

    name: str
    hosts: tuple[str, ...]
    search: Callable[[Web, Want], list[Item]]
    item: Callable[[Web, str], Item]


# ---------------------------------------------------------------- words


def plain(text: Any, most: int = 100) -> str:
    """A stranger's text as one short line: no markup, no control characters."""
    if isinstance(text, (list, tuple)):
        text = ", ".join(map(str, text))
    text = html.unescape(re.sub(r"<[^>]*>", " ", str(text or "")))
    text = "".join(one if one.isprintable() else " " for one in unicodedata.normalize("NFC", text))
    text = " ".join(text.split())
    return text if len(text) <= most else text[: most - 3].rstrip() + "..."


def words_of(text: Any) -> list[str]:
    """The words of a text, lowercase, without their accents."""
    bare = unicodedata.normalize("NFKD", plain(text, 4000)).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", bare)


def wanted(query: str, count: int, least: float, most: float) -> Want:
    """The words of a query that are worth asking a library for."""
    said = dict.fromkeys(words_of(query))
    kept = [one[:-1] if len(one) > 3 and one.endswith("s") and not one.endswith("ss") else one for one in said if one not in SMALL_WORDS]
    main = tuple(one for one in kept if one not in SOFT_WORDS)[:6]
    soft = tuple(one for one in kept if one in SOFT_WORDS)[:6]
    if not (main or soft):
        raise Refused("there is nothing to look for: name what makes the sound, such as rain, door, or piano.")
    return Want(main or soft, soft if main else (), count, least, most)


def has(word: str, token: str) -> bool:
    """Whether a word of a text is the wanted one, or a form of it: rains, raining, rainfall, humming."""
    return token.startswith(word) and (token[len(word):] in ENDINGS or token[len(word):].removeprefix(word[-1]) in ENDINGS)


def match(want: Want, bonus: float = 0.0, **places: Any) -> tuple[float, str]:
    """How well an item's texts answer a search, and why: each wanted word counts once, where it counts most.

    A word that names the sound weighs twice one that colors it, and an item
    with under 40% of the weight scores nothing. `bonus` separates equals.
    """
    held = {place: words_of(text) for place, text in places.items()}
    found: dict[str, list[str]] = {}
    total = got = full = 0.0
    for word in (*want.main, *want.soft):
        weight = 1.0 if word in want.main else 0.5
        full += weight
        for place, tokens in held.items():
            if any(has(word, token) for token in tokens):
                found.setdefault(place, []).append(word)
                got += weight
                total += weight * PLACES[place]
                break
    if got < 0.4 * full or not any(word in want.main for words in found.values() for word in words):
        return 0.0, ""
    return round(total / full + bonus, 3), "; ".join(f"{', '.join(words)} in the {place}" for place, words in found.items())


# ---------------------------------------------------------------- licenses


def license_of(address: Any) -> License | None:
    """The license a Creative Commons address names, or nothing where it is not one this script accepts."""
    found = re.match(r"https?://(?:www\.)?creativecommons\.org/(.+?)/?(?:deed\.[a-z_-]+|legalcode.*)?$", str(address or "").strip().lower())
    if not found:
        return None
    path = found[1].rstrip("/")
    if by := re.fullmatch(r"licenses/by/(\d\.\d)(?:/[a-z]{2,3}(?:-[a-z]+)?)?", path):
        return License(f"CC BY {by[1]}", f"https://creativecommons.org/{path}/", True)
    if path == "publicdomain/zero/1.0":
        return License("CC0 1.0", f"https://creativecommons.org/{path}/", False)
    if path in ("publicdomain/mark/1.0", "licenses/publicdomain", "publicdomain"):
        return License("Public domain", "https://creativecommons.org/publicdomain/mark/1.0/", False)
    return None


# ---------------------------------------------------------------- the web


def public(host: str, url: str) -> bool:
    """Whether every address a host's name leads to is one of the public internet.

    Where this machine has no names of its own and a proxy looks them up, the
    list of hosts alone decides.
    """
    try:
        found = {entry[4][0] for entry in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    except OSError:
        return bool(requests.utils.get_environ_proxies(url).get("https"))
    return bool(found) and all(ipaddress.ip_address(str(one).split("%")[0]).is_global for one in found)


def waited(answer: requests.Response) -> float:
    """The seconds a library asks to be left alone for; ten where it does not say."""
    said = answer.headers.get("Retry-After", "")
    if said.isdigit():
        return float(said)
    try:
        return max(1.0, (parsedate_to_datetime(said) - datetime.now(timezone.utc)).total_seconds())
    except (TypeError, ValueError):
        return 10.0


def span(seconds: float) -> str:
    """A wait in words: `40 s`, `5 min`, `10 h`."""
    return f"{seconds:.0f} s" if seconds < 90 else f"{seconds / 60:.0f} min" if seconds < 5400 else f"{seconds / 3600:.0f} h"


class Web:
    """Requests to one library, to its own hosts alone, each host checked before it is asked.

    Redirects are followed here and not by `requests`, so each step of one is
    held to the same hosts, https, and public addresses as the first. When a
    library says it is busy or has had enough requests, it is asked again
    after the wait it names, up to `patience` seconds in all, and never sooner.
    """

    def __init__(self, hosts: Iterable[str], patience: float = PATIENCE) -> None:
        self.hosts = tuple(hosts)
        self.patience = patience
        self.session = requests.Session()
        self.session.headers["User-Agent"] = AGENT

    def checked(self, url: str) -> str:
        """An address that may be asked, over https; anything else is refused."""
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        if parts.scheme not in ("http", "https") or parts.username or parts.port not in (None, 80, 443):
            raise Refused(f"the address {plain(url, 80)} is not a plain web address.")
        if not any(host == one or (one.startswith(".") and host.endswith(one)) for one in self.hosts):
            raise Refused(f"it leads to {plain(host, 60)}, which is not one of the library's own hosts.")
        if not public(host, url):
            raise Refused(f"{host} has no public address here.")
        return parts._replace(scheme="https", netloc=host).geturl()

    def pause(self, seconds: float) -> None:
        """Wait as long as a library asks, or refuse where that is longer than this search has."""
        if seconds > self.patience:
            raise Refused(f"it is over its free limit for now; try again in {span(seconds)}.")
        self.patience -= seconds
        time.sleep(seconds)

    def open(self, url: str, **params: Any) -> requests.Response:
        """The answer at an address, its body not read yet."""
        hops = 0
        while True:
            url = self.checked(url)
            try:
                answer = self.session.get(url, params=params or None, stream=True, allow_redirects=False, timeout=(10, 30))
            except requests.RequestException as error:
                raise Refused(f"it does not answer ({type(error).__name__}).") from None
            if answer.is_redirect:
                hops += 1
                answer.close()
                if hops > MAX_HOPS:
                    raise Refused("it redirects without end.")
                url, params = urljoin(url, answer.headers["Location"]), {}
            elif answer.status_code in (429, 503):
                answer.close()
                self.pause(waited(answer))
            elif answer.status_code != 200:
                answer.close()
                raise Refused("it has no such item." if answer.status_code == 404 else f"it refused with HTTP {answer.status_code}.")
            else:
                return answer

    def body(self, answer: requests.Response, most: int) -> Iterable[bytes]:
        """An answer's bytes as they come, refused past `most` of them or past the time a download may take."""
        until, size = time.monotonic() + SLOWEST, 0
        with answer:
            if int(answer.headers.get("Content-Length") or 0) > most:
                raise Refused(f"it is over {most // 1024 ** 2} MB.")
            try:
                for chunk in answer.iter_content(1 << 16):
                    size += len(chunk)
                    if size > most:
                        raise Refused(f"it is over {most // 1024 ** 2} MB.")
                    if time.monotonic() > until:
                        raise Refused(f"it took over {SLOWEST // 60} minutes.")
                    yield chunk
            except requests.RequestException as error:
                raise Refused(f"the download broke off ({type(error).__name__}).") from None

    def data(self, url: str, **params: Any) -> Any:
        """The JSON at an address."""
        try:
            return json.loads(b"".join(self.body(self.open(url, **params), MAX_ANSWER)))
        except ValueError:
            raise Refused("its answer was not data.") from None


# ---------------------------------------------------------------- the libraries


def openverse_read(record: dict[str, Any]) -> Item | None:
    """An Openverse record as an item, or nothing where its license or its file will not do."""
    license_ = license_of(record.get("license_url"))
    # Its `license` field and its deed say the same thing twice; where they differ, neither is taken
    if license_ is None or record.get("license") not in ("by", "cc0", "pdm") or (record["license"] == "by") != license_.credit:
        return None
    return Item(f"openverse:{record['id']}", plain(record.get("title")) or "untitled", plain(record.get("creator"), 60) or UNNAMED,
                record["duration"] / 1000 if record.get("duration") else None, license_,
                str(record.get("foreign_landing_url") or ""), str(record.get("url") or ""))


def openverse_search(web: Web, want: Want) -> list[Item]:
    """Freesound's recordings through Openverse, in one request, since a day has few."""
    found = web.data("https://api.openverse.org/v1/audio/", q=" ".join(want.main), source="freesound", license="by,cc0,pdm", page_size=20)
    items = []
    for record in found.get("results", []):
        if item := openverse_read(record):
            tags = [tag.get("name") for tag in record.get("tags") or []]
            item.score, item.why = match(want, 0.3, title=item.title, tags=tags)
            items.append(item)
    return items


def openverse_item(web: Web, name: str) -> Item:
    """One Openverse record."""
    if not re.fullmatch(r"[0-9a-f-]{36}", name):
        raise Refused("it is not an Openverse id.")
    if item := openverse_read(web.data(f"https://api.openverse.org/v1/audio/{name}/")):
        return item
    raise Refused("its record names no license that allows commercial use and changes.")


def commons(web: Web, **params: Any) -> list[dict[str, Any]]:
    """The file pages a query of the Wikimedia Commons API finds, best first."""
    while True:
        found = web.data("https://commons.wikimedia.org/w/api.php", action="query", format="json", formatversion=2,
                         prop="imageinfo", iiprop="url|size|mime|extmetadata", iiextmetadatalanguage="en", **params)
        if "error" not in found:
            return sorted(found.get("query", {}).get("pages", []), key=lambda page: page.get("index", 0))
        if "busy" not in str(found["error"].get("code")):
            raise Refused(f"it refused the search ({plain(found['error'].get('code'), 60)}).")
        web.pause(8)


def commons_read(page: dict[str, Any]) -> tuple[Item, str] | None:
    """A Commons file page as an item and its description, or nothing where its license will not do.

    A file with a restriction beside its license (a trademark, a person's
    rights) is left out as well.
    """
    info = (page.get("imageinfo") or [{}])[0]
    held = {name: value.get("value") for name, value in (info.get("extmetadata") or {}).items()}
    code = str(held.get("License") or "").lower()
    if code == "pd" or (code == "cc0" and not held.get("LicenseUrl")):
        deed = f"https://creativecommons.org/publicdomain/{'zero' if code == 'cc0' else 'mark'}/1.0/"
    else:
        deed = held.get("LicenseUrl")
    license_ = license_of(deed)
    agrees = license_ is not None and (re.fullmatch(r"cc-by-\d\.\d(-[a-z]{2,3})?", code) if license_.credit else code in ("pd", "cc0", "cc-zero"))
    if license_ is None or not agrees or plain(held.get("Restrictions")) or not str(info.get("mime")).startswith(("audio/", "application/ogg")):
        return None
    title = re.sub(r"^File:|\.[a-z0-9]{2,5}$", "", str(page.get("title")))
    item = Item(f"commons:{page['pageid']}", plain(title), plain(held.get("Artist"), 60) or UNNAMED, info.get("duration"), license_,
                str(info.get("descriptionurl") or ""), str(info.get("url") or ""))
    return item, f"{plain(held.get('ImageDescription'), 400)} {str(held.get('Categories') or '').replace('|', ' ')}"


def commons_search(web: Web, want: Want) -> list[Item]:
    """Sound files of Wikimedia Commons with any of the words, the ones with all of them first by its own ranking."""
    found = commons(web, generator="search", gsrnamespace=6, gsrlimit=50,
                    gsrsearch=f'{" OR ".join(want.main)} -pronunciation -"Lingua Libre" filetype:audio')
    items = []
    for page in found:
        if (read := commons_read(page)) and not PRONOUNCED.match(read[0].title):
            item, about = read
            item.score, item.why = match(want, 0.2, title=item.title, description=about)
            items.append(item)
    return items


def commons_item(web: Web, name: str) -> Item:
    """One file page of Wikimedia Commons."""
    if not re.fullmatch(r"\d{1,12}", name):
        raise Refused("it is not a Wikimedia Commons id.")
    pages = commons(web, pageids=name)
    if not pages or pages[0].get("missing"):
        raise Refused("it has no such item.")
    if read := commons_read(pages[0]):
        return read[0]
    raise Refused("its record names no license that allows commercial use and changes.")


def length_of(value: Any) -> float | None:
    """A length as the Archive and NASA write it, in seconds or as `H:MM:SS` or `M:SS`; nothing where there is none."""
    total = 0.0
    try:
        for part in str(value).split(":"):
            total = total * 60 + float(part)
    except ValueError:
        return None
    return total if 0 < total < math.inf else None


def listed(value: Any) -> list[str]:
    """A field of the Archive's records, which is a text or a list of them, as a list."""
    return [str(one) for one in value] if isinstance(value, list) else [str(value)] if value else []


def archive_license(record: dict[str, Any]) -> License | None:
    """The license an Archive record declares, or nothing where it will not do.

    A public domain mark says that a work is out of copyright, and on the
    Archive anyone may say so of anything they upload, recent albums among it,
    so one is believed only of radio aporee's recordings, which their own
    authors mark.
    """
    named = listed(record.get("licenseurl"))
    found = license_of(named[0]) if len(named) == 1 else None
    if found and found.name == "Public domain" and FIELD_RECORDINGS not in listed(record.get("collection")):
        return None
    return found


def archive_files(web: Web, name: str) -> tuple[dict[str, Any], License | None, list[dict[str, Any]]]:
    """An Archive item's own record, its license, and the sounds its uploader put in it."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,120}", name):
        raise Refused("it is not an Internet Archive id.")
    found = web.data(f"https://archive.org/metadata/{name}")
    record = found.get("metadata") or {}
    if not record or found.get("is_dark"):
        raise Refused("it has no such item.")
    files = [one for one in found.get("files", []) if one.get("source") == "original" and SOUND_FILE.search(str(one.get("name")))
             and one.get("private") != "true" and int(one.get("size") or 0) <= MAX_BYTES]
    return record, archive_license(record), files


def archive_read(name: str, record: dict[str, Any], license_: License, file: dict[str, Any], alone: bool) -> Item:
    """One sound of an Archive item. In an item of several, the file's own title is part of its name."""
    own = plain(file.get("title") or Path(str(file["name"])).stem.replace("_", " "))
    title = plain(record.get("title")) or name
    return Item(f"archive:{name}/{hashlib.sha1(str(file['name']).encode()).hexdigest()[:6]}", title if alone else plain(f"{own} ({title})"),
                plain(record.get("creator"), 60) or UNNAMED, length_of(file.get("length")), license_,
                f"https://archive.org/details/{name}", f"https://archive.org/download/{name}/{quote(str(file['name']))}")


def archive_search(web: Web, want: Want) -> list[Item]:
    """The Archive's sounds: a search for all the words and one for any of them, then the records of the best answers, three at a time."""
    every, some = " AND ".join(want.main), " OR ".join(want.main)
    records: dict[str, dict[str, Any]] = {}
    broad = f"subject:({every}) OR description:({every}) OR (collection:({FIELD_RECORDINGS}) AND title:({some}))"
    if want.soft:
        broad += f" OR (title:({some}) AND title:({' OR '.join(want.soft)}))"
    for words in (f"title:({every})", broad):
        found = web.data(
            "https://archive.org/advancedsearch.php", output="json", rows=60,
            q=f"mediatype:(audio) AND NOT collection:({UNWANTED}) AND ({words}) AND "
              rf"(licenseurl:(*publicdomain\/zero* OR *licenses\/by\/*) OR collection:({FIELD_RECORDINGS}))",
            **{"fl[]": ["identifier", "title", "subject", "description", "licenseurl", "collection"]})
        records |= {record["identifier"]: record for record in found.get("response", {}).get("docs", [])}
    ranked = []
    for record in records.values():
        if archive_license(record):
            bonus = 0.4 if FIELD_RECORDINGS in listed(record.get("collection")) else 0.0
            ranked.append((match(want, bonus, title=record.get("title"), tags=record.get("subject"), description=record.get("description")), record))
    ranked.sort(key=lambda one: -one[0][0])

    def opened(one: tuple[tuple[float, str], dict[str, Any]]) -> list[Item]:
        """The sounds of one answer worth listing: its only file, or the two whose own titles answer the search best."""
        (score, why), name = one[0], one[1]["identifier"]
        try:
            record, license_, files = archive_files(web, name)
        except Refused:
            return []
        items = []
        for file in files if license_ else []:
            item = archive_read(name, record, license_, file, len(files) == 1)
            item.score, item.why = score, why
            if want.fits(item.seconds):
                items.append((match(want, title=f"{file.get('title') or ''} {file['name']}")[0], item))
        items.sort(key=lambda pair: -pair[0])
        return [item for _, item in items[:2]]

    with ThreadPoolExecutor(3) as pool:
        return [item for items in pool.map(opened, [one for one in ranked if one[0][0] > 0][: want.count + 6]) for item in items]


def archive_item(web: Web, name: str) -> Item:
    """One sound of the Archive, by its item and the mark of its file."""
    name, _, mark = name.partition("/")
    record, license_, files = archive_files(web, name)
    if license_ is None:
        raise Refused("its record names no license that allows commercial use and changes.")
    for file in files:
        item = archive_read(name, record, license_, file, len(files) == 1)
        if item.id.endswith(f"/{mark}"):
            return item
    raise Refused("it has no such item.")


def nasa_read(web: Web, record: dict[str, Any]) -> Item:
    """One recording of NASA's, from its record, its metadata, and its list of files.

    NASA's records have no license field: what NASA makes is not under
    copyright in the United States, so a record is taken unless it speaks of
    someone's. The file is the original, or the 128 kbit/s MP3 of a large one.
    """
    name = str(record["nasa_id"])
    if not re.fullmatch(NASA_ID, name):
        raise Refused("it has a name that cannot be asked for.")
    if re.search(r"©|\bcopyright|all rights reserved|courtesy of", " ".join(str(record.get(key) or "") for key in ("title", "description", "secondary_creator")), re.IGNORECASE):
        raise Refused("its record speaks of someone's copyright.")
    held = web.data(f"https://images-assets.nasa.gov/audio/{quote(name)}/metadata.json")
    files = [str(one.get("href")) for one in web.data(f"https://images-api.nasa.gov/asset/{quote(name)}").get("collection", {}).get("items", [])]
    size = re.match(r"([\d.]+) ([KMG])i?B", str(held.get("File:FileSize")))
    small = size is not None and float(size[1]) * {"K": 1 / 1024, "M": 1, "G": 1024}[size[2]] < MAX_BYTES / 1024 ** 2
    order = ("~orig.", "~128k.mp3") if small else ("~128k.mp3",)
    file = next((one for kind in order for one in files if kind in one and SOUND_FILE.search(one)), None)
    if file is None:
        raise Refused("it has no file of a size to take.")
    length = next((held[key] for key in ("Composite:Duration", "QuickTime:Duration", "RIFF:Duration") if key in held), None)
    return Item(f"nasa:{name}", plain(record.get("title")), "NASA", length_of(str(length).removesuffix(" s").removesuffix(" (approx)")),
                License("Public domain (NASA)", NASA_TERMS, False), f"https://images.nasa.gov/details/{quote(name)}",
                urlsplit(file)._replace(path=quote(urlsplit(file).path, safe="/%~")).geturl())


def nasa_item(web: Web, name: str) -> Item:
    """One recording of NASA's, its record looked up by its id."""
    if not re.fullmatch(NASA_ID, name):
        raise Refused("it is not a NASA id.")
    found = web.data("https://images-api.nasa.gov/search", nasa_id=name, media_type="audio").get("collection", {}).get("items", [])
    if not found:
        raise Refused("it has no such item.")
    return nasa_read(web, found[0]["data"][0])


def nasa_search(web: Web, want: Want) -> list[Item]:
    """NASA's recordings that are not talk, the best few with their lengths."""
    found = web.data("https://images-api.nasa.gov/search", q=" ".join(want.main), media_type="audio", page_size=100)
    ranked = []
    for one in found.get("collection", {}).get("items", []):
        record = one["data"][0]
        named = f"{record.get('title')} {record.get('nasa_id')} {' '.join(record.get('keywords') or [])}"
        if not TALK.search(named) and not TALK_CHANNEL.search(str(record.get("title"))):
            # A description may be a transcript, whose words say nothing of the sound past its first lines
            ranked.append((match(want, title=record.get("title"), tags=record.get("keywords"), description=str(record.get("description"))[:300]), record))
    ranked.sort(key=lambda one: -one[0][0])

    def opened(one: tuple[tuple[float, str], dict[str, Any]]) -> Item | None:
        """One answer with its length; its record gives none only where it runs for an hour or more."""
        try:
            item = nasa_read(web, one[1])
        except Refused:
            return None
        item.score, item.why = one[0]
        return item if item.seconds is not None else None

    with ThreadPoolExecutor(3) as pool:
        return [item for item in pool.map(opened, [one for one in ranked if one[0][0] > 0][:8]) if item]


LIBRARIES = {
    "openverse": Library("Openverse", ("api.openverse.org", "cdn.freesound.org"), openverse_search, openverse_item),
    "commons": Library("Wikimedia Commons", ("commons.wikimedia.org", "upload.wikimedia.org"), commons_search, commons_item),
    "archive": Library("Internet Archive", ("archive.org", ".archive.org"), archive_search, archive_item),
    "nasa": Library("NASA", ("images-api.nasa.gov", "images-assets.nasa.gov"), nasa_search, nasa_item),
}


# ---------------------------------------------------------------- finding


def found_in(name: str, want: Want) -> tuple[list[Item], str]:
    """One library's answer to a search, or the line that says why it gave none."""
    library = LIBRARIES[name]
    try:
        return library.search(Web(library.hosts), want), ""
    except Refused as refusal:
        return [], f"{library.name}: {refusal}"
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        return [], f"{library.name}: its answer was not as expected ({type(error).__name__})."


def find(want: Want, names: list[str], free: bool) -> tuple[list[Item], list[str], list[str]]:
    """The best sounds of the libraries asked, the lines of those that failed, and the names of those that answered."""
    with ThreadPoolExecutor(len(names)) as pool:
        answers = list(pool.map(lambda name: found_in(name, want), names))
    best: dict[tuple[str, str], Item] = {}
    for items, _ in answers:
        for item in items:
            if item.score > 0 and want.fits(item.seconds) and not (free and item.license.credit):
                same = (item.title.lower(), item.author.lower())
                if same not in best or item.score > best[same].score:
                    best[same] = item
    ranked = sorted(best.values(), key=lambda item: (-item.score, item.id))
    return ranked[: want.count], [line for _, line in answers if line], [name for name, (_, line) in zip(names, answers) if not line]


def clock(seconds: float | None) -> str:
    """A length as `M:SS`, with a decimal where it is under ten seconds."""
    if seconds is None:
        return "length unknown"
    return f"{seconds:.1f} s" if seconds < 10 else f"{int(round(seconds) // 60)}:{round(seconds) % 60:02}"


def answer(query: str, want: Want, items: list[Item], lines: list[str], answered: list[str]) -> str:
    """What a search prints."""
    said = [f"{len(items) or 'Nothing'} found for \"{plain(query)}\", looking for {', '.join((*want.main, *want.soft))}"]
    for place, item in enumerate(items, 1):
        said += [f"{place:2}  {shlex.quote(item.id)}  {clock(item.seconds)}  {item.license.name}{', credit needed' if item.license.credit else ''}",
                 f"    {item.title}, by {item.author}", f"    {item.page}", f"    matched {item.why}"]
    said += lines
    titled = items[0].why.partition(" in the title")[0].split(", ") if items else []
    if items and not set(want.main) <= set(titled):
        said.append("No title has all of it: try other words for the same thing, such as hum, drone, or rumble.")
    if items:
        said.append(f"Bring one in: cutroom sounds get {shlex.quote(items[0].id)}")
    elif answered:
        said.append("Try fewer words, and the thing that makes the sound.")
    if any(item.id.startswith("openverse:") for item in items):
        said.append("Freesound's recordings are found with Openverse, which does not endorse or certify this.")
    return "\n".join(said)


# ---------------------------------------------------------------- fetching


def probed(path: Path, most: float) -> tuple[str, float]:
    """The extension a downloaded sound is kept under and its length, from what is in it and never from its name."""
    done = capture("ffprobe", "-v", "error", *READING, "-show_entries", "format=format_name,duration:stream=codec_type", "-of", "json", str(path))
    said = json.loads(done.stdout or "{}")
    kind = CONTAINERS.get(str(said.get("format", {}).get("format_name")).split(",")[0])
    if done.returncode or not kind or not any(one.get("codec_type") == "audio" for one in said.get("streams", [])):
        raise Refused("what came is not a sound.")
    length = length_of(said["format"].get("duration"))
    if length is None:
        raise Refused("what came has no length.")
    if length > most:
        raise Refused(f"it is {clock(length)} long, over the {clock(most)} allowed; --max-seconds allows more.")
    return kind, length


def measured(path: Path) -> dict[str, Any]:
    """What `cutroom levels` measures of a sound; one that is empty is refused, and the sounds after it are still fetched."""
    try:
        return measure(str(path), [])
    except SystemExit as end:
        raise Refused(f"it cannot be measured: {plain(end.code)}") from None


def converted(source: Path, target: Path, most: float, target_lufs: float | None) -> dict[str, Any]:
    """Write a sound as 48 kHz, 24-bit WAV, at most two channels, with nothing of the file's own metadata, and measure it."""
    level = measured(source)["lufs"] if target_lufs is not None else None
    raised = level is not None and target_lufs is not None
    done = capture("ffmpeg", "-nostdin", "-v", "error", "-y", *READING, "-i", str(source), "-map", "0:a:0", "-map_metadata", "-1", "-t", str(most + 1),
                   *(["-af", leveled(level, target_lufs)] if raised else []), "-ar", "48000", "-c:a", "pcm_s24le",
                   "-f", "wav", str(target))
    if done.returncode:
        raise Refused(f"it could not be converted: {failure(done)}")
    return {**measured(target), "normalized": raised}


def named(item: Item) -> str:
    """The name a sound is kept under: its title in plain letters, and a mark of its id."""
    return f"{'-'.join(words_of(item.title))[:48].strip('-') or 'sound'}-{hashlib.sha1(item.id.encode()).hexdigest()[:6]}"


def credit_line(entry: dict[str, Any]) -> str:
    """The credit of a sound as it is published: title, author, page, license, and what was changed."""
    return (f"\"{entry['title']}\" by {entry['author']}, {entry['page']}, {entry['license']} ({entry['license_url']}), "
            f"converted to WAV{' and leveled' if entry['normalized'] else ''}")


def credited(folder: Path, entry: dict[str, Any]) -> None:
    """Add a sound to the folder's `credits.json` and `credits.md`, in place of what they said of it before.

    A line of `credits.md` is known by the id in it; everything else a person
    wrote there stays.
    """
    data, page = folder / "credits.json", folder / "credits.md"
    entries = load_json(data) if data.is_file() else []
    fresh = folder / ".credits.new"
    save_json(fresh, [one for one in entries if one.get("id") != entry["id"]] + [entry])
    os.replace(fresh, data)
    lines = page.read_text(encoding="utf-8").splitlines() if page.is_file() else [
        "# Sounds", "", "Where each sound in this folder comes from. Those under CC BY must be credited where the work is published.", ""]
    lines = [line for line in lines if f"`{entry['id']}`" not in line]
    lines.append(f"- `{entry['file']}`: {credit_line(entry)} `{entry['id']}`{' **credit needed**' if entry['credit_needed'] else ''}")
    fresh.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(fresh, page)


def get(name: str, folder: Path, most: float, target_lufs: float | None) -> dict[str, Any]:
    """Bring one sound in: its record read again, its file checked in a new folder of its own, and its credit written.

    An original that is already here is not downloaded again.
    """
    library = LIBRARIES.get(name.partition(":")[0])
    if library is None:
        raise Refused("it is not an id: an id is printed by a search, such as commons:23999405.")
    web = Web(library.hosts, RESOLVE)
    item = library.item(web, name.partition(":")[2])
    if item.seconds is not None and item.seconds > most:
        raise Refused(f"it is {clock(item.seconds)} long, over the {clock(most)} allowed; --max-seconds allows more.")
    originals = folder / "originals"
    originals.mkdir(parents=True, exist_ok=True)
    stem = named(item)
    with TemporaryDirectory(prefix=".fetching-", dir=folder) as scratch:
        source = held = next(iter(sorted(originals.glob(f"{stem}.*"))), None)
        if source is None:
            source = Path(scratch) / "download"
            with source.open("xb") as file:
                for chunk in web.body(web.open(item.file), MAX_BYTES):
                    file.write(chunk)
        kind, seconds = probed(source, most)
        ready = Path(scratch) / "ready.wav"
        level = converted(source, ready, most, target_lufs)
        if held is None:
            held = originals / f"{stem}.{kind}"
            os.replace(source, held)
        os.replace(ready, folder / f"{stem}.wav")
    entry = {"id": item.id, "file": f"{stem}.wav", "original": f"originals/{held.name}", "title": item.title, "author": item.author,
             "license": item.license.name, "license_url": item.license.url, "credit_needed": item.license.credit, "page": item.page,
             "seconds": round(seconds, 2), "normalized": level["normalized"]}
    credited(folder, entry)
    return {**entry, "path": str(folder / entry["file"]), "lufs": level["lufs"], "max_db": level.get("max_db")}


def brought(entry: dict[str, Any]) -> str:
    """What `get` prints of a sound it brought in."""
    level, peak = entry["lufs"], entry["max_db"]
    # -70 is where the measure stops, on silence and on a sound under 0.4 s
    known = level is not None and level > -70
    said = [f"{entry['path']}  {clock(entry['seconds'])}, " + (f"{level:.1f} LUFS" if known else "too short or too quiet to have a loudness"),
            f"  {'CREDIT' if entry['credit_needed'] else 'from'}: {credit_line(entry)}"]
    if peak is not None and peak < -60:
        said.append("  WARNING: it is silent, or next to it.")
    elif known and level < -27 and not entry["normalized"]:
        said.append("  It is quiet: --normalize brings it up.")
    return "\n".join(said)


# ---------------------------------------------------------------- the command


def main() -> None:
    """Search, or bring sounds in. Exit 1 where nothing was found or a sound was not had, and 2 for wrong arguments."""
    fetching = sys.argv[1:2] == ["get"]
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], usage='cutroom sounds "WORDS" [options]\n       cutroom sounds get ID... [options]')
    ap.add_argument("words", nargs="+", metavar="WORDS | get ID...", help="what to look for, or the ids to bring in")
    ap.add_argument("--max-seconds", type=float, default=MAX_SECONDS, help=f"the longest sound to list or to take ({MAX_SECONDS})")
    ap.add_argument("--json", action="store_true", help="print the same as JSON")
    if fetching:
        ap.add_argument("--to", type=Path, default=Path("sounds"), metavar="FOLDER", help="where to put them (sounds)")
        ap.add_argument("--normalize", nargs="?", type=float, const=LOUDNESS, metavar="LUFS", help=f"bring each to this loudness ({LOUDNESS:g})")
    else:
        ap.add_argument("--count", type=int, default=8, help="how many to list (8)")
        ap.add_argument("--min-seconds", type=float, default=0, help="the shortest sound to list")
        ap.add_argument("--no-credit", action="store_true", help="only CC0 and public domain, which need no credit")
        ap.add_argument("--source", action="append", choices=sorted(LIBRARIES), help="ask this library alone; repeat for more")
    args = ap.parse_args()
    if fetching:
        names = list(dict.fromkeys(args.words[1:]))
        if not names:
            ap.error("name one or more ids, as a search prints them")
        if args.normalize is not None and not -40 <= args.normalize <= -5:
            ap.error("--normalize is a loudness in LUFS, from -40 to -5")
        done, failed = [], []
        for name in names:
            try:
                done.append(get(name, args.to, args.max_seconds, args.normalize))
            except Refused as refusal:
                failed.append({"id": name, "error": str(refusal)})
            except (KeyError, TypeError, ValueError, AttributeError) as error:
                failed.append({"id": name, "error": f"its record was not as expected ({type(error).__name__})."})
        if args.json:
            print(json.dumps(done + failed, ensure_ascii=False, indent=1))
        else:
            for entry in done:
                print(brought(entry))
            for one in failed:
                print(f"NOT HAD: {one['id']}: {one['error']}")
            if done:
                print(f"Credits: {args.to / 'credits.md'}. Hear {'it' if len(done) == 1 else 'each'} with: cutroom listen {shlex.quote(done[0]['path'])}")
        sys.exit(1 if failed else 0)
    if not 1 <= args.count <= 30:
        ap.error("--count is 1 to 30")
    query = " ".join(args.words)
    try:
        want = wanted(query, args.count, args.min_seconds, args.max_seconds)
    except Refused as refusal:
        ap.error(str(refusal))
    items, lines, answered = find(want, args.source or list(LIBRARIES), args.no_credit)
    if args.json:
        print(json.dumps({"query": query, "words": [*want.main, *want.soft], "found": [asdict(item) for item in items], "failed": lines}, ensure_ascii=False, indent=1))
    else:
        print(answer(query, want, items, lines, answered))
    sys.exit(0 if items else 1)


if __name__ == "__main__":
    main()
