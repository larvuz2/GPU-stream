# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""An engine that runs in the person's own browser tab, as the agent reaches it: through the project's event log.

An app whose catalog entry has a `browser` build runs inside the project's
page, in a frame of the site, with no cloud machine and no credits. Its id is
`browser:<app id>` (`engine_id`) and its tier `browser` (`TIER`), and the page
drives it through the app's own command interface, the same control protocol
the app's channel speaks on a machine. The agent's tools run in a turn's
worker on the server, so each thing a tool wants of that engine has to cross
to the person's tab and its answer has to come back. This module is that
crossing (`Page.ask`), and what the agent knows of such engines
(`Page.known`).

The transport is the log the page already reads. A turn's worker is a job
with no address of its own, and any container of the API answers any call
and holds nothing between calls, so there is nowhere a tab could keep a
connection open to the tool that waits on it. The page polls the project's
events about once a second while a turn runs, which is the one channel from
the control plane to a tab that exists, is already authenticated as the
project's person, and survives either end being replaced. So a request is an
event the tool writes, and the page answers through routes that write events
in turn:

- `browser_request` `{request, app, op, ...}`: what the tool asks. `op` is
  `open` or `close` for the engine itself, `call` for a method of its command
  interface (`method`, `params`), `screenshot`, `read` for a file the app
  holds (`path`: in its own file table, or one it exported, by its path or
  name), or `import` for library files to bring into it (`files`, each kept
  by its path in the bucket and signed for the page at each reading of the
  log, `Sessions.shown_events`).
- `browser_claim` `{request, client}`: a page took the request
  (`Sessions.claim_browser_request`). A project may be open in several tabs,
  and the database keeps one claim per request, so one tab runs it.
- `browser_result` `{request, ok, result?, error?, files?}`: that page's
  answer (`Sessions.answer_browser_request`), one per request. `files` names
  what it uploaded for the request under the project's `browser/<app>/`
  folder of the bucket: a file is too large for the log, so a screenshot or
  an export travels beside it and the answer says where.
- `browser_state` `{app, state, error?}`: what the page says its engine is
  (`Sessions.browser_state`). The newest per app is what is known of it.

The tool then waits by reading the log, about twice a second
(`POLL_SECONDS`), first for the claim and then for the answer, each a read
the database answers from the index that keeps it unique. A request no page
claims within `CLAIM_SECONDS` has no page to run it: the person's tab is
closed, or it is in the background, where a browser gives the app no frames
and every command would hang (measured on FilmCraft's browser build; the
page answers at once with an error rather than hang, and a tab that cannot
even poll claims nothing). The tool then claims the request itself, as
`NO_PAGE`, so that a page arriving a moment later finds it taken and never
runs a command the agent was already told had failed; it records the engine
as `closed`, and it refuses with what the person does about it. Should a
page's claim land in that same moment, the database keeps the page's and the
wait goes on. A wait for a claim that ends any other way (the turn stopped,
the log could not be read) withdraws the request the same way. Once claimed,
the answer has `RESULT_SECONDS` for its operation and `FILE_SECONDS` more
for each file the request carries (`waits`), and a result that is not `ok`
is refused with the page's own words. Between looks the wait asks
whether the turn still runs, so a turn the person stops is over within a
poll (`Stopped`).

The page also keeps, in that folder of the bucket, the project file its
engine saved and a manifest of what the engine holds (`MANIFEST`,
`manifest`), which is how the work leaves the tab for a machine when it needs
one: the tab has no shell and no folder to copy from. The catalog names the
ending of each app's project file (`browser.project`), under which the page
saves an app's first project, and every app but FilmCraft keeps only the
document in front. An app it names none for has no Save of its own in the
tab and keeps nothing with the project (LightCraft), which is how
`engine_send` knows there is nothing to carry from it.

An app the catalog marks `tab: "game"` (Three.js) runs in the page too, in
the game frame, and is reached the same way, under the same id: it is no
fetched build and opens with its project, so a request for it is answered by
the page's game, which says only `open`, `screenshot`, and the `call` of
`game.state` and of `game.settled` (what the page made of a revision of the
game's manifest, once it applied it: the game tools' own look), and refuses
the rest with what to use instead.

