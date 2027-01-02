# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Mail to the operator before the workspace Volume fills up; nobody else is told, and no page or API says it.

Every account's files are on one Modal Volume, so when it can take no more, no
project can save a new file. Two things are watched (`check`, once an hour from
`watch_storage` in `app.py`):

- **files**: how many files and folders there are, of the most the Volume
  holds. Both are the file system's own figures (`statvfs`), read at once. A
  version 1 Volume holds 500,000, and a version 2 Volume says a number so large
  that this never mails there, so the same check serves both.
- **size**: how many bytes there are, of what Modal stores at no charge
  (`FREE_BYTES`). `statvfs` does not say it, so it is counted by walking the
  Volume (`survey`), once a day (`SURVEY_HOUR`).

Past `NOTICE_AT` the operator gets a notice, and another each week it stays
there; past `URGENT_AT` the mail is marked urgent and goes out every day
(`due`). The first urgent mail does not wait for the notice's week. What was
last sent is kept in `state`, a mapping that outlives the container (a Modal
Dict), and is forgotten once the share is back under `CLEARED_AT`, a little
below the notice's, so a share that wavers around the line does not mail at
every crossing. It is written only after Resend took the mail, so one that
failed goes out at the next hour's check; a lost entry costs one mail too many,
never one too few.

A mail names the folders that hold the most, which the walk counts, a project's
by its name. The address is the deployment's (`Config.alert_email`); without
one, or without mail, a share past a line is logged as an ERROR instead.
"""

from __future__ import annotations

import os
import stat
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Callable, MutableMapping

import mail
from volume_walk import walk

FILES, SIZE = "files", "size"
NOTICE, URGENT = "notice", "urgent"
# The shares from which each mail goes out, and the one under which what was sent is forgotten
NOTICE_AT, URGENT_AT, CLEARED_AT = 0.70, 0.85, 0.65
# How long after a mail the next of the same level goes out, and how much earlier an hourly check may find it due
AGAIN = {NOTICE: timedelta(days=7), URGENT: timedelta(days=1)}
SLACK = timedelta(minutes=30)
# What Modal stores a month at no charge, 1 TiB (https://modal.com/pricing)
FREE_BYTES = 1 << 40
# The UTC hour whose check also counts the size
SURVEY_HOUR = 9
# How many of the fullest folders a mail names
FOLDERS_NAMED = 6


@dataclass(frozen=True)
class Folder:
    """What one holder of files has on the Volume (`holder`): its path, its files and folders, and its bytes."""

    path: str
    files: int
    size: int


@dataclass(frozen=True)
class Survey:
    """A walk of the Volume: its bytes, its fullest folders first, and how much could not be read."""

    size: int
    folders: list[Folder]
    unread: int


def capacity(root: str) -> tuple[int, int]:
    """The files and folders on the file system at `root`, and the most it holds, as it says itself; zeros where it says none."""
    found = os.statvfs(root)
    return max(0, found.f_files - found.f_ffree), found.f_files


def holder(parts: tuple[str, ...]) -> str:
    """The folder an entry is counted under: a person's project, another folder of a person's, or the second level of any other."""
    if parts[0] != "users":
        return "/".join(parts[:2])
    return "/".join(parts[:4] if parts[2:3] == ("projects",) else parts[:3])


def survey(root: str) -> Survey:
    """Count every file and folder under `root` by who holds it (`volume_walk.walk`)."""
    files: Counter[str] = Counter()
    sizes: Counter[str] = Counter()
    found, unread = walk(root)
    for path, facts in found:
        key = holder(tuple(path.split("/")))
        files[key] += 1
        sizes[key] += facts.st_size if stat.S_ISREG(facts.st_mode) else 0
    return Survey(sum(sizes.values()), [Folder(path, count, sizes[path]) for path, count in files.most_common()], len(unread))


def due(last: dict[str, Any] | None, share: float, now: datetime) -> str | None:
    """The mail a share calls for now, given the last one sent about it (`level` and `at`), or `None`."""
    if share < NOTICE_AT:
        return None
    level = URGENT if share >= URGENT_AT else NOTICE
    if last is None or (level == URGENT and last["level"] == NOTICE):
        return level
    return level if now - datetime.fromisoformat(last["at"]) >= AGAIN[level] - SLACK else None


def named(service: Any, folders: list[Folder]) -> list[tuple[str, str]]:
    """Folders as a mail lists them: a project's name where its row is there, else its path, each with what it holds.

    The names are a courtesy, so a database that does not answer leaves the
    paths and never holds the mail up.
    """
    ids = {folder.path: folder.path.split("/")[3] for folder in folders if folder.path.startswith("users/") and folder.path.count("/") == 3}
    names: dict[str, str] = {}
    if ids:
        try:
            rows = service.store.rows("projects", select="id,name", id=f"in.({','.join(sorted(set(ids.values())))})")
            names = {str(row["id"]): str(row["name"]) for row in rows}
        except Exception as error:
            print(f"watch_storage: the projects' names could not be read: {type(error).__name__}")
    return [
        (names.get(ids.get(folder.path, ""), "") or folder.path, f"{folder.files:,} files and folders, {folder.size / 1e9:,.1f} GB")
        for folder in folders
    ]


def check(
    service: Any,
    root: str,
    state: MutableMapping[str, Any],
    now: datetime,
    test: bool = False,
    say: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Measure the Volume mounted at `root` and mail the operator what is due; what was measured and what was sent.

    `test` sends one mail that says it is a test, with the real figures,
    whatever the share, and leaves `state` as it is.

    Raises:
        mail.MailError: Resend did not take a mail; `state` still says it was not sent, so the next check
            that measures it tries again.
    """
    used, most = capacity(root)
    shares = {FILES: used / most if most else 0.0}
    if not (service.config.mail and service.config.alert_email):
        if shares[FILES] >= NOTICE_AT:
            say(f"watch_storage: ERROR: the storage is {shares[FILES]:.0%} full, and no mail says so: set MOODY_ALERT_EMAIL")
        return {"files": used, "most_files": most, "size": None, "sent": []}
    looked = survey(root) if test or now.hour == SURVEY_HOUR or due(state.get(FILES), shares[FILES], now) else None
    if looked is not None:
        shares[SIZE] = looked.size / FREE_BYTES
        if looked.unread:
            say(f"watch_storage: {looked.unread} entries could not be read, so the size is at least {looked.size:,} bytes")
    sent = []
    for kind, share in shares.items():
        if test:
            level = NOTICE if kind == FILES else None
        else:
            level = due(state.get(kind), share, now)
            if share < CLEARED_AT and state.get(kind) is not None:
                del state[kind]
        if level is None or looked is None:
            continue
        fullest = sorted(looked.folders, key=lambda folder: folder.files if kind == FILES else folder.size, reverse=True)
        amount = (used, most) if kind == FILES else (looked.size, FREE_BYTES)
        message = mail.storage_filling(
            service.config.site_url, kind == SIZE, level == URGENT, share, *amount, named(service, fullest[:FOLDERS_NAMED]), test
        )
        key = f"storage/{'test' if test else level}/{kind}/{now:%Y-%m-%dT%H}"
        service.resend.send(service.config.mail_from, service.config.alert_email, message, key)
        sent.append(f"{kind} {'test' if test else level}")
        if not test:
            state[kind] = {"level": level, "at": now.isoformat()}
    return {"files": used, "most_files": most, "size": looked.size if looked else None, "sent": sent}
