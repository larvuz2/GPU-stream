# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The tools of the project's game."""

from __future__ import annotations

import hashlib
import json
import math
import time
from typing import TYPE_CHECKING

from generation import GenerationStopped
import browser
import game
from looking import LOOK_BYTES, NoPicture, picture_of
from service import BUILD_STOPPED, GAME_EVENT, LIBRARY_BUCKET, Refused, default_sections
from agent_base import PICTURE_SIGNATURES, Result, TurnStopped, credits_said

if TYPE_CHECKING:
    from typing import Any
    from agent_base import Turn

# How long a game tool waits for the person's page to say what it made of a change (`game.settled`), once the page took
# the request: the page answers within its own bound (30 s, `SETTLE_LIMIT_MS` in the studio's `gameEngine.ts`) with
# what it knows, so this is that and a margin
SETTLE_SECONDS = 35.0
# The method of the page's game that answers once it applied a revision of the manifest, and the one that reads its state
SETTLED_METHOD = "game.settled"
# The method a game answers by playing itself (`game_play`)
PLAY_METHOD = "game.play"
# Where in the project's folder of the bucket a game's scripts are kept, one file for each version written
GAME_FOLDER = "game"
# What a game tool says where no page has the game open to take a change at once
GAME_UNSEEN = (
    "No page has the game open now, so no one saw it yet: it plays this way as soon as the person opens the project."
)


def facing_of(settled: dict[str, Any] | None) -> tuple[float, float] | None:
    """The level way the player faces, as `(x, z)` of unit length, from a page's `game.settled` answer, or nothing.

    The page gives `facing` as `[sin(yaw), 0, cos(yaw)]`; one that is not
    three finite numbers, or has no level length, is read as not given.
    """
    given = (settled or {}).get("facing")
    if not (isinstance(given, list) and len(given) == 3 and all(game.number(one) for one in given)):
        return None
    length = math.hypot(given[0], given[2])
    return (given[0] / length, given[2] / length) if length > 1e-6 else None


