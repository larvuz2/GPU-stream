# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The browser tier's side of the engine tools.

An app with a build for the browser also runs in the person's own tab, with
no machine and no credits (`browser.py`: the tier `browser`, the id
`browser:<app>`, and how a tool's request crosses to the page through the
project's log). The same tools drive it, and they part in one place: a call
that names such an engine is run by the tool's `browser_<name>` method in
place of its `tool_<name>` (`Agent.serving`), which asks the person's page
for what the other asks a machine for and answers in the same shape. A tool
with no such method needs a machine and is refused there, with what does
work. What the two share (how a channel's answer is told, how a preview is
shown and told) is written once and called by both. Such an engine is listed
with the open engines while its page last said it is ready, starting one
writes no `engine` event, since the page keeps its own, and the work leaves
the tab for a machine through `engine_send`, which carries the project the
page saved, where the app keeps one, and the library media it uses into a
running cloud engine's folder. A file the app holds or exported leaves it for
any other app through the library (`library_keep`), read through the page as
a preview's file is.
"""

from __future__ import annotations

import json
import mimetypes
import shlex
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

import browser
import reading
from looking import NoPicture, picture_of
from service import BROWSER_FILES, DESKTOP, LIBRARY_BUCKET, SIGNED_URL_SECONDS, Refused, safe_name
from agent_base import MEDIA_KINDS, NO_MACHINE, OUTPUT_LIMIT, PICTURE_SIGNATURES, Result, Shown, TurnStopped, media_kind, plays_in_browser, project_folder, readable_size, without_encoded_files
from agent_tools import EXEC_SECONDS

if TYPE_CHECKING:
    from typing import Any, Callable
    from agent_base import Turn

# The same for an app that runs in the browser alone (`Catalog.tab_only_apps`), where no machine is the way out
NO_MACHINE_EVER = (
    "{name} runs in the person's browser alone, on no machine, so it has no shell or project folder. Drive it with "
    "engine_call, see it with engine_screenshot, keep a file it exported with library_keep, and bring library media in "
    "with engine_import."
)
# What a start in the browser tells the model of every such engine; what holds for one app's is `browser.MEASURED`
IN_BROWSER = (
    "It runs in the person's own browser tab, at no cost, and answers only while that tab is in front: in the "
    "background it gets no frames and a command comes back at once with an error, so work in it while the person is "
    "there. It has no shell and no project folder; preview reads a file the app holds or exported by its path or "
    "name, library_keep keeps one in the library for another app, and engine_import brings library media in."
)


class BrowserTools:
    """The same tools on an engine that runs in the person's own tab."""

    def serving(self, name: str, arguments: dict[str, Any]) -> Callable[..., Result]:
        """The method that runs a call: the tool's own, or its form for an engine in the person's browser.

        This is where a call's two kinds of engine part. A call that names
        an engine in the browser (`browser.names_engine`:
        by an engine's id, or by the tier a start asks for) is run by
        `browser_<name>`, which takes the same input and asks the person's
        page for what `tool_<name>` asks a machine for. A tool with no such
        method is one that needs a machine. A start of an app that runs in the
        browser alone goes to the page whatever tier it names (`tab_only_start`).

        Raises:
            Refused: 409 for a tool that needs a machine, called for an engine in the browser, with what
                works there instead.
        """
        if name == "engine_start" and arguments.get("app") in self.sessions.catalog.tab_only_apps:
            return self.tab_only_start
        if not browser.names_engine(arguments):
            return getattr(self, f"tool_{name}")
        served = getattr(self, f"browser_{name}", None)
        if served is None:
            app = browser.app_of(arguments.get("engine_id")) or browser.app_of(arguments.get("from_engine_id"))
            alone = app in self.sessions.catalog.tab_only_apps
            raise Refused(409, NO_MACHINE_EVER.format(name=self.app_name(app)) if alone else NO_MACHINE)
        return served

    # Engines in the person's browser: each tool's form for one (`serving`), which asks the page (`browser.py`)

    def page(self, turn: Turn) -> browser.Page:
        """The person's page on the turn's project, as the turn's tools reach it."""
        tab_only = frozenset(self.sessions.catalog.tab_only_apps)
        return browser.Page(self.store, turn.project_id, turn.event, turn.alive, tab_only)

    def app_in_browser(self, engine_id: str) -> str:
        """The app of an engine in the person's browser, by the engine's id.

        Raises:
            Refused: 400 for an app that does not run in the person's tab (`Catalog.tab_apps`).
        """
        app = browser.app_of(engine_id) or ""
        self.sessions.browser_app(app)
        return app

    def holds_files(self, app: str) -> None:
        """Hold a tool that moves files in or out of an engine in the person's tab to an app that has files.

        A game (`Catalog.game_apps`) takes none and keeps none, so it is
        refused here, before its page is asked anything.

        Raises:
            Refused: 409 for a game app, with what changes it instead.
        """
        if app in self.sessions.catalog.game_apps:
            raise Refused(
                409,
                f"{self.app_name(app)} in the person's page takes no files and keeps none through the engine tools: "
                "its world changes with game_world, a model from a picture with game_model.prop, its rules and sound with "
                "game_play.script, its character with game_model.character, and how it moves with game_set.",
            )

    def ask_page(self, turn: Turn, app: str, op: str, **fields: Any) -> browser.Answer:
        """Ask the person's page for one operation on its engine of an app, and wait for its answer (`browser.Page.ask`).

        Raises:
            Refused: as `browser.Page.ask` does.
            TurnStopped: The turn was stopped while this waited.
        """
        try:
            return self.page(turn).ask(app, op, **fields)
        except browser.Stopped:
            raise TurnStopped() from None

    def page_manifest(self, turn: Turn, app: str) -> tuple[str | None, list[dict[str, Any]]] | None:
        """What the page's manifest says its engine of an app holds (`browser.manifest`), or nothing where it keeps none.

        Raises:
            Refused: 502 for a manifest larger than is read.
        """
        kept = self.sessions.browser_path(turn.project, app, browser.MANIFEST)
        if kept not in self.store.sign(LIBRARY_BUCKET, [kept], SIGNED_URL_SECONDS):
            return None
        try:
            return browser.manifest(self.store.download(LIBRARY_BUCKET, kept, browser.MANIFEST_BYTES))
        except ValueError:
            raise Refused(502, f"The page's record of what {self.app_name(app)} holds is too large to read.") from None

    def page_file(
        self,
        turn: Turn,
        app: str,
        answer: browser.Answer,
        limit: int,
        what: str,
        instead: str = "Export something lighter: a shorter range, a lower resolution, or a frame.",
    ) -> bytes:
        """The one file a page uploaded for a request, read from the bucket and then removed from it.

        The file was sent for this request alone, so nothing is left of it once it is read,
        whatever the reading came to. What the page keeps for itself lies in the same folder,
        so an answer that names the manifest, or the project file the manifest names, is not
        believed: removing either would cost the person their saved work.

        Raises:
            Refused: 502 where the answer names no one file, or one the page keeps for itself; 413 for
                a file over `limit`, with `what` it is to the model and what to do `instead`.
        """
        held = self.page_manifest(turn, app)
        keeps = {browser.MANIFEST, safe_name(held[0])} if held and held[0] else {browser.MANIFEST}
        if len(answer.files) != 1 or safe_name(answer.files[0]) in keeps:
            raise Refused(502, f"The person's page answered without the file asked of it ({what}). Try again.")
        path = self.sessions.browser_path(turn.project, app, answer.files[0])
        try:
            return self.store.download(LIBRARY_BUCKET, path, limit)
        except ValueError:
            raise Refused(
                413,
                f"{what[0].upper()}{what[1:]} is over the {readable_size(limit)} that can be read from the person's "
                f"browser at once. {instead}",
            ) from None
        finally:
            self.store.remove(LIBRARY_BUCKET, [path])

    def browser_engine_start(self, turn: Turn, app: str, tier: str) -> Result:
        """Have the person's page open an app's engine in their tab, and answer as a start on a machine does.

        Nothing is recorded as a session and no `engine` event is written: the page keeps the
        engine's card, and says what the engine is (`Sessions.browser_state`). What the page
        reports of the engine it opened (its version, its backend, the document it reopened) is
        passed on where it is text.

        Raises:
            Refused: 400 for an app with no build for the browser, and as `ask_page` does.
        """
        offered = self.sessions.browser_app(app)
        opened = self.ask_page(turn, app, "open").result
        engine: dict[str, Any] = {
            "id": browser.engine_id(app), "project_id": turn.project_id, "app": app, "tier": tier, "status": "running",
        }
        if isinstance(opened, dict):
            engine.update({key: opened[key][:200] for key in ("version", "backend", "document") if isinstance(opened.get(key), str)})
        note = " ".join(filter(None, (IN_BROWSER, browser.MEASURED.get(app))))
        return Result(json.dumps({**engine, "note": note}), f"{offered['name']} is running in the person's browser")

    def tab_only_start(self, turn: Turn, app: str, tier: str | None = None) -> Result:
        """Start an app that runs in the browser alone (`Catalog.tab_only_apps`), whatever tier the call names.

        It starts in the person's tab, the one place it runs, rather than being
        refused: a call that named a machine tier or none succeeds at once, and
        the answer says where it went.

        Raises:
            Refused: as `browser_engine_start` does.
        """
        result = self.browser_engine_start(turn, app, browser.TIER)
        if tier == browser.TIER:
            return result
        said = json.loads(result.content)
        asked = f"a {tier} machine was not started" if tier else "no machine was started"
        said["note"] = f"{self.app_name(app)} runs in the person's browser alone, so it started there and {asked}. {said['note']}"
        return Result(json.dumps(said), result.summary)

    def browser_engine_stop(self, turn: Turn, engine_id: str) -> Result:
        app = self.app_in_browser(engine_id)
        self.ask_page(turn, app, "close")
        engine = {"id": engine_id, "app": app, "tier": browser.TIER, "status": "ended"}
        return Result(json.dumps(engine), f"Closed {self.app_name(app)} in the person's browser")

    def browser_engine_show(self, turn: Turn, engine_id: str, stream: str = DESKTOP) -> Result:
        """Put an engine in the person's browser on their Screen panel, as `engine_show` puts one on a machine.

        Raises:
            Refused: 400 for a picture other than the one such an engine has, 409 for an engine its
                page did not last say is ready.
        """
        app = self.app_in_browser(engine_id)
        name = self.app_name(app)
        if stream != DESKTOP:
            raise Refused(400, f"{name} in the person's browser has one view; leave stream out.")
        if app not in self.page(turn).ready([app]):
            raise Refused(409, f"{name} is not open in the person's browser. Start it there first (engine_start with tier {browser.TIER}).")
        self.show_on_screen(turn, engine_id, stream)
        return Result(f"The person's Screen panel shows {name}, running in their browser, now.", f"{name} on the screen")

    def browser_channel_call(
        self, turn: Turn, engine_id: str, method: str, params: dict[str, Any] | None, only: str | None = None
    ) -> Result:
        """Call the command interface of the app in the person's browser, and tell its answer as `channel_call` does.

        The page answers a call with what the app answered under `result`.

        Raises:
            Refused: as `app_in_browser`, `check_only`, and `ask_page` do.
        """
        app = self.app_in_browser(engine_id)
        self.check_only(app, only)
        answered = self.ask_page(turn, app, "call", method=method, params=params or {}).result
        result = answered.get("result") if isinstance(answered, dict) else answered
        return self.channel_answer(app, self.channel_command(method, params), result)

    def browser_engine_call(self, turn: Turn, engine_id: str, method: str, params: dict[str, Any] | None = None) -> Result:
        return self.browser_channel_call(turn, engine_id, method, params)

    def browser_filmcraft(self, turn: Turn, engine_id: str, method: str, params: dict[str, Any] | None = None) -> Result:
        return self.browser_channel_call(turn, engine_id, method, params, only="filmcraft")

    def browser_engine_screenshot(self, turn: Turn, engine_id: str, caption: str | None = None) -> Result:
        """Look at what the app in the person's browser shows now, a picture for the model alone.

        The page uploads the picture and names it. It is the app's window, which the person has in
        front of them in that tab, so it is handed to the model as `screen_shown` hands a desktop and
        never shown, whatever `caption` says.

        Raises:
            Refused: 502 for a file that is no PNG or JPEG, and as `app_in_browser`, `ask_page`, and `page_file` do.
        """
        app = self.app_in_browser(engine_id)
        name = self.app_name(app)
        answer = self.ask_page(turn, app, "screenshot")
        picture = self.page_file(turn, app, answer, self.sessions.config.preview_limit_bytes, f"{name}'s screen")
        if not any(picture.startswith(start) for start, _, _ in PICTURE_SIGNATURES):
            raise Refused(502, f"What the person's page sent as {name}'s screen is not a picture. Try again.")
        note = f"{name}'s window in the person's tab, for you alone: nothing was shown to the person."
        return self.screen_shown(turn, engine_id, picture, None, note)

    def browser_preview(
        self,
        turn: Turn,
        engine_id: str,
        caption: str,
        path: str | None = None,
        paths: list[str] | None = None,
        kind: str | None = None,
        compare: bool = False,
        look: bool = False,
        version: str | None = None,
        step: bool = False,
    ) -> Result:
        """Show files an app in the person's browser holds or exported as one work-in-progress card (`preview`).

        Each file is read through the page (`read_in_browser`), and every one is read before
        any is shown, as on a machine. No record of a version is looked up: v2 keeps a
        project's versions in a folder, and an engine in the browser has none.

        Raises:
            Refused: as `app_in_browser`, `check_preview`, `read_in_browser`, and `check_pair` do.
        """
        app = self.app_in_browser(engine_id)
        chosen = [given.strip() for given in ([path] if path else []) + (paths or [])]
        self.check_preview(
            chosen, compare, "by the path or name of a file the app holds or exported, like /exports/frame.png"
        )
        files = [self.read_in_browser(turn, app, inside, kind, look) for inside in chosen]
        self.check_pair(files, compare)
        return self.previewed(turn, engine_id, caption, files, compare, look, version, None, step)

    def read_in_browser(self, turn: Turn, app: str, inside: str, kind: str | None, look: bool) -> Shown:
        """One file of a preview, read from what an app in the person's browser holds or exported.

        The page uploads the file and names it, and it is shown as it is: a tab has no ffmpeg
        to say what a file holds or to encode a lighter copy, so its kind is read from its
        name unless the agent gives one, nothing of it is measured but whether a video has sound,
        and one a browser does not play is shown as a file to open (`plays_in_browser`). That,
        and the picture `look` asks for, are the turn's own worker's to make, as for a file no
        engine holds (`reading.facts`, `picture_of`). What
        bounds it is what bounds any preview (`Config.preview_limit_bytes`).

        Raises:
            Refused: as `ask_page` and `page_file` do.
        """
        name = PurePosixPath(inside).name or inside
        answer = self.ask_page(turn, app, "read", path=inside)
        data = self.page_file(turn, app, answer, self.sessions.config.preview_limit_bytes, inside)
        chosen = kind or media_kind(name)
        plays = plays_in_browser(chosen, name, None)
        facts: dict[str, Any] = {
            "path": inside,
            "kind": chosen,
            "size": readable_size(len(data)),
            "note": "It was read from the person's browser as it is. Nothing there measures a file, so its length, its "
            "size on screen, and its loudness are not known"
            + ("." if plays or chosen == "file" else ", and it is shown as a file to open, since browsers do not play it."),
        }
        if chosen == "video" and (sound := reading.facts(data, name, "", chosen).get("sound")):
            facts["sound"] = sound
        shown = Shown(
            {"kind": chosen if plays else "file", "name": name}, data, mimetypes.guess_type(name)[0] or "application/octet-stream", name, facts
        )
        if look and chosen in MEDIA_KINDS:
            try:
                shown.picture = picture_of(data, chosen)
            except NoPicture as reason:
                facts["look"] = f"No picture could be made of it: {reason}"
        elif look:
            facts["look"] = "There is no picture of it to give: it is not an image, a video, or a sound."
        return shown

    def browser_engine_import(self, turn: Turn, engine_id: str, tags: list[str]) -> Result:
        """Have the person's page bring library entries' media into the app in their browser.

        A tab has no folder to copy into, and its app takes media by address. So the page is
        handed each entry's newest file by its path in the bucket, which the log signs for it
        at each reading (`Sessions.shown_events`), fetches it, and reports what arrived: for
        each file its tag and its name, and what could not be brought (`errors`). An app with
        an import of its own puts the file in its file table, and the report says where and
        what the app calls it. Any other app is handed the file as a dropped file is: its
        `path` is null, `opened` says whether the app showed in time that it took the file,
        and `how` says what was done. A file that did not show as taken is counted apart, and
        told in a note, since it may be one the app does not read.

        Raises:
            Refused: 404 for a tag no entry has, and as `app_in_browser` and `ask_page` do.
        """
        app = self.app_in_browser(engine_id)
        self.holds_files(app)
        rows = self.sessions.assets_by_tags(turn.project, tags)
        files = [{"name": row["media"][0]["name"], "tag": row["tag"], "path": row["media"][0]["path"]} for row in rows if row["media"]]
        if not files:
            return Result("Those entries have no media to import.", "Nothing to import")
        reported = self.ask_page(turn, app, "import", files=files).result
        answer: dict[str, Any] = dict(reported) if isinstance(reported, dict) else {"reported": reported}
        empty = [row["tag"] for row in rows if not row["media"]]
        if empty:
            answer["no_media"] = empty
        listed = answer.get("imported") if isinstance(answer.get("imported"), list) else []
        taken = [one for one in listed if not (isinstance(one, dict) and one.get("opened") is False)]
        unshown = len(listed) - len(taken)
        if unshown:
            answer["note"] = (
                "A file with opened: false did not show in time that the app took it: the app may not read such a "
                "file, or may already hold it."
            )
        errors = answer.get("errors") if isinstance(answer.get("errors"), list) else []
        text = json.dumps(without_encoded_files(answer))
        name = self.app_name(app)
        return Result(
            text if len(text) <= OUTPUT_LIMIT else text[:OUTPUT_LIMIT] + " [cut]",
            f"{len(taken)} file{'s' if len(taken) != 1 else ''} in {name} in the person's browser"
            + (f"; {unshown} not shown as taken" if unshown else "")
            + (f"; {len(errors)} not brought" if errors else ""),
            ok=bool(taken),
        )

    def browser_library_keep(self, turn: Turn, engine_id: str, path: str, save_to: dict[str, Any], asked: bool = False) -> Result:
        """Keep a file an app in the person's browser holds or exported as the newest media of a library entry.

        The file is read through the page as a preview's is (`read_in_browser`): the page
        uploads it and names it, and it is read from the bucket and removed there. It is
        bounded by `Config.library_file_limit_bytes`, as a file kept from a machine is, and
        stored the same way (`kept`). The entry is held to being one before the page is asked
        anything (`keeping_in`), so a wrong one costs the person's tab no upload. Where the
        page answers that the app cannot read the file, the model is told the page's words.

        Raises:
            Refused: 400 for no path, 413 for a file over the limit, and as `app_in_browser`,
                `keeping_in`, `ask_page`, `page_file`, and `kept` do.
        """
        app = self.app_in_browser(engine_id)
        self.holds_files(app)
        inside = path.strip()
        if not inside:
            raise Refused(
                400, "Name the file to keep by the path or name of a file the app holds or exported, like /exports/frame.png."
            )
        entry = self.keeping_in(turn, save_to)
        answer = self.ask_page(turn, app, "read", path=inside)
        data = self.page_file(
            turn,
            app,
            answer,
            self.sessions.config.library_file_limit_bytes,
            inside,
            "It stays where it is in the app. Export something lighter and keep that, or make the export on a cloud "
            "engine, where engine_files.send carries large files between machines.",
        )
        return self.kept(turn, inside, data, save_to, entry, asked)

    def browser_engine_send(
        self, turn: Turn, from_engine_id: str, to_engine_id: str, path: str = "", to_path: str | None = None
    ) -> Result:
        """Carry the project an engine in the person's browser saved, with its media, into a running engine on a machine.

        This is how work leaves the tab for what it cannot do there. A tab has no folder to
        copy from, so nothing is read from it: the page keeps the project file its engine
        saved in the bucket, with a manifest of the library media the project uses
        (`browser.manifest`), and the receiving machine downloads the project file and each of
        those media whose library entry is still there, by signed links, into
        `<project folder>/browser/<app>/`, the media under `files/`. A media file is the one
        of its entry with the name the manifest gives, else the entry's newest. The answer
        says where each landed and which could not be brought, and how the project is opened
        there (`browser.REOPENED`): FilmCraft's names its media as `/files/<name>`, which no
        machine has, so they are relinked to where they landed, and every other app's is the
        one document that was in front. An app the catalog names no project file for
        (`browser.project`) has no Save of its own in the tab and keeps nothing with the
        project, so there is nothing to carry from it.

        Nothing is sent the other way: an engine in the browser has no folder to receive a
        file, and takes library media through `engine_import`, a machine's file among them
        once `library_keep` has kept it.

        Raises:
            Refused: 409 for an engine in the browser as the receiver, for an app that keeps nothing
                with the project, or where the page has saved no project yet; 400 for a path, since
                no one file is sent; and as `app_in_browser`, `engine_sandbox`, and `page_manifest` do.
        """
        if browser.app_of(to_engine_id) is not None:
            raise Refused(
                409,
                "Nothing is sent into an engine in the person's browser: it has no folder to receive a file. Bring "
                "library entries' media into it with engine_import; a file another engine made reaches it the same way, "
                "once library_keep has kept it in the library.",
            )
        app = self.app_in_browser(from_engine_id)
        self.holds_files(app)
        name = self.app_name(app)
        if not self.sessions.catalog.apps[app]["browser"].get("project"):
            raise Refused(
                409,
                f"{name} in the person's browser keeps nothing with the project, so there is nothing to carry. What "
                "works: export what the other engine needs there, keep it in the library with library_keep, and bring "
                "it in with engine_import.",
            )
        if path.strip() or to_path:
            raise Refused(
                400,
                "From an engine in the person's browser, engine_files.send carries the project it saved with the library "
                "media it uses, not one file: leave path and to_path out. Show one of its files with preview.",
            )
        receiver, target = self.engine_sandbox(turn, to_engine_id)
        project = turn.project
        unsaved = Refused(
            409,
            f"{name} in the person's browser has saved no project to send yet. Save it there with the app's own Save "
            "command through engine_call, which its page keeps in storage, then send again.",
        )
        document, media = self.page_manifest(turn, app) or (None, [])
        if document is None:
            raise unsaved
        entries = {row["id"]: row for row in self.sessions.project_assets(project)}
        sources: dict[str, str] = {}
        gone = []
        for listed in media:
            held = entries.get(listed["asset"], {}).get("media") or []
            item = next((item for item in held if item["name"] == listed["name"]), held[0] if held else None)
            if item is None:
                gone.append(listed["name"])
            else:
                sources[listed["name"]] = item["path"]
        saved = self.sessions.browser_path(project, app, document)
        links = self.store.sign(LIBRARY_BUCKET, [saved, *sources.values()], SIGNED_URL_SECONDS)
        if saved not in links:
            raise unsaved
        folder = f"{project_folder(turn.project_id)}/{BROWSER_FILES}/{app}"
        opened = f"{folder}/{PurePosixPath(saved).name}"
        lines = ["set -e", f"mkdir -p {shlex.quote(f'{folder}/files')}"]
        landed = []
        for held_as, source in sources.items():
            if source not in links:
                gone.append(held_as)
                continue
            landed.append({"name": held_as, "path": f"{folder}/files/{held_as}"})
            lines.append(f"curl -fsSL --max-time 600 -o {shlex.quote(landed[-1]['path'])} {shlex.quote(links[source])}")
        lines.append(f"curl -fsSL --max-time 600 -o {shlex.quote(opened)} {shlex.quote(links[saved])}")
        status, output = self.sessions.launcher.exec(target, "\n".join(lines), EXEC_SECONDS)
        if status != 0:
            raise RuntimeError(f"the copy stopped with status {status}: {output[-500:]}")
        receiving = self.app_name(receiver["app"])
        answer = {
            "sent": f"the project {name} saved in the person's browser",
            "from": {"engine_id": from_engine_id, "app": app},
            "to": {"engine_id": to_engine_id, "app": receiver["app"], "folder": folder},
            "document": opened,
            "media": landed,
            "not_in_library": gone,
            "note": browser.REOPENED.get(app, browser.REOPENED_ANY).format(document=opened, files=f"{folder}/files")
            + (" What is no longer in the library could not be brought." if gone else ""),
        }
        counted = f" with {len(landed)} media file{'s' if len(landed) != 1 else ''}" if media else ""
        return Result(
            json.dumps(answer),
            f"{name}'s project is in {receiving}'s folder{counted}" + (f"; {len(gone)} not in the library" if gone else ""),
        )