Nothing here knows what a method of an app does: what a tool makes of an
answer is the tool's (`agent.py`). What holds for one app's build for the
browser and not for every one is listed here, by app and as measured
(`MEASURED`, and `REOPENED` for how its saved project opens on a machine), so
that the model is told it in one wording wherever it is told.
"""

from __future__ import annotations

import json
import time
import uuid
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any, Callable, Iterable

from service import BROWSER_NO_PAGE, BROWSER_TIER, Refused, Taken, is_id

# The tier of an engine that runs in the person's browser, as `engine_start` takes it
TIER = BROWSER_TIER
# How such an engine's id begins, before its app's id
ID_PREFIX = "browser:"
# How often a waiting tool reads the log, in seconds
POLL_SECONDS = 0.5
# How long a request waits for a page to claim it, which a page that polls every second does well within
CLAIM_SECONDS = 15.0
# How long a claimed request waits for its answer, by operation: an app's first frame and a long command take time, a
# screenshot does not, and an import fetches every file it is given
RESULT_SECONDS = {"open": 120.0, "call": 120.0, "screenshot": 30.0, "read": 120.0, "import": 300.0, "close": 15.0}
# How much longer a request waits for each file it carries, by operation: an app with no import of its own is handed
# each file as a dropped file is, and the page waits up to 30 seconds for it to show it took one (10 on LightCraft),
# which is how long a file it does not read costs
FILE_SECONDS = {"import": 30.0}
# Who a request is claimed by when no page claimed it in time, so that none runs it afterwards
NO_PAGE = BROWSER_NO_PAGE
# The state a page announces for an engine that is up
READY = "ready"
# The file in which a page keeps what its engine holds, under the project's folder for the app in the bucket; the
# most of it that is read, the most media it may list, and the longest a file's name in it may be
MANIFEST = "manifest.json"
MANIFEST_BYTES = 256 * 1024
MANIFEST_MEDIA = 500
NAME_CHARACTERS = 255
# What a tool is told where no page claimed its request, and where a page said an operation failed without saying why
NO_PAGE_ANSWERED = (
    "No page answered. This engine runs in the person's own browser tab, and that tab is closed or in the background, "
    "where it cannot answer. Ask them to open the project and keep its tab in front, then try again; or start the "
    "engine on a cloud machine (engine_start with a machine tier) to go on without them."
)
# What a tool is told where no page claimed a request for an app that runs in no other place (`Page.tab_only`)
NO_PAGE_ONLY = (
    "No page answered. This engine runs in the person's own browser tab alone, and that tab is closed or in the "
    "background. Do not wait for it: make what you need another way and say so, or ask them to open the project and "
    "keep its tab in front, then try again."
)
FAILED_UNSAID = "The engine in the person's browser could not do that, and did not say why."
# What the model is told of one app's build for the browser beyond what holds for every one, by app id: where its
# files are, what it takes in, keeps, and does not do, and what needs its cloud engine, as measured on that build
# (FilmCraft 0.20.1, CADCraft 0.20.1, VectorCraft 0.24.1, LightCraft 0.21.1, the Score Room 1.0.0); a game's is in the turn's state
# (`game.state_lines`), since only a project whose kind plays it has one open
MEASURED = {
    "filmcraft": (
        "FilmCraft in the browser keeps its files in a table of its own (/files/<name> for imported media, "
        "/exports/..., /projects/...) and does not export H.264 video: frames (PNG, JPEG), GIF, WAV, and MJPEG .mov "
        "export. A final H.264 export needs the cloud engine, as do proxies, mask tracking, and very large media."
    ),
    "cadcraft": (
        "CADCraft in the browser starts with no drawing open: a command that needs one says so until engine_import "
        "opens a file or new runs. It opens DXF and SVG as drawings and refuses any other file after 30 seconds. "
        "The project keeps the drawing in front alone, as DXF (it writes no DWG there). An export (export {path}: "
        "DXF, SVG, PNG, PDF) is read by its path or name. DWG, and anything that needs a shell, need the cloud engine."
    ),
    "vectorcraft": (
        "VectorCraft in the browser opens SVG, PDF, PNG, and JPEG, each as a document of its own, and refuses DXF "
        "after 30 seconds. The project keeps the document in front alone, as .vectorcraft, and a document reopened "
        "from it is titled by the title stored inside it. Export with app.export {path, wait: true} and read it by "
        "its path or name: without wait the file downloads to the person instead. Delivery that needs a shell "
        "(folders of exports, an .ico) needs the cloud engine."
    ),
    "lightcraft": (
        "LightCraft in the browser runs commands by id only (measured: library.info, catalog.query, photo.inspect, "
        "develop.set, view.detail, app.export, file.backupLibrary): it has no ui.* methods, so no ui.render, no "
        "ui.set, and no dismissing the welcome tour, which covers its screen on a browser's first start until the "
        "person closes it. Photos come in only through engine_import (JPEG, PNG; library.import fails there), and a "
        "file it does not read or a photo it already has answers opened: false after 10 seconds. Its library is the "
        "browser's own, one for every project in that browser, and nothing is stored with the project, so "
        "engine_send has nothing to carry: an export (app.export {path}, read by its name) leaves through "
        "library_keep. file.backupLibrary also downloads the backup in the person's browser. Measuring a render "
        "(ui.render, the histogram) needs the cloud engine."
    ),
    "scoreroom": (
        "The Score Room opens with the project's saved piece and film: read film.info and ui.inspect, and never paint "
        "over a piece unasked. A film's cuts are marked as it goes on (film.scenes.find lists them). Start a piece "
        "with mood.paint {mood} (mood.list names them), then change it with engine.run {steps: [{call, args, as}]}, "
        "where as keeps an answered soundId that $name stands for later. engine.commands {query} finds a command and "
        "engine.describe {names} (12 at most) gives its arguments: never list every command. score.render {name} "
        "writes /exports/<name>.wav cut to the film. Until the person has clicked in it once, listen answers that "
        "sound is held; painting and rendering work without that click."
    ),
}
# How the project a page saved opens on a machine once `engine_send` carried it there, by app id where it needs more
# than the app's own Open command; `{document}` is where the project landed and `{files}` where its media did
REOPENED = {
    "filmcraft": (
        "Open {document} there (file.open). The project names its media as /files/<name>, which a machine does not "
        'have: media.autoRelink with {{"from": "/files", "to": "{files}"}} points every item at where its file landed '
        "and answers what it relinked and what remains, media.findMissing says what is still missing, and "
        'media.relink with {{"item", "path"}} sets one by hand.'
    ),
    "scoreroom": (
        "{document} is the Score Room's own piece file, which nothing on a machine opens. To use its sound there, "
        "render it in the tab (score.render), keep it with library_keep, and bring it in with engine_import. The "
        "media the piece names is under {files}."
    ),
}
# How every other app's saved project opens there: it is one document
REOPENED_ANY = (
    "Open {document} there with the app's own Open command: it is the one document that was in front in the person's "
    "browser."
)


class Stopped(Exception):
    """The turn was stopped while a tool waited on the person's page."""