class GameTools:
    """The project's game: its manifest, parts, world, scripts, and what a turn sees of it."""

    def game_state(self, turn: Turn) -> list[str]:
        """What a turn's start says of the project's game where its kind plays one (`game.state_lines`), and nothing otherwise."""
        app = self.sessions.catalog.game_app(turn.project)
        return game.state_lines(self.game_manifest(turn), browser.engine_id(app), bool(turn.project.get("game_share"))) if app else []

    def playing(self, turn: Turn) -> str:
        """The game app the turn's project plays (`Catalog.game_app`), giving a project with no kind the one that does.

        Raises:
            Refused: 409 for a project whose kind plays no game.
        """
        app = self.sessions.catalog.game_app(turn.project) or self.make_playable(turn)
        if app is None:
            raise Refused(409, "This project is not a Three.js game, so it has no game to change: a project's kind says whether it is one.")
        return app

    def make_playable(self, turn: Turn) -> str | None:
        """Make a project that has no kind the catalog's game kind, and return its app; nothing where it may not be one.

        A project made from its first message has no discipline until the
        naming job reads that message, and a game project whose kind card was
        not clicked has none either, so a first turn asked for a game would be
        refused every game tool. Writing the game settles it: the first kind
        that plays a game in the person's tab, its first library sections where
        the library is untouched, and a `library` event the page reads the
        project again on. The row is read again first, so a discipline or a
        kind the naming job or the person set meanwhile stands.

        The turn's one `game_lock` makes two calls at once settle it once.
        """
        catalog = self.sessions.catalog
        with turn.game_lock:
            row = self.store.rows("projects", id=f"eq.{turn.project_id}")[0]
            found = next(
                (
                    (discipline, kind, entry["app"])
                    for discipline in catalog.disciplines.values()
                    for kind, entry in discipline.get("kinds", {}).items()
                    if entry.get("app") in catalog.game_apps
                ),
                None,
            )
            if found and row["discipline"] in ("", found[0]["id"]) and not row["format"]:
                discipline, kind, _ = found
                changes: dict[str, Any] = {"discipline": discipline["id"], "format": kind}
                before = catalog.disciplines.get(row["discipline"], {})
                if row["library_sections"] == default_sections(before, "") and not self.sessions.project_assets(row):
                    changes["library_sections"] = default_sections(discipline, kind)
                rows = self.store.update("projects", changes, id=f"eq.{turn.project_id}")
                row = rows[0]
                turn.event("library", {"sections": row["library_sections"], "format": kind})
            turn.project.update(discipline=row["discipline"], format=row["format"], library_sections=row["library_sections"])
        return catalog.game_app(turn.project)

    def game_manifest(self, turn: Turn) -> dict[str, Any] | None:
        """The game's manifest as the log keeps it, its files by their paths (`Sessions.newest_game`), or nothing before its first change.

        A build another turn left unfinished is read as stopped
        (`Sessions.settled_game`): only this turn can still be running one.
        """
        newest = self.sessions.newest_game(turn.project)
        if not newest:
            return None
        return self.sessions.settled_game(newest[0]["data"], newest[0]["turn_id"] == turn.turn_id)

    def change_game(self, turn: Turn, previous: dict[str, Any] | None, **fields: Any) -> dict[str, Any]:
        """Write the game's manifest after a change as a `game` event (`game.changed`), and return it.

        The event holds the whole manifest, so one written over an older
        reading loses what came between. A caller holds `Turn.game_lock` from
        its reading of `previous` to this write.
        """
        manifest = game.changed(previous, **fields)
        turn.event(GAME_EVENT, manifest)
        return manifest

    def tool_game_character(self, turn: Turn, image: str, name: str | None = None) -> Result:
        """Build the game's character from a picture in the library on the service `game.json` names, and put it in the game.

        The call is the service's endpoint (`game.character`) with the picture
        in its image field and the rest of its input as given there, settled
        and run as a `fal_run` call is (`fal_input`, `fal_ran`): asked about
        first, refused without a price, charged what fal billed, canceled with
        the turn, and bounded by `RUN_SECONDS`. Everything is settled before
        the game changes. Then the manifest takes the picture, which the game
        shows standing in the world at once, and the time the build started;
        once the model is back, the first file of the result that
        `character.model` names is kept in the picture's own entry and the
        manifest takes it, with the time it finished. A build that fails, is
        stopped, or brings back no such file sets `failed` and `finished` and
        leaves the picture where it is. The build's end is written over the
        game as it is then (`latest`), so a change made meanwhile, such as a
        piece the person added from the catalog, stays.

        Raises:
            Refused: 409 for a project that is no game or an entry with no picture, 404 for a tag no entry
                has, 502 for a result with no model file to keep; and as `fal_input` does.
            GenerationStopped: The turn was stopped while the model was built.
        """
        engine = browser.engine_id(self.playing(turn))
        service = game.character()
        (row,) = self.sessions.assets_by_tags(turn.project, [image])
        picture = next((item for item in row["media"] if item["kind"] == "image"), None)
        if picture is None:
            raise Refused(409, f"{row['tag']} has no picture yet. Make the character's picture first, then build it.")
        found, arguments, sent = self.fal_input(turn, service["endpoint"], dict(service["input"]), {service["image"]: [image]})
        named = " ".join((name or row["name"]).split())[:80] or row["name"]
        building = {
            "name": named,
            "stage": game.IMAGE_STAGE,
            "image": {"name": picture["name"], "path": picture["path"]},
            "model": None,
            "facing": service["facing"],
            "started": time.time(),
            "finished": None,
            "failed": None,
        }
        with turn.game_lock:
            previous = self.change_game(turn, self.game_manifest(turn), character=building)

        def latest() -> dict[str, Any]:
            newest = self.game_manifest(turn)
            return newest if newest and newest["rev"] > previous["rev"] else previous

        try:
            output, files, left, credits = self.fal_ran(turn, found, arguments, sent)
            wanted = next((one for field in service["model"] for one in files if one.where == field), None)
            target, media, _ = self.keep(turn, [wanted.url], row, row["tag"].lstrip("@"), left) if wanted else (row, [], [])
        except (GenerationStopped, TurnStopped):
            with turn.game_lock:
                self.change_game(turn, latest(), character={**building, "failed": BUILD_STOPPED, "finished": time.time()})
            raise
        except Exception:
            with turn.game_lock:
                self.change_game(turn, latest(), character={**building, "failed": game.BUILD_FAILED, "finished": time.time()})
            raise
        finished = time.time()
        if not media or target is None:
            with turn.game_lock:
                self.change_game(turn, latest(), character={**building, "failed": game.NO_MODEL, "finished": finished})
            failed = f"{found.id} answered without a model to keep ({'; '.join(left) or 'none of ' + ', '.join(service['model'])})."
            charged = "" if credits is None else f" The call was charged, {credits_said(credits)}, as fal billed it."
            raise Refused(502, f"{failed} The picture stays in the game.", f"{failed}{charged} The picture stays in the game.")
        kept = target["media"][0]
        with turn.game_lock:
            self.change_game(
                turn, latest(), character={**building, "stage": game.MODEL_STAGE, "model": {"name": kept["name"], "path": kept["path"]}, "finished": finished}
            )
        seconds = finished - building["started"]
        rigged = game.rigged(output)
        how = "with its skeleton, so it plays its clips" if rigged else "without a skeleton it can use, so the game moves it as a whole"
        facts = {"model": found.id, "character": named, "saved_to": row["tag"], "seconds": round(seconds, 1), "rigged": rigged}
        text = (
            f"{named} is in the game as a 3D model, {how}, {seconds:.0f} seconds after the build started. It is kept in "
            f"{row['tag']} beside its picture. Look at the game with engine_screenshot on {engine} before you describe it."
            f"\n{json.dumps(facts)}"
        )
        return Result(text, self.costed(f"{named} in 3D in {seconds:.0f} s", credits), media=media)

    def tool_game_set(self, turn: Turn, tuning: dict[str, Any]) -> Result:
        """Change the game's tuning knobs, held to `game.json`'s table (`game.tuned`), as one `game` event the page plays at once.

        A change that leaves every knob as it was writes nothing.

        Raises:
            Refused: 409 for a project that is no game, 400 for no knob or as `game.tuned` refuses.
        """
        self.playing(turn)
        if not tuning:
            raise Refused(400, "Name at least one knob to change.")
        with turn.game_lock:
            previous = self.game_manifest(turn)
            current = (previous or {}).get("tuning") or {}
            after = game.tuned(current, tuning)
            table = game.knobs()
            said = ", ".join(
                f"{knob} {game.measured(table[knob], after[knob])}" if knob in after else f"{knob} back to its default" for knob in tuning
            )
            if after == current:
                return Result(f"Nothing changed: {said} is how the game already plays.", "The game already plays so")
            self.change_game(turn, previous, tuning=after)
        differs = ", ".join(f"{knob} {game.measured(table[knob], value)}" for knob, value in after.items()) or "none"
        return Result(
            f"The person's game plays with {said} now. Knobs that differ from their defaults: {differs}.", f"Tuned the game: {said}"
        )

    def game_seen(self, turn: Turn, rev: int) -> tuple[dict[str, Any] | None, str]:
        """What the person's page made of a revision of the game, as its `game.settled` answers: `{rev, tier, problems, position, facing?}`.

        `position` is where the player's feet are, and `facing`, where the
        page gives it, the level unit vector the player faces
        (`[sin(yaw), 0, cos(yaw)]`, as its `game.state` reports it), which
        `placed` puts new things ahead along (`facing_of`).

        The page answers once its game applied that revision or a later one,
        or after its own bound with what it knows. A page the log does not
        last say is ready is not asked, and one that takes nothing in
        `browser.CLAIM_SECONDS` is none, so a change made while the project
        is closed is saved all the same and said not to be seen
        (`GAME_UNSEEN`).

        Returns:
            The page's answer, or nothing, and where nothing, why in a sentence.

        Raises:
            TurnStopped: The turn was stopped while this waited.
        """
        app = self.playing(turn)
        if app not in self.page(turn).ready([app]):
            return None, GAME_UNSEEN
        try:
            answered = self.ask_page(turn, app, "call", seconds=SETTLE_SECONDS, method=SETTLED_METHOD, params={"rev": rev}).result
        except Refused as refused:
            if refused.message == browser.NO_PAGE_ANSWERED:
                return None, GAME_UNSEEN
            return None, f"The change is saved, and the page did not say what it made of it: {refused.message}"
        settled = answered["result"] if isinstance(answered, dict) and "result" in answered else answered
        if not isinstance(settled, dict):
            return None, "The change is saved, and the page's answer said nothing of it."
        return settled, ""

    def game_picture(self, turn: Turn) -> dict[str, Any] | None:
        """A picture of the person's game now, as the model takes one, or nothing where the page gives none."""
        app = self.playing(turn)
        try:
            answer = self.ask_page(turn, app, "screenshot")
            picture = self.page_file(turn, app, answer, self.sessions.config.preview_limit_bytes, f"{self.app_name(app)}'s screen")
        except Refused:
            return None
        kind = next((kind for start, kind, _ in PICTURE_SIGNATURES if picture.startswith(start)), None)
        if kind is None:
            return None
        if len(picture) <= LOOK_BYTES:
            return self.picture_block(picture, kind)
        try:
            return self.picture_block(picture_of(picture, "image"))
        except NoPicture:
            return None

    def game_report(self, turn: Turn, manifest: dict[str, Any], said: str, look: bool, only: str | None = None) -> list[dict[str, Any]]:
        """A game tool's answer once its change is written: what changed, what the page made of it, and a picture where `look`.

        The page's problems are its own words, each naming the thing,
        setting, or script it concerns; `only` keeps those of one script. The
        change is said to be seen, and pictured, only where the page answered
        with this revision or a later one; an answer of an older revision, or
        of none, means the change is saved and not yet shown.
        """
        settled, why = self.game_seen(turn, manifest["rev"])
        problems = [
            problem
            for problem in (settled or {}).get("problems") or []
            if isinstance(problem, dict) and (only is None or problem.get("where") == only)
        ]
        applied = settled.get("rev") if settled else None
        shown = isinstance(applied, int) and not isinstance(applied, bool) and applied >= manifest["rev"]
        if settled is None:
            seen = why
        elif not shown:
            seen = (
                "The change is saved, but the page had not applied it when it answered, so the person does not see it "
                "yet; their game takes it as soon as their page does."
            )
        else:
            seen = "The person's game shows it now."
        text = f"{said} {seen}"
        if problems:
            text += " What the page could not do: " + "; ".join(f"{one.get('where')}: {one.get('message')}" for one in problems)
        facts = {"rev": manifest["rev"], "seen": shown, "problems": problems}
        if settled and isinstance(settled.get("position"), list):
            facts["player_at"] = settled["position"]
        facing = facing_of(settled)
        if facing is not None:
            facts["facing"] = [round(facing[0], 3), 0, round(facing[1], 3)]
        blocks: list[dict[str, Any]] = [{"type": "text", "text": f"{text}\n{json.dumps(facts)}"}]
        picture = self.game_picture(turn) if look and shown else None
        if picture is not None:
            blocks.append(picture)
        return blocks

    def game_files(
        self, turn: Turn, files: list[dict[str, Any]], tags: list[str], kinds: list[str]
    ) -> tuple[list[dict[str, Any]], list[str], list[str]]:
        """Library entries brought into a game's files: each tag's newest file of one of `kinds` (any file with none), and the names they are kept under.

        A file whose name another file of the game holds is kept under a new
        one (`game.file_added`); the third value says so for each, as
        `theme.mp3 is stored as theme-2.mp3`, since a script asks for a file
        by the name it is kept under.

        Raises:
            Refused: 404 for a tag no entry has, 409 for an entry with no such file.
        """
        names, renamed = [], []
        for tag in tags:
            (row,) = self.sessions.assets_by_tags(turn.project, [tag])
            endings = tuple(f".{kind.lower()}" for kind in kinds)
            media = next((item for item in row["media"] if not endings or item["name"].lower().endswith(endings)), None)
            if media is None:
                wanted = ", ".join(endings) or "file"
                raise Refused(409, f"{row['tag']} has no {wanted} for the game. Make or add one first.")
            files, name = game.file_added(files, media["name"], media["path"])
            names.append(name)
            if name != media["name"]:
                renamed.append(f"{media['name']} is stored as {name}")
        return files, names, renamed

    def tagged_things(
        self, turn: Turn, files: list[dict[str, Any]], given: Any, what: str, faults: list[Refused] | None = None
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Things as `game_world` takes them, each a JSON object, with every file field given as a library tag replaced by its file's name.

        A file field (`game.file_fields`) given `@tag` brings that entry's
        newest file of the field's kinds into the game's files
        (`game_files`), so a poster or a model already in the library goes
        into the world in the same call. With `faults`, a tag that brings no
        file is put there and its field left out, so the rest of the call is
        still checked (`game.world_changed`).

        Raises:
            Refused: 400 for a list that is not of objects; and, without `faults`, as `game_files` does.
        """
        if given is None:
            return files, []
        if not isinstance(given, list) or not all(isinstance(one, dict) for one in given):
            raise Refused(400, f"{what} is a list of objects, one a thing.")
        table = game.world_tables()["thing"]
        things = []
        for one in given:
            thing = dict(one)
            for name, value in list(thing.items()):
                field = table.get(name) or {}
                if field.get("type") == "file" and isinstance(value, str) and value.startswith("@"):
                    try:
                        files, (thing[name],), _ = self.game_files(turn, files, [value], list(field.get("kinds", [])))
                    except Refused as refused:
                        if faults is None:
                            raise
                        faults.append(refused)
                        del thing[name]
            things.append(thing)
        return files, things

    def placed(self, turn: Turn, manifest: dict[str, Any], things: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Things to add with a place for each the agent gave none (`prop.place`): a row ahead of where the player stands (`game.placed`).

        Where the player stands and faces is the page's to say
        (`standing`), asked only when a thing needs a place.
        """
        place = game.prop().get("place")
        if not any(place and game.needs_place(thing, place) for thing in things):
            return things
        at, facing = self.standing(turn, manifest)
        return game.placed(things, at, facing)

    def standing(self, turn: Turn, manifest: dict[str, Any]) -> tuple[tuple[float, float, float], tuple[float, float]]:
        """Where the player's feet are and the level way it faces, as the person's page says of the manifest's revision (`game_seen`).

        With no page it is the world's middle, facing +z, and so is a facing
        the page does not give (`facing_of`).
        """
        settled, _ = self.game_seen(turn, manifest["rev"])
        at = (settled or {}).get("position")
        x, y, z = at if isinstance(at, list) and len(at) == 3 and all(game.number(one) for one in at) else (0.0, 0.0, 0.0)
        return (float(x), float(y), float(z)), facing_of(settled) or game.START_FACING

    def tool_game_world(
        self,
        turn: Turn,
        look: dict[str, Any] | None = None,
        add: list[dict[str, Any]] | None = None,
        change: list[dict[str, Any]] | None = None,
        remove: list[str] | None = None,
        reset: bool = False,
        play: dict[str, Any] | None = None,
        scripts: list[dict[str, Any]] | None = None,
    ) -> Result:
        """Change the game's world in one call, held to `game.json`'s tables (`game.world_changed`), as one `game` event the page applies in place.

        The character and the tuning are left as they are. Library tags in
        file fields come in as the game's files (`tagged_things`), a thing
        given no place lands ahead of the player (`placed`), `scripts` are
        written as `game_script` writes one (`script_added`), and only the
        files something still names stay (`game.kept_files`). The answer is
        what the page made of it, with a picture (`game_report`). A change
        that changes nothing writes nothing.

        Raises:
            Refused: 409 for a project that is no game, 400 for nothing to change; and as `game.world_changed`,
                `tagged_things`, and `game_files` do. Nothing is written then.
        """
        self.playing(turn)
        if not (look or add or change or remove or reset or play or scripts):
            raise Refused(400, "Say what to change: look, add, change, remove, reset, play, or scripts.")
        if scripts is not None and not (isinstance(scripts, list) and all(isinstance(one, dict) for one in scripts)):
            raise Refused(400, 'scripts is a list like [{"name": "rules", "code": "..."}].')
        with turn.game_lock:
            previous = self.game_manifest(turn)
            current = {**game.EMPTY, **(previous or {})}
            files, faults = list(current["files"]), []
            listed = {}
            for what, given in (("add", add), ("change", change)):
                try:
                    files, listed[what] = self.tagged_things(turn, files, given, what, faults)
                except Refused as refused:
                    faults.append(refused)
                    listed[what] = []
            world, said = game.world_changed(
                current["world"], [file["name"] for file in files], look, self.placed(turn, current, listed["add"]),
                listed["change"], remove, reset, play, faults,
            )
            unchanged = world == current["world"] or current["world"] is None and world == game.base_world()
            written = {**current, "world": current["world"] if unchanged else world, "files": files}
            said = [] if unchanged else said
            for one in scripts or []:
                kept = game.kept_files(written)
                added = self.script_added(turn, current, written["scripts"], kept, one.get("name"), one.get("code"), one.get("files"))
                if added is None:
                    continue
                written["scripts"], written["files"], line = added
                said.append(line.rstrip("."))
            if not said:
                return Result("Nothing changed: the world already is so.", "The world already is so")
            manifest = self.change_game(
                turn, previous, world=written["world"], scripts=written["scripts"], files=game.kept_files(written)
            )
        count = len((world or game.base_world())["things"])
        told = f"The person's game changed: {'; '.join(said)}. It holds {count} things; the character was not touched."
        return Result(self.game_report(turn, manifest, told, look=True), f"Changed the game's world: {'; '.join(said)}"[:200])

    def tool_game_play(self, turn: Turn, steps: list[dict[str, Any]] | None = None) -> Result:
        """Have the person's page play the game through steps (`game.play`) and answer with what it found and a picture.

        The page plays at once without waiting for frames, so a paused game or
        a hidden tab is checked all the same, and starts the game over before
        and after. With no steps it aims at the nearest target and fires for
        `game.PLAY_SECONDS`. A project no page has open is not played.

        Raises:
            Refused: 409 for a project that is no game, or whose page is not open to play it; 400 for steps
                that are no list of objects; and as `ask_page` does.
        """
        app = self.playing(turn)
        if steps is not None and not (isinstance(steps, list) and steps and all(isinstance(step, dict) for step in steps)):
            raise Refused(400, 'steps is a list like [{"seconds": 10, "aim": "nearest", "fire": true}].')
        if app not in self.page(turn).ready([app]):
            raise Refused(409, "No page has the game open, so it cannot be played now. The game is saved; say it is not yet tried.")
        given = steps or [{"seconds": game.PLAY_SECONDS, "aim": "nearest", "fire": True}]
        answer = self.ask_page(turn, app, "call", method=PLAY_METHOD, params={"steps": given})
        answered = answer.result
        facts = answered["result"] if isinstance(answered, dict) and "result" in answered else answered
        if not isinstance(facts, dict):
            raise Refused(502, "The person's page said nothing of what it played. Try again.")
        blocks: list[dict[str, Any]] = [{"type": "text", "text": f"The game played itself and started over.\n{json.dumps(facts)}"}]
        if answer.files:
            picture = self.page_file(turn, app, answer, self.sessions.config.preview_limit_bytes, f"{self.app_name(app)}'s screen")
            if picture.startswith(b"\x89PNG") and len(picture) <= LOOK_BYTES:
                blocks.append(self.picture_block(picture, "image/png"))
            else:
                try:
                    blocks.append(self.picture_block(picture_of(picture, "image")))
                except NoPicture:
                    pass
        return Result(blocks, game.played_line(facts))

    def tool_project_kind(self, turn: Turn, kind: str) -> Result:
        """Change the project to another of its discipline's kinds, keeping everything it holds.

        The project keeps its library, chat, plan, and the browser game's
        manifest in the log, which plays again if the kind is changed back and
        which its share link plays until an Unreal build is published
        (`Sessions.shared_game`). The page learns of it from a `library` event
        naming the `format`, on which it reads the project again.

        A browser game becomes a cloud kind only where cloud engines are open
        to the account (`Sessions.paid_needed`), since the browser game would
        leave the Screen for one that could not be started; refused, the page
        shows the person the step and the agent goes on with the browser game.

        Raises:
            Refused: 400 for a kind the discipline does not offer.
            PlanNeeded: A cloud kind for a browser game where cloud engines are not open to the account.
        """
        discipline = self.sessions.catalog.disciplines.get(turn.project["discipline"], {})
        formats = discipline.get("formats") or []
        if kind not in formats:
            raise Refused(400, f"This project's kinds are: {', '.join(formats) or 'none'}.")
        if kind == turn.project["format"]:
            return Result(f"The project already is a {kind}.", f"Already a {kind}")
        after = {**turn.project, "format": kind}
        if self.sessions.catalog.game_app(turn.project) and self.sessions.catalog.unreal_project(after):
            self.sessions.paid_needed(turn.user)
        manifest = self.game_manifest(turn)
        self.sessions.set_kind(turn.project, kind)
        row = self.store.rows("projects", id=f"eq.{turn.project_id}")[0]
        turn.project.update(format=row["format"], library_sections=row["library_sections"])
        turn.event("library", {"sections": row["library_sections"], "format": kind})
        kept = "Its library, chat, plan, and the game made so far are kept."
        if self.sessions.catalog.unreal_project(turn.project):
            next_step = self.unreal_start(manifest)
        elif self.sessions.catalog.game_app(turn.project):
            next_step = "Go on now with the games skill and the game_ tools."
        else:
            next_step = "Go on now with what they asked."
        return Result(f"The project is now: {kind}. {kept} {next_step}", f"Made it: {kind}")

    def tool_game_script(
        self, turn: Turn, name: str, code: str | None = None, files: list[str] | None = None, remove: bool = False
    ) -> Result:
        """Write, replace, or remove one of the game's scripts, its code kept as a file of the project, as one `game` event.

        The code is never in the event: each version is a new file under the
        project's `game/` folder of the bucket, named in the manifest's
        `files`, which the page fetches as it does a model. `files` brings
        library entries the script reads into the game's files and names
        them on the script, so they stay while it does. The answer is what
        the page reported of this script (`game_report`).

        Raises:
            Refused: 409 for a project that is no game; 400 for a name that is no slug or no code to write;
                404 for a script to remove that the game does not have; 413 for code over `scripts.limits.bytes`
                or a script past `scripts.limits.count`; and as `game_files` does. The same code and files as
                the script already has write nothing.
        """
        self.playing(turn)
        if not isinstance(name, str) or not game.SLUG.fullmatch(name):
            raise Refused(400, "A script's name is a slug of lowercase letters, digits, and hyphens, like coins.")
        with turn.game_lock:
            previous = self.game_manifest(turn)
            current = {**game.EMPTY, **(previous or {})}
            if remove:
                scripts = [script for script in current["scripts"] if script["name"] != name]
                if len(scripts) == len(current["scripts"]):
                    known = ", ".join(script["name"] for script in current["scripts"]) or "none"
                    raise Refused(404, f"The game has no script {name}. Its scripts: {known}.")
                kept = game.kept_files({**current, "scripts": scripts})
                said = f"The script {name} is removed, and everything it added with it."
            else:
                added = self.script_added(turn, current, current["scripts"], current["files"], name, code, files)
                if added is None:
                    return Result(f"Nothing changed: the script {name} already is this code, with these files.", "The script already is so")
                scripts, kept, said = added
            manifest = self.change_game(turn, previous, scripts=scripts, files=game.kept_files({**current, "scripts": scripts, "files": kept}))
        running = ", ".join(script["name"] for script in scripts) or "none"
        told = f"{said} Scripts the game runs: {running}."
        return Result(self.game_report(turn, manifest, told, look=False, only=name), said)

    def script_added(
        self, turn: Turn, current: dict[str, Any], scripts: list[dict[str, Any]], files: list[dict[str, Any]],
        name: Any, code: Any, tags: list[str] | None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str] | None:
        """A game's scripts and files with one script written or replaced, its code uploaded as a new file of the project.

        Returns:
            The scripts, the files, and a sentence for the answer, or `None`
            where the script already is this code with these files.

        Raises:
            Refused: 400 for a name that is no slug or no code; 413 for code over `scripts.limits.bytes` or a
                script past `scripts.limits.count`; and as `game_files` does.
        """
        if not isinstance(name, str) or not game.SLUG.fullmatch(name):
            raise Refused(400, "A script's name is a slug of lowercase letters, digits, and hyphens, like coins.")
        if not isinstance(code, str) or not code.strip():
            raise Refused(400, "Give the script's whole code.")
        rest = [script for script in scripts if script["name"] != name]
        had = len(rest) != len(scripts)
        limits = game.script_limits()
        size = len(code.encode())
        if limits.get("bytes") is not None and size > limits["bytes"]:
            raise Refused(413, f"A script can be up to {limits['bytes'] // 1024} KB; this one is {size // 1024} KB.")
        if not had and limits.get("count") is not None and len(rest) >= limits["count"]:
            raise Refused(413, f"A game runs at most {limits['count']} scripts. Replace or remove one first.")
        kept, uses, renamed = self.game_files(turn, game.kept_files({**current, "scripts": rest, "files": files}), tags or [], [])
        # Named by its code, so the page, which caches a file by its path, downloads and restarts it only when the code changed
        digest = hashlib.sha256(code.encode()).hexdigest()[:16]
        path = f"{turn.project['user_id']}/{turn.project['id']}/{GAME_FOLDER}/{digest}-{name}.js"
        before = next((script for script in scripts if script["name"] == name), None)
        paths = {file["name"]: file["path"] for file in files}
        if before and paths.get(before["file"]) == path and before.get("files", []) == uses:
            return None
        self.store.upload(LIBRARY_BUCKET, path, code.encode(), "text/javascript")
        kept, file = game.file_added(kept, f"{name}.js", path)
        said = f"The script {name} is {'replaced' if had else 'written'} ({size} bytes)."
        if uses:
            said += f" It reads with game.file: {', '.join(uses)}."
        if renamed:
            said += f" Mind the names: {'; '.join(renamed)}."
        return [*rest, {"name": name, "file": file, **({"files": uses} if uses else {})}], kept, said

    def tool_game_prop(self, turn: Turn, image: str, thing: dict[str, Any] | None = None) -> Result:
        """Make a 3D model of a library picture on the service `game.json`'s `prop` names, and place it in the game's world.

        It is `game_character`'s path for a thing of the world: the call is
        settled first (`fal_input`), so it is asked about, priced, and refused
        before anything changes; the thing is held to the tables with its
        picture before anything is spent; then the world takes the thing with
        its picture and when the build began, which the game shows standing
        at once; once the model is back it is kept in the picture's own entry
        and the thing takes it and when it ended. The thing's fields for
        these, and for its place, are the ones `prop` names (`picture_field`,
        `model_field`, `build_fields`, `place`). A build that fails, is
        stopped, or brings no model sets its failure and end and keeps the
        picture. Library tags in `thing`'s file fields come in as
        `game_world`'s do (`tagged_things`).

        The thing is named after the picture's tag unless `thing` gives an
        id. An id held by a model built from this same picture is that
        model built again: it is replaced, keeping its place and the fields
        it set. Any other thing is never replaced: a default id it holds
        gives way to a fresh one (`game.id_from`), and an id the agent gave
        is refused. The result says which happened.

        The build's end is written over the game as it is then (`latest`),
        so a change made while the model was built, such as a piece the
        person added from the catalog, stays; only where the thing being
        built is gone from it is the end written over the game as the build
        began.

        Raises:
            Refused: 409 for a project that is no game, an entry with no picture, or a given id another thing
                holds; 404 for a tag no entry has; 400 for a thing the tables refuse; 502 for a result with no
                model to keep; and as `fal_input` and `tagged_things` do.
            GenerationStopped: The turn was stopped while the model was built.
        """
        self.playing(turn)
        service = game.prop()
        build = game.build_fields()
        picture_field, model_field = service["picture_field"], service["model_field"]
        (row,) = self.sessions.assets_by_tags(turn.project, [image])
        picture = next((item for item in row["media"] if item["kind"] == "image"), None)
        if picture is None:
            raise Refused(409, f"{row['tag']} has no picture yet. Make its picture first, then build it.")
        if thing is not None and not isinstance(thing, dict):
            raise Refused(400, 'thing is an object of fields: {"id": "cat-statue", "at": [-4, 0, 3]}.')
        found, arguments, sent = self.fal_input(turn, service["endpoint"], dict(service["input"]), {service["image"]: [image]})
        with turn.game_lock:
            previous = self.game_manifest(turn)
            current = {**game.EMPTY, **(previous or {})}
            files, picture_name = game.file_added(list(current["files"]), picture["name"], picture["path"])
            files, given = self.tagged_things(turn, files, None if thing is None else [thing], "thing")
            asked = dict(given[0]) if given else {}
            by_id = {one["id"]: one for one in (current["world"] or game.base_world())["things"]}

            def rebuilt(one: dict[str, Any]) -> bool:
                return one["shape"] == service["shape"] and one.get(picture_field) == picture_name

            wanted = game.slugged(row["tag"], 40)
            chose = bool(asked.get("id"))
            if chose:
                named = asked["id"]
                if named in by_id and not rebuilt(by_id[named]):
                    raise Refused(
                        409,
                        f"The world already has {named}, which is not a model of {row['tag']}: give the model another id, "
                        f"or remove or change {named} with game_world first.",
                    )
            else:
                named = wanted if wanted in by_id and rebuilt(by_id[wanted]) else game.id_from(row["tag"], by_id)
            earlier = by_id.get(named)
            if earlier is not None:
                asked = {**{key: value for key, value in earlier.items() if key not in (model_field, *build.values())}, **asked}
                how = f"It replaces the earlier model of {row['tag']}, {named}, where it stood."
            elif named != wanted and not chose:
                how = f"It is {named}, since the world's {wanted or 'id'} is another thing, which is left as it is."
            else:
                how = ""
            asked.update({"id": named, "shape": service["shape"], picture_field: picture_name})
            world, _ = game.world_changed(
                current["world"], [file["name"] for file in files], add=self.placed(turn, current, [asked]),
                remove=[named] if earlier is not None else None,
            )
            started = time.time()

            def with_thing(manifest: dict[str, Any], files: list[dict[str, Any]], **fields: Any) -> dict[str, Any]:
                things = [{**one, **fields} if one["id"] == named else one for one in manifest["world"]["things"]]
                changed_world = {**manifest["world"], "things": things}
                return self.change_game(turn, manifest, world=changed_world, files=game.kept_files({**manifest, "world": changed_world, "files": files}))

            def ended(manifest: dict[str, Any], files: list[dict[str, Any]], failed: str, at: float) -> dict[str, Any]:
                return with_thing(manifest, files, **{build["failed"]: failed, build["finished"]: at})

            building = with_thing({**current, "world": world}, files, **{build["started"]: started})

        def latest() -> dict[str, Any]:
            newest = self.game_manifest(turn)
            if newest and newest["rev"] > building["rev"] and any(one["id"] == named for one in (newest.get("world") or {}).get("things", [])):
                return {**game.EMPTY, **newest}
            return building

        try:
            output, made, left, credits = self.fal_ran(turn, found, arguments, sent)
            wanted_file = next((one for field in service["model"] for one in made if one.where == field), None)
            target, media, _ = self.keep(turn, [wanted_file.url], row, row["tag"].lstrip("@"), left) if wanted_file else (row, [], [])
        except (GenerationStopped, TurnStopped):
            with turn.game_lock:
                then = latest()
                ended(then, then["files"], BUILD_STOPPED, time.time())
            raise
        except Exception:
            with turn.game_lock:
                then = latest()
                ended(then, then["files"], game.BUILD_FAILED, time.time())
            raise
        finished = time.time()
        if not media or target is None:
            with turn.game_lock:
                base = latest()
                ended(base, base["files"], game.NO_MODEL, finished)
            failed = f"{found.id} answered without a model to keep ({'; '.join(left) or 'none of ' + ', '.join(service['model'])})."
            charged = "" if credits is None else f" The call was charged, {credits_said(credits)}, as fal billed it."
            raise Refused(502, f"{failed} The picture stays in the game.", f"{failed}{charged} The picture stays in the game.")
        kept = target["media"][0]
        with turn.game_lock:
            base = latest()
            files, model_name = game.file_added(base["files"], kept["name"], kept["path"])
            built = with_thing(base, files, **{model_field: model_name, build["finished"]: finished})
        seconds = finished - started
        facts = {"model": found.id, "thing": named, "saved_to": row["tag"], "seconds": round(seconds, 1)}
        told = (
            f"{named} is in the game as a 3D model, {seconds:.0f} seconds after the build started, kept in {row['tag']} "
            f"beside its picture; change it by its id with game_world. {how} {json.dumps(facts)}"
        ).replace("  ", " ")
        return Result(self.game_report(turn, built, told, look=True), self.costed(f"{named} in 3D in {seconds:.0f} s", credits), media=media)
