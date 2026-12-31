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
        "finish_draft", "media_edit", "preview", "library_keep", "video_styles",
    ),
    "cinematic": (
        "show_ui", "media_route", "treg_call", "generate_video", "show_take", "scene_look", "finish_draft", "shot_redo", "video_frame",
        "audio_stems", "preview", "library_keep", "engine_import",
    ),
    "movie": (
        "show_ui", "generate_video", "show_take", "generate_audio", "finish_draft", "scene_look", "video_frame", "set_library_sections",
        "library_read", "engine_import", "filmcraft",
    ),
    "animated-short": ("show_ui", "treg_call", "show_take", "generate_audio", "finish_draft", "library_keep", "preview", "video_frame"),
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
    "soundcraft": (*_STUDIO, "filmcraft", "generate_audio", "fal_models", "fal_run"),
    "cadcraft": _STUDIO,
    "scoreroom": (*_BROWSER_ONLY, "filmcraft", "generate_audio"),
    "hyperframes": (
        "engine_exec", "engine_files", "engine_import", "engine_send", "engine_stop", "generate_audio", "preview",
        "library_keep",
    ),
    "architecture": (*_STUDIO, "set_library_sections"),
    "motion": ("show_ui", "treg_call", "brand_kit", "engine_start", "generate_audio", "social_post", "preview", "library_keep"),
    "beat-sampling": ("audio_stems", "voice_clone", "preview", "library_keep"),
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
    "blood": (*_SITE, "engine_import", "generate_audio", "github_read", "github_save"),
    "bloodshot": _FILM_CODE,
    "retina": _FILM_CODE,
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

# What each tool does, in the few words the shelf lists it with, in the order it lists them
LINES: Mapping[str, str] = {
    "generate_audio": "make music, a voice, or a sound effect",
    "voice_clone": "clone a voice from a recording",
    "voice_delete": "delete a cloned voice",
    "audio_stems": "split a recording into stems",
    "generate_video": "make a video clip",
    "show_take": "show a video's take to approve",
    "finish_draft": "finish an approved draft video",
    "media_route": "choose the model for a picture or video",
    "media_edit": "edit, upscale, or lip-sync media",
    "shot_redo": "redo one shot of a video",
    "shot_dialogue": "change the lines of one shot",
    "video_frame": "take a frame from a video",
    "scene_look": "fix a film's light and colors",
    "video_styles": "styles for videos drawn in code",
    "cinematic_guide": "shot and camera craft",
    "filmcraft": "edit a timeline in FilmCraft",
    "shader_check": "check a GLSL shader and run it live",
    "shader_render": "render a shader to a still or a clip",
    "generate_image": "make or edit a picture",
    "media_feedback": "record what the person thought of a result",
    "fal_models": "search fal's models",
    "fal_model": "one fal model's inputs",
    "fal_run": "run any fal model",
    "brand_kit": "the project's brand kit",
    "engine_start": "start an app: Blender, FilmCraft, Unreal, and more",
    "engine_list": "apps running now",
    "engine_stop": "stop an app",
    "engine_screenshot": "see an app's screen",
    "engine_exec": "run a command on an app's machine",
    "engine_show": "show an app's view to the person",
    "engine_import": "copy library files to an app's folder",
    "engine_call": "call an app's own commands",
    "engine_files": "list an app's files",
    "engine_send": "write a file to an app's folder",
    "library_keep": "keep an app's file in the library",
    "game_script": "write and play a Three.js game",
    "game_character": "make a game character",
    "game_set": "make a game's set",
    "game_world": "build a game's 3D world",
    "game_prop": "make a game prop",
    "game_play": "play the game and see what happened",
    "project_kind": "change the project's kind, like to Unreal",
    "catalog_search": "search ready 3D models",
    "catalog_add": "add a ready 3D model to the library",
    "unreal_projects": "Unreal projects there are",
    "unreal_open": "open an Unreal project",
    "unreal_new": "start a new Unreal game",
    "unreal_templates": "show the templates, when asked to see them",
    "unreal_editor": "start or stop the Unreal editor",
    "unreal_mcp": "drive the Unreal editor",
    "unreal_assets": "find Unreal assets",
    "unreal_preview": "play an Unreal game in the browser",
    "unreal_publish": "publish an Unreal game",
    "artifact": "publish a page or app beside the chat",
    "preview": "show work in progress",
    "github_save": "commit and push to GitHub",
    "github_pr": "open a pull request",
    "github_checks": "a pull request's checks",
    "github_merge": "merge a pull request",
    "github_read": "read a GitHub repository",
    "github_import": "bring a repository into the project",
    "social_post": "publish a social post",
    "schedule": "work later or on a rhythm, by itself",
    "ads": "plan, launch, and read ad campaigns",
    "connectors": "the accounts the person connected",
    "connector_call": "use a connected account",
    "treg_search": "search outside data and tools",
    "treg_tool": "one outside tool's inputs",
    "treg_call": "run an outside tool",
    "http_request": "call a web address",
    "credits": "the person's balance",
    "library_read": "read a library document",
    "set_library_sections": "set the library's sections",
    "library_list": "list the library",
    "library_look": "look at library media",
    "library_upsert": "add or change a library entry",
    "workspace": "run code on a scratch machine",
    "ask_user": "ask the person",
    "show_ui": "show a card",
    "update_plan": "show the plan",
    "memory_save": "remember something about the person",
    "memory_forget": "forget a memory",
    "memory_list": "what is remembered",
    "skill_save": "save a skill of the person's",
    "sessions_list": "the person's other projects",
    "session_read": "read another project's conversation",
    "session_look": "look at another project's media",
    "session_bring": "bring media from another project",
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
    """What the system prompt says of the tools on the shelf, a line each, or nothing where none are.

    The order is `LINES`'s, with a tool it does not name after them by name, so
    the text is the same whatever order the tools came in.
    """
    if not shelved:
        return ""
    names = [name for name in LINES if name in shelved] + sorted(set(shelved) - set(LINES))
    lines = "\n".join(f"- {name}: {LINES[name]}" if name in LINES else f"- {name}" for name in names)
    return (
        "# Finding a tool\n\nThese tools are yours too; their definitions are not loaded yet. Opening a skill or "
        "starting an app loads the ones it uses, and `ToolSearch` loads any by name (`select:name,name`) or by what "
        "it does, without mentioning it to the person. Never say you lack one of these or ask for a plugin.\n" + lines
    )


def brings(tool: str, arguments: Mapping[str, Any]) -> tuple[str, ...]:
    """The tools a call loads, if any: a skill's for opening it (`SKILLS`), an app's for starting it (`APPS`), a new kind's
    (`FORMATS`) for changing to it, and an opening's for planning a production (`PLANNING`).
    """
    if tool == "Skill":
        return SKILLS.get(str(arguments.get("skill", "")), ())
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