def engine_id(app: str) -> str:
    """The id of an app's engine in the person's browser."""
    return f"{ID_PREFIX}{app}"


def app_of(given: Any) -> str | None:
    """The app an engine id names where it is one of an engine in the browser, or nothing for any other value."""
    if isinstance(given, str) and given.startswith(ID_PREFIX) and len(given) > len(ID_PREFIX):
        return given[len(ID_PREFIX) :]
    return None


def waits(op: str, fields: dict[str, Any]) -> float:
    """How long a claimed request of an operation waits for its answer: its own time, and more for each file it carries."""
    files = fields.get("files")
    return RESULT_SECONDS[op] + FILE_SECONDS.get(op, 0.0) * (len(files) if isinstance(files, list) else 0)


def names_engine(arguments: dict[str, Any]) -> bool:
    """Whether a tool's input names an engine in the browser: by an engine id that is one's, or by the tier."""
    named = (arguments.get(key) for key in ("engine_id", "from_engine_id", "to_engine_id"))
    return arguments.get("tier") == TIER or any(app_of(given) is not None for given in named)


def file_name(given: Any) -> str | None:
    """A file's name from a page's manifest where it is one and nothing else, or nothing.

    A name is used as the last part of a path on a machine, so it may hold no
    folder, be no step up or in place, and carry no character a terminal
    would act on.
    """
    if not isinstance(given, str) or not 0 < len(given) <= NAME_CHARACTERS:
        return None
    plain = given == PurePosixPath(given).name and given not in (".", "..") and "\\" not in given
    return given if plain and given.isprintable() else None


def manifest(text: str | bytes) -> tuple[str | None, list[dict[str, Any]]]:
    """What a page's manifest says its engine holds: the saved project file's name, and the media the project uses.

    The page writes `{"document": <the name the project file is kept under>
    | null, "media": [{"name": <the file's name in the app's /files/ table>,
    "asset": <the library entry it came from>}]}`. It is a file a browser
    wrote, so it is read as a stranger's: anything that is not that shape is
    no manifest, a name that is not a plain file name (`file_name`) is
    dropped with its entry, an `asset` that is not shaped like an entry's id
    is kept as none, a name listed twice counts once, and no more than
    `MANIFEST_MEDIA` entries are read.

    Returns:
        The document's name, or nothing where none was saved, and each media file as `{name, asset}`.
    """
    try:
        given = json.loads(text)
    except ValueError:
        return None, []
    if not isinstance(given, dict):
        return None, []
    listed = given.get("media") if isinstance(given.get("media"), list) else []
    media: dict[str, dict[str, Any]] = {}
    for entry in listed[:MANIFEST_MEDIA]:
        name = file_name(entry.get("name")) if isinstance(entry, dict) else None
        if name is not None and name not in media:
            asset = entry.get("asset")
            media[name] = {"name": name, "asset": asset if isinstance(asset, str) and is_id(asset) else None}
    return file_name(given.get("document")), list(media.values())


