# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Which of the agent's tools a conversation starts with, which wait on a shelf, and what brings them off it.

A tool's definition is thousands of characters, and every request carries
each definition it has, so a greeting that carries every tool pays for
shaders and game engines it will not touch. Where tools are given on demand
(`controls.ON_DEMAND`), a request carries the ones every kind of project
starts with (`CORE`) and those of the project's own kind (`KINDS`, or
`FORMATS` where the chosen format says more), and every other tool is on the
shelf: named to the agent with a few words each (`listing`), and loaded by
`ToolSearch`, by calling it, or by what the agent opens. Opening a skill,
starting an app, or planning a film loads what it uses (`brings`), so the
agent rarely searches.

A project whose first turn is handed the table of routes instead of a kind's
opening (`routed`, `skills/studio/references/routes.md`) also starts with each
tool a route makes its first thing with (`ROUTES`, and `PLAY` where a game can
be played), so nothing has to be searched for before the person sees it. What
such a start cannot also hold stays on the shelf and is brought by the skills
that use it.

The start is the same for every project of a kind and at every turn, whatever
was loaded since, since a provider's cache of a request holds only as long as
the request begins with the same bytes.

Where a provider holds a tool's definition back itself (Anthropic's deferred
tools), the loops use that. Where the loaded definitions have to travel as
words (the Claude program, whose hooks cannot mark a tool as loaded), they are
written out by `written`, in pieces no longer than the program passes on
whole (`PIECE_CHARACTERS`); a tool called without its definition is checked
against its schema all the same.
"""

from __future__ import annotations

import json
from typing import Any, Awaitable, Callable, Collection, Iterable, Mapping, Protocol, Sequence

from media_route import PRODUCTIONS
from merged import offered

# What every project starts with: talking, asking, showing a card, a first picture, the workspace, the
# library, and the plan
CORE = frozenset({
    "ask_user", "show_ui", "update_plan", "generate_image", "library_list", "library_look", "library_upsert",
    "workspace",
})

FILM = frozenset({"media_route", "generate_video", "show_take"})
SOUND = frozenset({"generate_audio", "voice_clone", "audio_stems"})
ENGINES = frozenset({"engine_start", "engine_exec", "engine_screenshot", "engine_show", "engine_import"})
GAME = frozenset({"engine_start", "engine_screenshot", "game_script", "game_play", "catalog_search", "catalog_add"})
UNREAL = frozenset({"engine_start", "unreal_projects", "unreal_open", "unreal_new", "unreal_editor", "preview"})
PAGES = frozenset({"artifact", "preview"})

# What a project of a discipline (`catalog.json`) starts with beside `CORE`
KINDS: Mapping[str, frozenset[str]] = {
    "media": FILM,
    "animation": FILM,
    "music": SOUND,
    "games": GAME,
    "architecture": ENGINES,
    "technology": PAGES,
    "experiences": PAGES,
}
# A format of a discipline that starts with other tools than its discipline does
FORMATS: Mapping[str, frozenset[str]] = {
    "Unreal Engine game": UNREAL,
    "3D object": ENGINES,
}

# A guide that is now a page of another: its old name, the guide that holds it, and the page under that guide
MOVED = {
    "animated-short": ("video", "references/animated-short.md"),
    "beat-sampling": ("soundcraft", "references/beat-sampling.md"),
    "bloodshot": ("blood", "references/bloodshot.md"),
    "retina": ("blood", "references/retina.md"),
}
# The apps run by commands and files in a shared folder
_STUDIO = (
    "engine_start", "engine_exec", "engine_call", "engine_send", "engine_files", "engine_import",
    "engine_screenshot", "engine_stop", "preview", "library_keep",
)
# An app that runs in the person's browser alone: no shell, no project folder, and nothing to send into
_BROWSER_ONLY = (
    "engine_start", "engine_call", "engine_import", "engine_screenshot", "engine_stop", "preview", "library_keep",
)
_UNREAL = (
    "unreal_projects", "unreal_open", "unreal_new", "unreal_templates", "unreal_editor", "unreal_mcp",
    "unreal_assets", "unreal_preview", "unreal_publish", "engine_start", "engine_screenshot", "engine_exec",
    "engine_files", "preview", "library_keep",
)
_DOCUMENT = ("engine_import", "library_keep", "library_read", "preview")
_CODE = ("preview", "library_keep", "video_styles")
_SITE = ("artifact", "preview", "library_keep")
# A film written in code, rendered on the workspace or on a larger engine, with its sound
_FILM_CODE = (
    "engine_start", "engine_exec", "engine_send", "engine_files", "engine_stop", "engine_import", "generate_audio",
    "preview", "library_keep",
)

# The disciplines whose kinds each open with a card of their own (`opening_skill` in the catalog)
OPENINGS = frozenset({"media", "games", "architecture"})
# What a route makes its first thing with beside `CORE`: a page, a picture of a machine's work, a sound, a model run
# by name, and the person's file brought to the workspace
ROUTES = frozenset({"artifact", "preview", "generate_audio", "fal_run", "engine_import"})
# The one call of a game's route, where a game can be played (`plays`), and the change to an Unreal kind
PLAY = frozenset({"game_world"})
# What a routed start leaves on the shelf to stay within a start's size: a game's, the card tool; a film's or an
# animation's, its plan and its take card, which the video skills bring
PLAY_WITHHELD = frozenset({"show_ui"})
FILM_WITHHELD = frozenset({"media_route", "show_take"})

# What opening a skill loads. A skill not named here loads nothing: the agent searches for what it needs
SKILLS: Mapping[str, tuple[str, ...]] = {
    "video": (
        "show_ui", "media_route", "treg_call", "generate_video", "show_take", "generate_audio", "scene_look", "shot_redo", "shot_dialogue",
        "finish_draft", "media_edit", "preview", "library_keep", "video_styles", "video_frame",
    ),
    "cinematic": (
        "show_ui", "media_route", "treg_call", "generate_video", "show_take", "scene_look", "finish_draft", "shot_redo", "video_frame",
        "audio_stems", "preview", "library_keep", "engine_import",
    ),
    "movie": (
        "show_ui", "generate_video", "show_take", "generate_audio", "finish_draft", "scene_look", "video_frame", "set_library_sections",
        "library_read", "engine_import", "filmcraft",
    ),
    "previs-film": ("cinematic_guide", "generate_video", "show_take", "scene_look", "preview"),
    "shaders": ("shader_check", "shader_render", "generate_audio", "social_post"),
    "games": (
        "show_ui", "engine_start", "engine_screenshot", "engine_call", "game_script", "game_character", "game_set",
        "game_world", "game_prop", "game_play", "project_kind", "catalog_search", "catalog_add", "generate_audio", "set_library_sections",
    ),
    "unreal": _UNREAL,
    "blender": (*_STUDIO, "engine_show"),
    "filmcraft": (*_STUDIO, "filmcraft"),
    "cutroom": (*_STUDIO, "filmcraft"),
    "lightcraft": (*_STUDIO, "filmcraft", "engine_show"),
    "photocraft": (*_STUDIO, "engine_show", "brand_kit"),
    "vectorcraft": (*_STUDIO, "engine_show", "brand_kit"),
    "soundcraft": (
        *_STUDIO, "filmcraft", "generate_audio", "fal_models", "fal_run", "audio_stems", "voice_clone", "preview", "library_keep",
    ),
    "cadcraft": _STUDIO,
    "scoreroom": (*_BROWSER_ONLY, "filmcraft", "generate_audio"),
    "sound-and-image": (*_STUDIO, "artifact", "generate_audio", "audio_stems", "shader_check"),
    "hyperframes": (
        "engine_exec", "engine_files", "engine_import", "engine_send", "engine_stop", "generate_audio", "preview",
        "library_keep",
    ),
    "architecture": (*_STUDIO, "set_library_sections"),
    "motion": ("show_ui", "treg_call", "brand_kit", "engine_start", "generate_audio", "social_post", "preview", "library_keep"),
    "ads": ("ads", "social_post", "schedule", "preview"),
    "brand": ("brand_kit", "library_keep", "engine_import"),
    "cards": ("show_ui", "preview", "video_styles", "scene_look", "library_keep"),
    "code-film": _CODE,
    "canvas-design": _CODE,
    "theme-factory": _CODE,
    "frontend-design": _SITE,
    "algorithmic-art": _SITE,
    "web-artifacts-builder": _SITE,
    "walkable-worlds": (*_SITE, "engine_import"),
    "blood": ("artifact", *_FILM_CODE, "github_read", "github_save"),
    "docx": _DOCUMENT,
    "pdf": _DOCUMENT,
    "pptx": _DOCUMENT,
    "xlsx": _DOCUMENT,
    "slack-gif-creator": ("engine_import", "library_keep", "preview"),
    "shader-video-editing": ("filmcraft", "generate_video", "library_keep", "preview"),
    "internal-comms": ("http_request",),
}
# What starting an app loads, by its id; an app not named here loads what any app is driven with
APPS: Mapping[str, tuple[str, ...]] = {
    "unreal": _UNREAL,
    "filmcraft": (*_STUDIO, "filmcraft"),
    "cutroom": (*_STUDIO, "filmcraft"),
    "blender": (*_STUDIO, "engine_show"),
    "scoreroom": _BROWSER_ONLY,
}
# What planning a production loads: its opening reads what is trending before its first cards, which it shows
PLANNING = ("treg_call", "show_ui")

# The order the shelf lists the tools in, with a few words for each whose name does not say what it does
LINES: Mapping[str, str] = {
    "generate_audio": "music, voice, sound",
    "voice": "their voice",
    "audio_stems": "",
    "generate_video": "",
    "show_take": "a video to approve",
    "finish_draft": "",
    "media_route": "which model",
    "media_edit": "edit, upscale, lip-sync",
    "shot": "redo a shot or its lines",
    "video_frame": "",
    "scene_look": "a film's light and colors",
    "video_styles": "",
    "cinematic_guide": "camera craft",
    "shader": "GLSL",
    "generate_image": "",
    "media_feedback": "their verdict on a result",
    "fal": "fal's models",
    "brand_kit": "",
    "engine_start": "",
    "engines": "what runs, and stop",
    "engine_screenshot": "",
    "engine_exec": "",
    "engine_show": "",
    "engine_import": "library files to an app",
    "engine_call": "an app's commands",
    "engine_files": "list and copy an app's files",
    "library_keep": "",
    "game_model": "",
    "game_set": "",
    "game_world": "",
    "game_play": "play and script",
    "project_kind": "",
    "catalog": "ready 3D models",
    "unreal_project": "",
    "unreal_templates": "",
    "unreal_editor": "",
    "unreal_mcp": "",
    "unreal_publish": "",
    "artifact": "publish a page",
    "preview": "work in progress",
    "github_save": "",
    "github_pr": "",
    "github_read": "",
    "github_import": "",
    "social_post": "",
    "schedule": "work later or on repeat",
    "ads": "",
    "connectors": "connected accounts",
    "treg_tools": "outside data and tools",
    "http_request": "",
    "credits": "",
    "library_read": "",
    "set_library_sections": "",
    "library_list": "",
    "library_look": "",
    "library_upsert": "",
    "workspace": "run code",
    "ask_user": "",
    "show_ui": "a card",
    "update_plan": "",
    "memory": "about the person",
    "skill_save": "",
    "sessions": "their other projects",
}

# The longest piece of written definitions: the Claude program writes a hook's context past 10,000
# characters to a file and shows the model only its beginning
PIECE_CHARACTERS = 9_500
# How many pieces one opening may bring; what does not fit is left for a search
PIECES = 7

WRITTEN = (
    "These tools of yours are now loaded. Call any of them directly by its name, with the input below; no search is "
    "needed."
)


def routed(discipline: str, chosen_format: str = "") -> bool:
    """Whether a project's first turn is handed the table of routes: no kind's opening stands for it."""
    return discipline not in OPENINGS or not chosen_format


def plays(discipline: str, chosen_format: str = "") -> bool:
    """Whether a routed project can be given a game in the person's tab: one with no discipline yet, or a game's with no kind."""
    return not discipline or (discipline == "games" and not chosen_format)


def start(discipline: str, chosen_format: str = "") -> frozenset[str]:
    """The tools a project of a discipline and format starts with.

    A routed project that can be given a game starts with the routes' tools and
    the game's one call in place of its discipline's, and without the card tool,
    so that it stays within a start's size; a game kind's own tools come with the
    `games` skill, and the card tool with the skills that show cards. A routed
    film or animation project leaves its plan and take card to the video skills.
    """
    base = FORMATS.get(chosen_format, KINDS.get(discipline, frozenset()))
    if not routed(discipline, chosen_format):
        return CORE | base
    if plays(discipline, chosen_format):
        project = {"project_kind"} if discipline else set()
        return (CORE | ROUTES | PLAY | project) - PLAY_WITHHELD
    return (CORE | base | ROUTES) - (FILM_WITHHELD if base >= FILM else frozenset())


def listing(shelved: Collection[str]) -> str:
    """What the system prompt says of the tools on the shelf, their names in one list, or nothing where none are.

    The order is `LINES`'s, with a tool it does not name after them by name, so
    the text is the same whatever order the tools came in.
    """
    if not shelved:
        return ""
    names = [name for name in LINES if name in shelved] + sorted(set(shelved) - set(LINES))
    lines = ", ".join(f"{name} ({LINES[name]})" if LINES.get(name) else name for name in names)
    return (
        "# Finding a tool\n\nThese tools are yours too, not loaded yet: opening a guide or starting an app loads what it "
        "uses, and `ToolSearch` loads any by name (`select:name,name`) or by what it does. Never say you lack one or "
        "ask for a plugin.\n" + lines
    )


def brings(tool: str, arguments: Mapping[str, Any]) -> tuple[str, ...]:
    """The tools a call loads, if any: a skill's for opening it (`SKILLS`), an app's for starting it (`APPS`), a new kind's
    (`FORMATS`) for changing to it, and an opening's for planning a production (`PLANNING`).

    The lists here name operations, and each is loaded as the tool that offers it (`merged.py`).
    """
    return tuple(dict.fromkeys(offered(name) for name in wanted_by(tool, arguments)))


def wanted_by(tool: str, arguments: Mapping[str, Any]) -> Iterable[str]:
    """The operations a call brings (`brings`)."""
    if tool == "Skill":
        name = str(arguments.get("skill", ""))
        return SKILLS.get(MOVED.get(name, (name,))[0], ())
    if tool == "engine_start":
        return APPS.get(str(arguments.get("app", "")), _STUDIO)
    if tool == "project_kind":
        return tuple(sorted(FORMATS.get(str(arguments.get("kind", "")), ())))
    if tool == "media_route" and arguments.get("intent") in PRODUCTIONS:
        return PLANNING
    return ()


def written(tools: Iterable[tuple[str, str, Mapping[str, Any]]]) -> list[str]:
    """Definitions written out for a model whose request does not carry them: each a name, a description, and a schema.

    Returns at most `PIECES` texts of at most `PIECE_CHARACTERS` characters.
    A definition longer than one text is cut into numbered parts, each a text
    of its own, since the program may hand the texts over in any order; one
    there is no text left for is named in the last for `ToolSearch` to load.
    """
    pieces: list[str] = []
    left: list[str] = []
    for name, description, schema in tools:
        block = f"\n\n## {name}\n{description}\nInput schema: {json.dumps(schema, ensure_ascii=False, separators=(',', ':'))}"
        if pieces and len(pieces[-1]) + len(block) <= PIECE_CHARACTERS:
            pieces[-1] += block
            continue
        parts = cut(name, block)
        if len(pieces) + len(parts) <= PIECES:
            pieces.extend(WRITTEN + part for part in parts)
        else:
            left.append(name)
    if left:
        note = f"Also used here, to be loaded before you call them: `ToolSearch` with `select:{','.join(left)}`."
        if pieces and len(pieces[-1]) + len(note) + 2 <= PIECE_CHARACTERS:
            pieces[-1] += f"\n\n{note}"
        else:
            pieces = [*pieces[: PIECES - 1], note]
    return pieces


def cut(name: str, block: str) -> list[str]:
    """A definition's block as one part where a text holds it, else as parts that each say which of how many they are."""
    if len(WRITTEN) + len(block) <= PIECE_CHARACTERS:
        return [block]
    room = PIECE_CHARACTERS - len(WRITTEN) - len(name) - 24
    body = block.removeprefix(f"\n\n## {name}\n")
    total = -(-len(body) // room)
    return [f"\n\n## {name} (part {index + 1} of {total})\n{body[index * room : (index + 1) * room]}" for index in range(total)]


def loaded(shelf: Sequence[str], wanted: Iterable[str], already: Collection[str]) -> list[str]:
    """Those of `wanted` that are on the shelf and not loaded yet, once each, in the order wanted."""
    return [name for name in dict.fromkeys(wanted) if name in shelf and name not in already]


class Defined(Protocol):
    """What a shelf needs of a tool (`turn.ToolSpec` is one)."""

    name: str
    description: str
    input_schema: dict[str, Any]
    searched: bool


class Openings:
    """The definitions a turn on the Claude program hands over as the agent opens a skill or starts an app.

    The program's hooks cannot mark a tool of its own as loaded, and each
    hook's words are passed on whole only up to `PIECE_CHARACTERS`, so the
    loop registers `PIECES` hooks and each hands over one piece (`written`).
    Each tool is written out once a turn. A subagent has its role's tools and
    is handed nothing.
    """

    def __init__(self, tools: Sequence[Defined], prefix: str) -> None:
        """`tools` are the turn's, of which the searched ones are on the shelf; `prefix` is what the program names them with."""
        self.shelf = {tool.name: tool for tool in tools if tool.searched}
        self.prefix = prefix
        self.matcher = f"Skill|{prefix}engine_start|{prefix}project_kind|{prefix}media_route"
        self.done: set[str] = set()
        self.calls: dict[str, list[str]] = {}

    def pieces(self, call_id: str, tool: str, arguments: Mapping[str, Any]) -> list[str]:
        """What a call of the program's brings, written out: the same for every hook that asks about one call."""
        if call_id not in self.calls:
            wanted = brings(tool.removeprefix(self.prefix), arguments)
            names = loaded(list(self.shelf), wanted, self.done)
            self.done.update(names)
            self.calls[call_id] = written(
                (f"{self.prefix}{name}", self.shelf[name].description, self.shelf[name].input_schema) for name in names
            )
        return self.calls[call_id]

    def hooks(self) -> list[Callable[[Any, str | None, Any], Awaitable[dict[str, Any]]]]:
        """The program's `PostToolUse` hooks, one for each piece."""
        return [self.hook(index) for index in range(PIECES)]

    def hook(self, index: int) -> Callable[[Any, str | None, Any], Awaitable[dict[str, Any]]]:
        """The hook that hands over the piece at `index` of what a call brought, where there is one."""

        async def hand(given: Any, call_id: str | None, _: Any) -> dict[str, Any]:
            if given.get("agent_id") or call_id is None:
                return {}
            pieces = self.pieces(call_id, given["tool_name"], given.get("tool_input") or {})
            if index >= len(pieces):
                return {}
            return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": pieces[index]}}

        return hand