@dataclass(frozen=True)
class Answer:
    """What a page answered a request with: the operation's result, and the names of the files it uploaded for it."""

    result: Any = None
    files: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Page:
    """The person's page on a project, as one turn's tools reach it: through the project's log.

    `store` is where the log is read, `write` appends an event of the turn
    (`Turn.event`), `alive` says whether the turn still runs, and `tab_only`
    names the apps that run in no other place, for which there is no machine to
    offer instead.
    """

    store: Any
    project_id: str
    write: Callable[[str, dict[str, Any]], None]
    alive: Callable[[], bool]
    tab_only: frozenset[str] = frozenset()

    def ask(self, app: str, op: str, seconds: float | None = None, **fields: Any) -> Answer:
        """Ask the page for one operation on its engine of an app, and wait for the answer.

        `op` is one of `RESULT_SECONDS`, and `fields` are what it takes
        beside its name (the module's docblock). `seconds` bounds the wait for
        the answer once claimed, where the caller knows the page answers
        sooner than the operation's own time (`waits`).

        Raises:
            Refused: 409 where no page claimed the request in `CLAIM_SECONDS` (the engine is then
                recorded as closed), where the page that claimed it did not answer in the time the
                request has (`waits`), or where it answered that the operation failed, with its error.
            Stopped: The turn was stopped while this waited.
        """
        request = uuid.uuid4().hex
        self.write("browser_request", {"request": request, "app": app, "op": op, **fields})
        try:
            claimed = self.until("browser_claim", request, CLAIM_SECONDS)
        except Exception:
            # Whatever ended the wait, no page may find the request waiting afterwards
            with suppress(Exception):
                self.withdraw(request)
            raise
        if not claimed and self.withdraw(request):
            self.write("browser_state", {"app": app, "state": "closed", "error": "No page answered."})
            raise Refused(409, NO_PAGE_ONLY if app in self.tab_only else NO_PAGE_ANSWERED)
        seconds = waits(op, fields) if seconds is None else seconds
        answered = self.until("browser_result", request, seconds)
        if not answered:
            raise Refused(
                409,
                f"The person's page took this and has not answered in {seconds:g} seconds. It may still "
                "finish: read the result back with a call that changes nothing before you repeat it, and if the "
                "person's tab went to the background, ask them to bring it to the front.",
            )
        return self.answer(answered[0]["data"])

    def until(self, kind: str, request: str, seconds: float) -> list[dict[str, Any]]:
        """The event of a kind that carries a request's id, looked for until it is there or `seconds` have passed.

        Returns:
            The event, alone in a list, or an empty list where the time ran out.

        Raises:
            Stopped: The turn was stopped meanwhile.
        """
        deadline = time.monotonic() + seconds
        while True:
            found = self.store.rows(
                "project_events", project_id=f"eq.{self.project_id}", kind=f"eq.{kind}", **{"data->>request": f"eq.{request}"}
            )
            if found or time.monotonic() >= deadline:
                return found
            if not self.alive():
                raise Stopped()
            time.sleep(POLL_SECONDS)

    def withdraw(self, request: str) -> bool:
        """Take a request no page claimed out of any page's reach; returns whether that stood.

        The request is claimed as `NO_PAGE`. The database keeps one claim per
        request, so where a page's claim landed first this one is refused and
        the page's stands.
        """
        try:
            self.write("browser_claim", {"request": request, "client": NO_PAGE})
        except Taken:
            return False
        return True

    @staticmethod
    def answer(answered: dict[str, Any]) -> Answer:
        """A page's `browser_result` as a tool takes it.

        Raises:
            Refused: 409 for an answer that is not `ok`, with the page's error.
        """
        if not answered.get("ok"):
            raise Refused(409, str(answered.get("error") or FAILED_UNSAID))
        files = answered.get("files")
        return Answer(answered.get("result"), [one for one in files if isinstance(one, str)] if isinstance(files, list) else [])

    def known(self, apps: Iterable[str]) -> dict[str, dict[str, Any]]:
        """What is known of the project's engines in the browser: each app's newest `browser_state` event, by app.

        An app no page ever said anything of is left out. The event's `data`
        holds the `state`, and its `created_at` when that was said.
        """
        found = {}
        for app in apps:
            newest = self.store.rows(
                "project_events",
                project_id=f"eq.{self.project_id}",
                kind="eq.browser_state",
                order="id.desc",
                limit="1",
                **{"data->>app": f"eq.{app}"},
            )
            if newest:
                found[app] = newest[0]
        return found

    def ready(self, apps: Iterable[str]) -> dict[str, dict[str, Any]]:
        """The apps whose engine in the browser is up, as far as is known (`known`), each with the event that said so."""
        return {app: event for app, event in self.known(apps).items() if event["data"].get("state") == READY}
