# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Interactive cards: the catalog of what a card is made of, and the check a card passes before it is shown.

The agent answers with a card through one tool, `show_ui`, in one of two
kinds. A `components` card is a tree of the components `moody/ui.json`
defines, which the app renders itself; an `html` card is a document the agent
wrote, which the app runs in a sandboxed frame. Either way the card's event
(`ui` in `moody/STUDIO.md`) is written only once the card is known to render,
so the person never meets a broken one and the model is told what to fix
instead.

`moody/ui.json` is the one definition of the catalog. This module reads it
for three things, and the app reads the same file to render
(`moody/web/src/studio/ui`), so the tool's reference, the check, and the
renderers cannot drift apart:

- `reference` writes the catalog as the few lines the tool's definition
  carries: every component with its properties, the adjustments a picture
  takes, and the shorthand of each list item.
- `Check` walks a card's tree against the catalog. Every component's
  properties are checked by their `kind` (a string, a number in a range, one
  of an enumeration, the name of a file the card carries, a pixel icon, a
  list of a named shape, a condition, a map of adjustments), ids are
  collected, and whatever
  follows an input (`"$id"` in a bindable property, `{id}` in a text, a key of
  `when`) has to name one that exists. The rules that span properties are
  written against the properties, never against a component's name (a
  starting value lies between `min` and `max`, a chosen option is one of
  `options`, a row has a cell per column, the items of `tabs` each answer
  with a value of their own, `markers` lie inside the `length` beside them and
  `stems` are each a part of their own (`in_time`), a property whose `with` names
  other properties' values is given only alongside them, and of the
  properties a component lists in `exactly_one` it is given one, and of those in `at_least_one` some), so a new component is an entry in
  the catalog and nothing here.
- `limits` bounds a card: its nodes and depth, the size of its tree and of an
  `html` document, the files it carries. A limit is catalog data, changed
  there.

Two components reach past the card. A `style_picker` names video styles of
Moody's catalog by their ids, which the check looks up where the
agent's `video_styles` does (`styles.by_id`), never in a copy of its own, so
an id the agent was not given is refused by name. The catalog has two sets,
art styles and drawn ones, and the page's tabs follow the set the card
offers, so a card that mixes them is refused with the ids of each. An offer
of art styles is put in its order (`arranged`, `styles.offered`) as the card
is prepared, so what is stored, shown, and read back is one list. What the
picker answers is read back by `style_answer`, which the control plane
follows to record the project's style and to tell the agent which style was
picked.

A `look_picker` names art styles the same way, and frames of the look library
(`looks.py`), by a frame's id or its kind's. It opens with the first of each
list picked, so its button sends an answer before anything is touched
(`starts_picked` in the catalog), and `arranged` writes into it the frame each
kind stands for and the name of every id, which the page starts its answer from
without loading either library. `look_answer` reads that answer back, and
`style_answer` gives its style, so whatever follows a picked style follows it
from either card.

A problem is a sentence the model can act on: where it is in the tree, which
component and property, what was expected, and the nearest name where one was
misspelled. A card with several problems is refused with all of them, up to
`limits.problems`, so it is fixed in one more call rather than one per
mistake.

A card with a `submit` label locks when its button is pressed. A card may be
`instant` instead: it has no button, and choosing locks it at once. That is
only sound where the choice is all there is to set, so the check allows it for
a `components` card whose one input is a single choice: a component the
catalog marks `instant`, not taking several. A `components` card with no
input has nothing to lock in, so it takes no `submit` either: a card that
shows a delivery is for looking and playing, and the next steps after it are
the agent's question (`ask_user`), never a button on the card.

A card names the files it shows in `media`, each by a library tag or by a
file an engine wrote in the project's folder (`media_requests`); the
components refer to them by name, and the check knows each one's kind before
any file is read, so a card that would be refused costs no upload.

An `html` card's document runs its own script, and a document a page writes
into a frame runs under that page's content security policy. A site that
keeps its own pages to scripts from its own files, as it should, would
therefore stop every card. So the frame a card runs in is a document of this
service (`CARD_FRAME`, served with `card_frame_policy`), which the site
frames with no origin and hands the card's document by a message: a document
that arrives with headers answers to those and not to the page around it.
The policy lets inline script and style run and nothing load from anywhere but
pictures and sound, which the card's own document then narrows to its files;
the frame takes one document, from the page that frames it and no other
window, and puts it in a frame it can never navigate. That inner frame is
given `allow="midi"`, since a feature such as Web MIDI passes from a page to
its frames one level at a time: a card or an artifact reaches the person's
instruments, and its frame still has no network. An artifact, the page
the `artifact` tool publishes, runs in the same document under a policy of its
own (`artifact_frame_policy`): the card's, with the hosts the catalog's
`artifact` lists let in for scripts, style sheets, and fonts, and with WebAssembly the page carries let compile.

A Three.js game runs in a document of this service too (`GAME_FRAME`, served
with `game_frame_policy`), on the same grounds: the site's policy refuses
inline script on every page, and a game is one script the studio hands over
as text. Its frame differs from a card's where a game needs it to: it keeps
talking to the page for as long as the game runs, so it holds no inner frame
and runs the script in its own document, which the studio frames sandboxed to
an opaque origin with pointer lock allowed; and its policy reaches nothing
outside the document at all, not even pictures by address, since every file
of a game arrives as bytes the page hands it, which the script reads back
through `data:` and `blob:` addresses it makes itself.
"""

from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path, PurePosixPath
from typing import Any, Iterator

import looks
import styles

HERE = Path(__file__).resolve().parent
KINDS = ("components", "html")
# An input's id, which is also how a text and a binding name it
ID = re.compile(r"[a-z][a-z0-9_]{0,31}")
# A media file's name within its card
MEDIA_NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}")
# A page's `moody-media://<name>` reference to one of its media files, read exactly as the web app's
# `MEDIA_REFERENCE` (`moody/web/src/studio/ui/sandbox.ts`) reads it to replace it: a name's characters, as many as
# follow, so a full stop after the name or an address's `#t=2` or `?v=1` is not taken for part of it
MEDIA_REFERENCE = re.compile(r"moody-media://([a-z0-9][a-z0-9_-]*)")
# A bindable property's value that follows an input: `$` and the input's id
BINDING = re.compile(r"\$([a-z][a-z0-9_]{0,31})")
# An input's value shown in a text
PLACEHOLDER = re.compile(r"\{([a-z][a-z0-9_]{0,31})\}")
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
# The one comparison a `when` entry may make in place of naming a value
COMPARISONS = ("not", "gt", "lt", "has")
# The document an `html` card's frame is: it waits for the card's document from the page that frames it, and
# runs it in the one frame it will ever hold. It answers no other window and takes no second document, so the
# card it runs cannot replace itself. Nothing in it is fetched.
CARD_FRAME = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="color-scheme" content="dark">'
    "<title>Card</title>"
    "<style>:root{color-scheme:dark}html,body{height:100%;margin:0;background:transparent}"
    "iframe{display:block;width:100%;height:100%;border:0}</style></head><body><script>"
    "(()=>{let opened=false;addEventListener('message',(event)=>{const message=event.data;"
    "if(opened||event.source!==parent||!message||message.moodyFrame!=='open'||typeof message.document!=='string')return;"
    "opened=true;const frame=document.createElement('iframe');frame.setAttribute('sandbox','allow-scripts');"
    "frame.allow='midi';"
    "frame.title=typeof message.title==='string'?message.title:'';frame.srcdoc=message.document;"
    "document.body.appendChild(frame);});parent.postMessage({moodyFrame:'ready'},'*');})();"
    "</script></body></html>"
)
# What the frame's document may do, which the card's document inherits and narrows: run inline script and style,
# show pictures and play sound, and nothing else. No fetch, no font or script from anywhere, and no frame that loads.
CARD_FRAME_POLICY = (
    "default-src 'none'",
    "script-src 'unsafe-inline'",
    "style-src 'unsafe-inline'",
    "img-src data: blob: https: http:",
    "media-src data: blob: https: http:",
    "font-src data:",
    "frame-src 'none'",
    "form-action 'none'",
    "base-uri 'none'",
)
# The document a Three.js game runs in: it says it is there to the page that frames it, and runs the first program
# that page hands it, as a classic script of its own, once. It answers no other window and takes no second program.
# The body fills the frame on a dark ground and keeps touches for the game, not for scrolling or zooming the page.
GAME_FRAME = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
    '<meta name="color-scheme" content="dark"><title>Game</title>'
    "<style>:root{color-scheme:dark}html,body{height:100%;margin:0;overflow:hidden;background:#0b0c10;"
    "touch-action:none;overscroll-behavior:none;-webkit-user-select:none;user-select:none}</style></head><body><script>"
    "(()=>{let booted=false;addEventListener('message',(event)=>{const message=event.data;"
    "if(booted||event.source!==parent||!message||message.moodyGame!=='boot'||typeof message.script!=='string')return;"
    "booted=true;const program=document.createElement('script');program.text=message.script;"
    "document.body.appendChild(program);});parent.postMessage({moodyGame:'shell'},'*');})();"
    "</script></body></html>"
)
# What a game's document may do: run inline script and style, and read pictures, sound, and files only from the
# `data:` and `blob:` addresses it makes of the bytes it is handed (three's model loader fetches a model's textures
# from such addresses). Nothing from any host, and no frame that loads.
GAME_FRAME_POLICY = (
    "default-src 'none'",
    "script-src 'unsafe-inline'",
    "style-src 'unsafe-inline'",
    "img-src data: blob:",
    "media-src data: blob:",
    "connect-src data: blob:",
    "frame-src 'none'",
    "form-action 'none'",
    "base-uri 'none'",
)
# The directives an artifact's frame widens, each to the hosts of its group of the catalog's `artifact`
ARTIFACT_SOURCES = {"script-src": "scripts", "style-src": "styles", "font-src": "fonts"}
# What an artifact's frame adds to a directive beside its hosts: compiling WebAssembly, and no other evaluation
ARTIFACT_KEYWORDS = {"script-src": ("'wasm-unsafe-eval'",)}
# What an `html` card's document calls to report or lock in its value
BRIDGE_CALLS = ("moody.setState", "moody.submit")
# The longest value of an option or a cell
VALUE_CHARS = 200
# The component that offers video styles of Moody's style library, whose answer can set a project's style
STYLE_PICKER = "style_picker"
# The component that offers a cinematic look: an art style, a light, and a palette
LOOK_PICKER = "look_picker"
# A look picker's lists of the look library's ids, each with the aspect its frames show
LOOK_LISTS = (("lights", looks.LIGHT), ("colors", looks.COLOR))
# What a look picker's answer holds, any of them
LOOK_PARTS = frozenset({"style", "own", *(aspect for _, aspect in LOOK_LISTS)})
# The longest line a person describes a style of their own in, as the page's field takes it
OWN_LINE = 200
SCALARS = (str, int, float, bool)


def card_frame_policy(site: str) -> str:
    """The content security policy the card frame's document is served with.

    `site` is the origin of the site whose pages show cards. Only it may frame
    the document where it is known; a deployment that names no site lets any
    page, which costs nothing, since the document holds nothing and does only
    what the page that frames it hands it.
    """
    return "; ".join((*CARD_FRAME_POLICY, f"frame-ancestors {site or '*'}"))


def game_frame_policy(site: str) -> str:
    """The content security policy a game's document is served with: `GAME_FRAME_POLICY`, framed by `site` alone.

    As for a card's frame, a deployment that names no site lets any page
    frame it: the document holds nothing and runs only what its framer hands it.
    """
    return "; ".join((*GAME_FRAME_POLICY, f"frame-ancestors {site or '*'}"))


def artifact_frame_policy(site: str, catalog: UiCatalog) -> str:
    """The content security policy the same frame's document is served with for an artifact's page.

    It is the card frame's policy with the hosts the catalog's `artifact`
    lists added to the directive each group widens (`ARTIFACT_SOURCES`), over
    HTTPS alone, so a page may load a library, a style sheet, or a font from
    them and nothing else that a card may not.

    It also adds `'wasm-unsafe-eval'` to `script-src` (`ARTIFACT_KEYWORDS`),
    so a page compiled to WebAssembly, such as a Blood scene, runs. Inline
    script already runs there, the frame is an opaque origin with no network,
    and compiling bytes the page itself carries, or was written with, reaches
    nothing that script could not. JavaScript's `eval` stays refused, and the
    card's and the game's frames stay as they were.
    """
    hosts = catalog.data["artifact"]
    widened = []
    for directive in CARD_FRAME_POLICY:
        name = directive.split(" ", 1)[0]
        widened.append(" ".join([
            directive,
            *ARTIFACT_KEYWORDS.get(name, ()),
            *(f"https://{host}" for host in hosts.get(ARTIFACT_SOURCES.get(name, ""), [])),
        ]))
    return "; ".join((*widened, f"frame-ancestors {site or '*'}"))


def catalog_path() -> Path:
    """Where the catalog is: beside this module in the deployed image, `moody/ui.json` in the repository."""
    for candidate in (HERE / "ui.json", HERE.parent / "ui.json"):
        if candidate.is_file():
            return candidate
    return HERE / "ui.json"


@dataclass(frozen=True)
class UiCatalog:
    """The catalog of `moody/ui.json`: components, the shapes of their list items, adjustments, and limits."""

    data: dict[str, Any]

    @classmethod
    def read(cls, path: Path) -> UiCatalog:
        return cls(json.loads(path.read_text()))

    @property
    def components(self) -> dict[str, dict[str, Any]]:
        return self.data["components"]

    @property
    def shapes(self) -> dict[str, dict[str, Any]]:
        return self.data["shapes"]

    @property
    def limits(self) -> dict[str, int]:
        return self.data["limits"]

    @property
    def adjustments(self) -> dict[str, dict[str, Any]]:
        return self.data["adjustments"]

    def properties(self, component: str) -> dict[str, dict[str, Any]]:
        """Every property a component takes: its own, then the ones every component takes."""
        return {**self.components[component]["props"], **self.data["common"]}

    def values(self, spec: dict[str, Any]) -> list[Any]:
        """What an enumerated property may be: its own list, or the catalog's list or table it names."""
        values = spec["values"]
        return list(self.data[values]) if isinstance(values, str) else values

    def kind_of(self, name: str) -> str:
        """What a file is to a card, by its name's ending: one of `media_kinds`, and `file` for anything else."""
        ending = PurePosixPath(name).suffix.lower()
        return next(
            (
                kind
                for kind, endings in self.data["media_kinds"].items()
                if ending in endings
            ),
            "file",
        )

    def signature(self, properties: dict[str, dict[str, Any]]) -> str:
        """Properties as one line: `*` after a required one, `~` after one that can follow an input, `=` a default."""
        return ", ".join(
            name
            + ("*" if spec.get("required") else "")
            + ("~" if spec.get("bind") else "")
            + (
                f"={json.dumps(spec['default'])}"
                if "default" in spec and not spec.get("required")
                else ""
            )
            for name, spec in properties.items()
        )

    @property
    def offered(self) -> dict[str, dict[str, Any]]:
        """The components the agent is offered.

        A `retired` one is in no reference the agent reads. The page still
        draws it and a card that names it is still checked and shown, so the
        cards of a stored conversation replay as they were.
        """
        return {name: entry for name, entry in self.components.items() if not entry.get("retired")}

    def offered_shapes(self) -> dict[str, dict[str, Any]]:
        """The shapes of list items that an offered component takes, or that such a shape itself takes."""
        named: list[str] = []
        waiting = [spec for entry in self.offered.values() for spec in entry["props"].values()]
        while waiting:
            of = waiting.pop().get("of")
            if isinstance(of, str) and of in self.shapes and of not in named:
                named.append(of)
                waiting.extend(self.shapes[of]["props"].values())
        return {name: shape for name, shape in self.shapes.items() if name in named}

    def reference(self, brief: bool = False) -> str:
        """The offered part of the catalog written out: a line per component, then the vocabulary they share.

        The tool's definition carries the `brief` one, each component's
        signature with its `brief` words where it has them, and the `cards`
        skill's `references/components.md` holds the whole one.
        """
        lines = [
            'A card is one component: {"type": name, ...properties}, with others in `children`. An input has an `id`, '
            'and the card\'s answer is {id: value}. Marks: * required, ~ also takes "$id" to follow that input live, '
            "= the default. A text shows an input's value as {id}. Every component also takes `when`: "
            + self.data["common"]["when"]["doc"],
        ]
        for group in dict.fromkeys(
            entry["group"] for entry in self.offered.values()
        ):
            lines.append(f"{group.capitalize()}:")
            for name, entry in self.offered.items():
                if entry["group"] == group:
                    answer = f" Answer: {entry['input']}." if "input" in entry else ""
                    lines.append(
                        f"- {name}({self.signature(entry['props'])}): {entry.get('brief', entry['doc']) if brief else entry['doc']}{answer}"
                    )
        lines.append("List items:")
        for name, shape in self.offered_shapes().items():
            words = shape.get("brief", shape["doc"]) if brief else shape["doc"]
            lines.append(f"- {name} {{{self.signature(shape['props'])}}}: {words}")
        ranges = ", ".join(
            f"{name} {spec['min']}..{spec['max']}"
            for name, spec in self.adjustments.items()
        )
        lines.append(f'`adjust` is {{name: number | "$id"}} over: {ranges}.')
        for enumeration in ("finishes", "blends"):
            lines.append(f"{enumeration}: {', '.join(self.data[enumeration])}.")
        return "\n".join(lines)


@cache
def catalog() -> UiCatalog:
    """The catalog, read once per process."""
    return UiCatalog.read(catalog_path())


class Invalid(Exception):
    """A card the catalog does not allow: every problem found, each a sentence the model can act on."""

    def __init__(self, problems: list[str], more: int = 0) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems
        self.more = more

    @property
    def message(self) -> str:
        """The refusal as the model reads it."""
        rest = f"\n- and {self.more} more of the same kind." if self.more else ""
        return (
            "The card was not shown. Fix this and call show_ui again:\n"
            + "\n".join(f"- {one}" for one in self.problems)
            + rest
        )


def article(noun: str) -> str:
    """A noun with its indefinite article."""
    return f"{'an' if noun[0] in 'aeiou' else 'a'} {noun}"


def alternatives(names: list[str]) -> str:
    """Names as one choice among them: "a or b", "a, b, or c"."""
    return " or ".join(names) if len(names) < 3 else f"{', '.join(names[:-1])}, or {names[-1]}"


def nearest(name: Any, known: list[str]) -> str:
    """A hint for a name that is not one of the known ones: the closest of them, where one is close."""
    close = difflib.get_close_matches(str(name), known, n=1, cutoff=0.6)
    return f' Did you mean "{close[0]}"?' if close else ""


def stored_kind(catalog: UiCatalog, item: dict[str, Any]) -> str:
    """What a library entry's file is to a card: what its name's ending says, else what the library holds it as."""
    named = catalog.kind_of(item.get("name", ""))
    return named if named != "file" else item.get("kind", "file")


def key(value: Any) -> str:
    """A value as it compares to another: by its JSON, so 1, true, and "1" stay three values."""
    return json.dumps(value, sort_keys=True)


class Check:
    """One walk of a card's tree against the catalog, collecting what is wrong with it (`problems`).

    `media` is the card's files by name, each with its kind; `inputs` ends as
    the component of each id.
    """

    def __init__(self, catalog: UiCatalog, media: dict[str, str]) -> None:
        self.catalog = catalog
        self.media = media
        self.problems: list[str] = []
        self.inputs: dict[str, str] = {}
        # Each input as the card wrote it, by its id
        self.written: dict[str, dict[str, Any]] = {}
        # Where each id was defined, to name it when another component takes the same one
        self.defined: dict[str, str] = {}
        # What follows an input, to resolve once every id is known: where, and the id
        self.follows: list[tuple[str, str]] = []
        self.nodes = 0

    def problem(self, text: str) -> None:
        self.problems.append(text)

    def wrong(self, where: str, expected: str, value: Any) -> None:
        """A value of the wrong type."""
        shown = json.dumps(value)
        self.problem(
            f"{where} should be {expected}; it is {shown if len(shown) <= 60 else shown[:57] + '...'}."
        )

    def unknown(self, where: str, name: str, known: list[str]) -> None:
        """A property the component or item does not take."""
        self.problem(
            f'{where} has no property "{name}".{nearest(name, known)} It takes: {", ".join(known)}.'
        )

    # The tree

    def node(self, value: Any, where: str, depth: int, parent: str | None) -> None:
        """Check one component and everything under it."""
        components = self.catalog.components
        if not isinstance(value, dict) or not isinstance(value.get("type"), str):
            self.problem(
                f'{where} should be a component: an object with a "type", such as {{"type": "text", "text": "..."}}.'
            )
            return
        name = value["type"]
        if name not in components:
            self.problem(
                f'{where}: there is no component "{name}".{nearest(name, list(components))} The components are: {", ".join(components)}.'
            )
            # Its id still counts as one, so that what follows it is not reported as a second problem of the same mistake
            self.define(value, f"{where} ({name})", name)
            return
        here = f"{where} ({name})"
        self.nodes += 1
        if depth > self.catalog.limits["depth"]:
            self.problem(
                f"{here} is nested deeper than {self.catalog.limits['depth']} levels; flatten the layout."
            )
            return
        entry = components[name]
        if "inside" in entry and parent not in entry["inside"]:
            self.problem(
                f"{here} belongs directly inside {' or '.join(entry['inside'])}."
            )
        properties = self.catalog.properties(name)
        self.define(value, here, name)
        for given in value:
            if given != "type" and given not in properties:
                self.unknown(here, given, list(properties))
        for prop, spec in properties.items():
            if prop not in value:
                if spec.get("required"):
                    self.problem(
                        f'{here} is missing "{prop}"'
                        + (f": {spec['doc']}" if "doc" in spec else ".")
                    )
            elif spec["kind"] == "nodes":
                self.children(spec, value[prop], f"{where}.{prop}", depth, name)
            else:
                self.prop(spec, value[prop], f"{here}.{prop}")
        either = entry.get("exactly_one", [])
        given = [prop for prop in either if prop in value]
        if either and len(given) != 1:
            self.problem(
                f"{here} takes exactly one of {' and '.join(either)}; it has {'both' if given else 'neither'}."
            )
        some = entry.get("at_least_one", [])
        if some and not any(prop in value for prop in some):
            self.problem(f"{here} needs at least one of {alternatives(some)}.")
        self.consistent(properties, value, here)

    def define(self, value: dict[str, Any], here: str, component: str) -> None:
        """Note a component's id as an input's, refusing one another component took."""
        given = value.get("id")
        if not isinstance(given, str) or not ID.fullmatch(given):
            return
        if given in self.defined:
            self.problem(
                f'{here}: the id "{given}" is already taken by {self.defined[given]}; every input needs its own.'
            )
        else:
            self.defined[given] = here
            self.inputs[given] = component
            self.written[given] = value

    def children(
        self, spec: dict[str, Any], value: Any, where: str, depth: int, parent: str
    ) -> None:
        """Check a component's children, which may be limited to some components (`only`)."""
        if not isinstance(value, list) or not value:
            self.wrong(where, "a list of at least one component", value)
            return
        for index, child in enumerate(value):
            only = spec.get("only")
            if (
                only
                and isinstance(child, dict)
                and child.get("type") in self.catalog.components
                and child["type"] not in only
            ):
                self.problem(
                    f"{where}[{index}] ({child['type']}): a {parent} holds only {' or '.join(only)} components; put this inside one."
                )
            else:
                self.node(child, f"{where}[{index}]", depth + 1, parent)

    # A property, by its kind

    def prop(self, spec: dict[str, Any], value: Any, where: str) -> None:
        """Check one property's value against its definition."""
        if (
            spec.get("bind")
            and isinstance(value, str)
            and (bound := BINDING.fullmatch(value))
        ):
            self.follows.append((where, bound[1]))
            return
        getattr(self, f"kind_{spec['kind']}")(spec, value, where)

    def bindable(self, spec: dict[str, Any], expected: str) -> str:
        """What a property expects, said with the binding it also takes."""
        return (
            f'{expected}, or "$id" to follow an input' if spec.get("bind") else expected
        )

    def kind_string(self, spec: dict[str, Any], value: Any, where: str) -> None:
        limit = spec.get("max_chars", self.catalog.limits["text_chars"])
        if not isinstance(value, str):
            self.wrong(where, self.bindable(spec, "a string"), value)
        elif len(value) > limit:
            self.problem(f"{where} is {len(value)} characters; keep it under {limit}.")

    def kind_text(self, spec: dict[str, Any], value: Any, where: str) -> None:
        self.kind_string(spec, value, where)
        if isinstance(value, str):
            self.follows.extend((where, name) for name in PLACEHOLDER.findall(value))

    def kind_number(self, spec: dict[str, Any], value: Any, where: str) -> None:
        whole = spec["kind"] == "integer"
        if isinstance(value, bool) or not isinstance(
            value, int if whole else (int, float)
        ):
            self.wrong(
                where,
                self.bindable(spec, "a whole number" if whole else "a number"),
                value,
            )
        elif ("min" in spec and value < spec["min"]) or (
            "max" in spec and value > spec["max"]
        ):
            self.problem(
                f"{where} should be from {spec.get('min', 'any')} to {spec.get('max', 'any')}; it is {value}."
            )

    kind_integer = kind_number

    def kind_boolean(self, spec: dict[str, Any], value: Any, where: str) -> None:
        if not isinstance(value, bool):
            self.wrong(where, self.bindable(spec, "true or false"), value)

    def kind_enum(self, spec: dict[str, Any], value: Any, where: str) -> None:
        values = self.catalog.values(spec)
        if value not in values:
            self.problem(
                f"{where} should be one of {', '.join(values)}; it is {json.dumps(value)}.{nearest(value, values)}"
            )

    def kind_id(self, spec: dict[str, Any], value: Any, where: str) -> None:
        if not isinstance(value, str) or not ID.fullmatch(value):
            self.wrong(
                where,
                "a short id of lowercase letters, digits, and _ that starts with a letter, like warmth",
                value,
            )

    def kind_media(self, spec: dict[str, Any], value: Any, where: str) -> None:
        kinds = spec["kinds"]
        wanted = " or ".join(
            article(kind) if index == 0 else kind for index, kind in enumerate(kinds)
        )
        if not isinstance(value, str):
            self.wrong(where, f"the name of {wanted} in the card's media", value)
        elif value not in self.media:
            carried = (
                f"Its media are: {', '.join(self.media)}."
                if self.media
                else "It carries none."
            )
            self.problem(
                f'{where} names the media "{value}", which this card does not carry.{nearest(value, list(self.media))} '
                f"{carried} Add the file to `media`, by a library tag or an engine's file."
            )
        elif self.media[value] not in kinds:
            self.problem(
                f'{where} needs {wanted}, but the media "{value}" is {article(self.media[value])}.'
            )

    def kind_scene(self, spec: dict[str, Any], value: Any, where: str) -> None:
        """Check a scene's short name, written as its look's tag holds it (`looks.scene_name`)."""
        try:
            name = looks.scene_name(value if isinstance(value, str) else "?")
        except looks.NotFixed as why:
            self.problem(f"{where}: {why}")
            return
        if name != value:
            self.problem(f"{where} is written {json.dumps(name)}, not {json.dumps(value)}.")

    def kind_color(self, spec: dict[str, Any], value: Any, where: str) -> None:
        if not isinstance(value, str) or not COLOR.fullmatch(value):
            self.wrong(where, self.bindable(spec, "a color as #rrggbb"), value)

    def kind_icon(self, spec: dict[str, Any], value: Any, where: str) -> None:
        """Check a pixel icon: a square of rows of `0` and `1`, of a side within the catalog's limits."""
        low, high = self.catalog.limits["icon_min"], self.catalog.limits["icon_max"]
        asked = f'a pixel icon: {low} to {high} rows of as many characters, each 0 or 1, such as ["00111100", "01000010", ...]'
        if not isinstance(value, list) or not all(
            isinstance(row, str) for row in value
        ):
            self.wrong(where, asked, value)
            return
        side = len(value)
        uneven = next(
            (index for index, row in enumerate(value) if len(row) != side), None
        )
        marked = next(
            (index for index, row in enumerate(value) if set(row) - {"0", "1"}), None
        )
        if not low <= side <= high:
            self.problem(f"{where} should be {asked}; it has {side} rows.")
        elif uneven is not None:
            self.problem(
                f"{where} should be a square: {side} rows of {side} characters each; row {uneven + 1} has {len(value[uneven])}."
            )
        elif marked is not None:
            self.problem(
                f"{where} should hold only 0 and 1; row {marked + 1} is {json.dumps(value[marked])}."
            )
        elif not any("1" in row for row in value):
            self.problem(f"{where} has no cell filled: draw the icon with 1s.")

    def kind_value(self, spec: dict[str, Any], value: Any, where: str) -> None:
        if not isinstance(value, SCALARS):
            self.wrong(where, "a string, a number, or true or false", value)
        elif isinstance(value, str) and len(value) > VALUE_CHARS:
            self.problem(
                f"{where} is {len(value)} characters; keep a value under {VALUE_CHARS}."
            )

    def kind_any(self, spec: dict[str, Any], value: Any, where: str) -> None:
        """A value whose shape depends on another property, which `consistent` checks."""

    def kind_list(self, spec: dict[str, Any], value: Any, where: str) -> None:
        if not isinstance(value, list):
            self.wrong(where, "a list", value)
            return
        least, most = (
            spec.get("min_items", 1 if spec.get("required") else 0),
            spec.get("max_items", self.catalog.limits["list_items"]),
        )
        if not least <= len(value) <= most:
            self.problem(
                f"{where} should have from {least} to {most} items; it has {len(value)}."
            )
            return
        of = spec["of"]
        for index, item in enumerate(value):
            if isinstance(of, str):
                self.shape(of, item, f"{where}[{index}]")
            else:
                self.prop(of, item, f"{where}[{index}]")

    def kind_styles(self, spec: dict[str, Any], value: Any, where: str) -> None:
        """Check a list of video styles: ids of Moody's catalog as `styles.by_id` reads it, each once, all of one set.

        The catalog is the one `video_styles` looks up, so an id the agent
        was given passes and nothing else does. Every id the catalog lacks is
        named in one problem, with the id of a style whose name was given in
        its place, and the right spelling of one written in other letters. An
        offer of art styles and drawn ones together is one problem that says
        which ids are which.
        """
        least, most = (
            spec.get("min_items", 1),
            spec.get("max_items", self.catalog.limits["list_items"]),
        )
        if not isinstance(value, list) or not all(isinstance(one, str) for one in value):
            self.wrong(where, 'a list of video style ids from video_styles, such as ["mf-hyperreal", "mf-3d"]', value)
            return
        if not least <= len(value) <= most:
            self.problem(f"{where} should have from {least} to {most} styles; it has {len(value)}.")
            return
        found = {one: styles.by_id(one) for one in value}
        unknown = [one for one, style in found.items() if style is None or style["id"] != one]
        if not unknown:
            self.distinct(value, where, "style ids")
            if spec.get("set") != "art":
                self.one_set(found, where)
                return
            drawn = [one for one, style in found.items() if not styles.is_art(style)]
            if drawn:
                self.problem(f"{where} takes art styles alone; these are drawn styles: {', '.join(drawn)}.")
            return
        named = {style["name"].lower(): style["id"] for style in styles.styles()}
        hints = []
        for one in unknown:
            style = found[one]
            if style is not None:
                hints.append(f' Write "{one}" as {style["id"]}.')
            elif one.strip().lower() in named:
                hints.append(f' "{one}" is the name of {named[one.strip().lower()]}.')
        self.problem(
            f"{where} names {'a style' if len(unknown) == 1 else 'styles'} the style library does not have: "
            f"{', '.join(json.dumps(one) for one in unknown)}.{''.join(hints)} Give the ids video_styles answers with."
        )

    def one_set(self, offered: dict[str, Any], where: str) -> None:
        """Note an offer of styles, by id, that mixes art styles with drawn ones, naming the ids of each set."""
        art = [one for one, style in offered.items() if styles.is_art(style)]
        drawn = [one for one in offered if one not in art]
        if art and drawn:
            self.problem(
                f"{where} mixes the two sets of styles, and a card offers one. Art styles, how a generated video looks: "
                f"{', '.join(art)}. Drawn styles, each a kind of film made by its own skill: {', '.join(drawn)}. Give the "
                "art styles for a filmed or animated video, or the drawn styles for one drawn in code."
            )

    def kind_looks(self, spec: dict[str, Any], value: Any, where: str) -> None:
        """Check a list of looks of one aspect: ids of the look library's frames, or of their kinds, each once.

        Every id the library lacks for that aspect is named in one problem, and
        one of the other aspect says which list it belongs in.
        """
        aspect = spec["aspect"]
        most = spec.get("max_items", self.catalog.limits["list_items"])
        example = "lt-golden-hour" if aspect == looks.LIGHT else "cl-teal-orange"
        if not isinstance(value, list) or not all(isinstance(one, str) for one in value):
            self.wrong(where, f'a list of look ids, such as ["{example}"]', value)
            return
        if not 1 <= len(value) <= most:
            self.problem(f"{where} should have from 1 to {most} looks; it has {len(value)}.")
            return
        unknown = [one for one in value if not looks.offered([one], aspect, looks.SCENES[0])]
        if not unknown:
            self.distinct(value, where, "look ids")
            return
        hints = [
            f' "{one}" belongs under {prop}.'
            for one in unknown
            for prop, other in LOOK_LISTS
            if looks.offered([one], other, looks.SCENES[0])
        ]
        kinds = dict.fromkeys(frame.kind for frame in looks.frames() if frame.aspect == aspect)
        self.problem(
            f"{where} names {'a look' if len(unknown) == 1 else 'looks'} the look library does not have: "
            f"{', '.join(json.dumps(one) for one in unknown)}.{''.join(hints)} The ids here are: {', '.join(kinds)}."
        )

    def shape(self, name: str, value: Any, where: str) -> None:
        """Check one item of a list against its shape; a bare value stands for the shape's `short` property."""
        shape = self.catalog.shapes[name]
        properties = shape["props"]
        if not isinstance(value, dict):
            if "short" not in shape or isinstance(value, list):
                self.wrong(
                    where,
                    f"{article(name)}: an object with {', '.join(properties)}",
                    value,
                )
                return
            value = {shape["short"]: value}
        for given in value:
            if given not in properties:
                self.unknown(f"{where} ({name})", given, list(properties))
        for prop, spec in properties.items():
            if prop in value:
                self.prop(spec, value[prop], f"{where}.{prop}")
            elif spec.get("required"):
                self.problem(f'{where} ({name}) is missing "{prop}".')
        # What an item shows in one place, it shows one of
        either = shape.get("one_of", [])
        given = [prop for prop in either if prop in value]
        if len(given) > 1:
            self.problem(
                f"{where} ({name}) has {' and '.join(given)}, but {article(name)} shows one of {', '.join(either)}. Keep one."
            )

    def kind_when(self, spec: dict[str, Any], value: Any, where: str) -> None:
        if not isinstance(value, dict) or not value:
            self.wrong(where, 'a condition such as {"mode": "night"}', value)
            return
        for given, condition in value.items():
            self.follows.append((where, given))
            if isinstance(condition, dict):
                if len(condition) != 1 or next(iter(condition)) not in COMPARISONS:
                    self.wrong(
                        f"{where}.{given}",
                        f"a value, a list of values, or one of {', '.join(f'{{{c}: value}}' for c in COMPARISONS)}",
                        condition,
                    )
                elif not isinstance(next(iter(condition.values())), SCALARS):
                    self.wrong(
                        f"{where}.{given}",
                        "a comparison with a string, a number, or true or false",
                        condition,
                    )
            elif isinstance(condition, list):
                if not condition or not all(
                    isinstance(one, SCALARS) for one in condition
                ):
                    self.wrong(
                        f"{where}.{given}",
                        "a list of the values that show the component",
                        condition,
                    )
            elif not isinstance(condition, SCALARS):
                self.wrong(
                    f"{where}.{given}", "the value that shows the component", condition
                )

    def kind_adjust(self, spec: dict[str, Any], value: Any, where: str) -> None:
        adjustments = self.catalog.adjustments
        if not isinstance(value, dict):
            self.wrong(
                where, 'adjustments such as {"warmth": "$warmth", "grain": 20}', value
            )
            return
        for name, amount in value.items():
            if name not in adjustments:
                self.problem(
                    f'{where}: there is no adjustment "{name}".{nearest(name, list(adjustments))} The adjustments are: {", ".join(adjustments)}.'
                )
            elif isinstance(amount, str) and (bound := BINDING.fullmatch(amount)):
                self.follows.append((f"{where}.{name}", bound[1]))
            else:
                self.kind_number(
                    {"kind": "number", "bind": True, **adjustments[name]},
                    amount,
                    f"{where}.{name}",
                )

    # Rules that span properties, written against the properties so that they hold for any component that has them

    def consistent(
        self, properties: dict[str, dict[str, Any]], value: dict[str, Any], here: str
    ) -> None:
        """Check what a component's properties have to agree on."""

        def number(prop: str) -> float | None:
            given = value.get(prop, properties.get(prop, {}).get("default"))
            return (
                given
                if isinstance(given, (int, float)) and not isinstance(given, bool)
                else None
            )

        low, high, start, step = (
            number("min"),
            number("max"),
            number("value"),
            number("step"),
        )
        if low is not None and high is not None and low >= high:
            self.problem(f"{here}: min ({low}) should be below max ({high}).")
        elif (
            start is not None
            and "value" in value
            and (
                (low is not None and start < low) or (high is not None and start > high)
            )
        ):
            self.problem(
                f"{here}: value ({start}) should lie from min ({low}) to max ({high})."
            )
        if step is not None and step <= 0:
            self.problem(f"{here}: step should be above 0; it is {step}.")
        for prop, spec in properties.items():
            if value.get(prop) not in (None, False) and "with" in spec:
                self.alongside(prop, spec["with"], properties, value, here)
        allowed: list[Any] | None = None
        if isinstance(value.get("options"), list):
            options = [
                option.get("value") if isinstance(option, dict) else option
                for option in value["options"]
            ]
            allowed = [option for option in options if isinstance(option, SCALARS)]
            self.distinct(allowed, f"{here}.options", "option values")
        elif isinstance(value.get("rows"), list) and isinstance(
            value.get("columns"), list
        ):
            rows = [row for row in value["rows"] if isinstance(row, list)]
            for index, row in enumerate(rows):
                if len(row) != len(value["columns"]):
                    self.problem(
                        f"{here}.rows[{index}] has {len(row)} cells for {len(value['columns'])} columns."
                    )
            allowed = [row[0] for row in rows if row and isinstance(row[0], SCALARS)]
            if "id" in value:
                self.distinct(
                    allowed,
                    f"{here}.rows",
                    "first cells, which are what a picked row answers with",
                )
        if allowed is not None and "value" in value and "value" in properties:
            listed = properties["value"]["kind"] == "list"
            many = listed or value.get("many") is True or value.get("pick") == "many"
            chosen = value["value"]
            if many != isinstance(chosen, list):
                # A value that is always a list was already checked as one
                if not listed:
                    self.problem(
                        f"{here}.value should be {'a list of the values chosen at first' if many else 'one value, not a list'}."
                    )
            elif any(
                key(one) not in map(key, allowed)
                for one in (chosen if many else [chosen])
            ):
                self.problem(
                    f"{here}.value should be {'among' if many else 'one of'} its {'options' if 'options' in value else 'rows'}: {', '.join(map(key, allowed))}."
                )
        if isinstance(value.get("tabs"), list):
            shown = [tab for tab in value["tabs"] if isinstance(tab, dict)]
            self.distinct([tab["label"] for tab in shown if "label" in tab], f"{here}.tabs", "tab labels")
            held = [item for tab in shown if isinstance(tab.get("items"), list) for item in tab["items"]]
            self.distinct(
                [item["value"] for item in held if isinstance(item, dict) and "value" in item],
                f"{here}.tabs",
                "item values",
            )
        self.in_time(properties, value, here)
        tabs = (
            [
                child
                for child in value.get("children", [])
                if isinstance(child, dict) and child.get("type") == "tab"
            ]
            if isinstance(value.get("children"), list)
            else []
        )
        if tabs and "id" in value:
            self.distinct(
                [tab.get("value", tab.get("label")) for tab in tabs],
                f"{here}.children",
                "tab values",
            )

    def in_time(self, properties: dict[str, dict[str, Any]], value: dict[str, Any], here: str) -> None:
        """Check what a piece of music says of its time: `markers` inside its `length`, and `stems` that are its parts.

        The length is the agent's word, since a card is checked before any of
        its files is read, so a marker can be placed only where one is given.
        A stem is a part of the mix, so one that names the mix's own file, or
        the file of another, would sound twice over what it was made from.
        """
        if isinstance(value.get("markers"), list) and value["markers"] and "markers" in properties:
            length = value.get("length")
            times = [
                (index, marker["at"])
                for index, marker in enumerate(value["markers"])
                if isinstance(marker, dict) and isinstance(marker.get("at"), (int, float)) and not isinstance(marker["at"], bool)
            ]
            if length is None:
                self.problem(f'{here}: markers need "length", how long the mix is in seconds, to be placed on its waveform.')
            elif isinstance(length, (int, float)) and not isinstance(length, bool):
                for index, at in times:
                    if at >= length:
                        self.problem(
                            f"{here}.markers[{index}].at should be inside the piece, before its length of {length} seconds; it is {at}."
                        )
            self.distinct([at for _, at in times], f"{here}.markers", "marker times")
        if isinstance(value.get("stems"), list) and "stems" in properties:
            stems = [stem for stem in value["stems"] if isinstance(stem, dict)]
            sources = [stem["src"] for stem in stems if isinstance(stem.get("src"), str)]
            self.distinct([stem["name"] for stem in stems if isinstance(stem.get("name"), str)], f"{here}.stems", "stem names")
            self.distinct(sources, f"{here}.stems", "stem files")
            if value.get("src") in sources:
                self.problem(
                    f'{here}.stems names the mix itself, "{value["src"]}", as a part. Give each part\'s own file, or leave stems out.'
                )

    def alongside(
        self,
        prop: str,
        needs: dict[str, Any],
        properties: dict[str, dict[str, Any]],
        value: dict[str, Any],
        here: str,
    ) -> None:
        """Refuse a property given without the values of others it only works with (its `with`), each read with its default.

        An enumerated value that is none of its values was refused already,
        and the one mistake is not reported twice.
        """
        for other, wanted in needs.items():
            spec = properties.get(other, {})
            given = value.get(other, spec.get("default"))
            if spec.get("kind") == "enum" and given not in self.catalog.values(spec):
                continue
            if given != wanted:
                self.problem(
                    f"{here}.{prop} works only with {other} {json.dumps(wanted)}; add that, or leave {prop} out."
                )

    def distinct(self, values: list[Any], where: str, what: str) -> None:
        """Refuse values that repeat where each has to tell one choice from another."""
        keys = [key(value) for value in values]
        twice = next((value for value in values if keys.count(key(value)) > 1), None)
        if twice is not None:
            self.problem(
                f"{where}: {what} should each be different; {json.dumps(twice)} is there more than once."
            )

    # The whole card

    def single_choice(self) -> str | None:
        """Why the card cannot be instant, or `None` where its one input is a single choice."""
        # A retired component that was instant stays so, and only the offered ones are named
        allowed = [name for name, entry in self.catalog.components.items() if entry.get("instant")]
        kinds = alternatives(instant_inputs(self.catalog))
        if len(self.inputs) != 1:
            has = (
                f"{len(self.inputs)} inputs: {', '.join(self.inputs)}"
                if self.inputs
                else "none"
            )
            return (
                f"instant is for a card whose one input is a single choice ({kinds}); this card has {has}. "
                "Give submit instead, or ask for the one choice alone."
            )
        ((given, component),) = self.inputs.items()
        if component not in allowed:
            return (
                f'instant needs the card\'s one input to be a single choice ({kinds}); "{given}" is {article(component)}. '
                "Give submit instead."
            )
        if self.written[given].get("many") is True:
            return f'instant needs a single choice, but "{given}" takes many. Give submit instead, or leave many out.'
        return None

    def run(self, spec: Any) -> None:
        """Check a card's tree and what in it follows which input.

        Raises:
            Invalid: with every problem found, up to the catalog's `problems`.
        """
        limits = self.catalog.limits
        size = len(json.dumps(spec))
        if size > limits["spec_bytes"]:
            raise Invalid(
                [
                    f"components is {size} bytes, over the {limits['spec_bytes']} a card may be. Show less in one card: fewer options or rows, or two cards."
                ]
            )
        self.node(spec, "components", 1, None)
        if self.nodes > limits["nodes"]:
            self.problem(
                f"The card has {self.nodes} components, over the {limits['nodes']} one may have. Show less in one card."
            )
        for where, followed in self.follows:
            if followed not in self.inputs:
                known = (
                    f"The ids are: {', '.join(self.inputs)}."
                    if self.inputs
                    else "No component has an id yet."
                )
                self.problem(
                    f'{where} follows the input "{followed}", but no component has that id.{nearest(followed, list(self.inputs))} {known}'
                )
        if self.problems:
            shown = list(dict.fromkeys(self.problems))
            raise Invalid(
                shown[: limits["problems"]], max(0, len(shown) - limits["problems"])
            )


@dataclass(frozen=True)
class MediaRequest:
    """One file a card asks for: the name its components know it by, and where it comes from."""

    name: str
    # A library entry's tag, or an engine and a path in the project's folder on it
    tag: str | None = None
    engine_id: str | None = None
    path: str | None = None
    # Which of an entry's files, or what the engine's file is, where the name's ending does not say
    kind: str | None = None
    # One of an entry's files by its name in the entry (`logo-light.svg`), in place of its newest of a kind
    file: str | None = None


def media_requests(catalog: UiCatalog, items: Any) -> list[MediaRequest]:
    """What a card's `media` asks for, each file under the name its components use.

    A file is a library entry by its `tag`, one of its files by its `file`
    name where given, or an engine's file by `engine_id` and `path`. Its
    name is given, or is the entry's file's name or the engine's file's name
    without its ending, or the tag without its `@`.

    Raises:
        Invalid: for an item that is neither, more files than a card may carry, or two under one name.
    """
    limits = catalog.limits
    kinds = [*catalog.data["media_kinds"], "file"]
    if not isinstance(items, list):
        raise Invalid(
            [
                'media should be a list such as [{"tag": "@mara"}, {"engine_id": "...", "path": "previews/frame.png"}].'
            ]
        )
    if len(items) > limits["media"]:
        raise Invalid(
            [
                f"media has {len(items)} files, over the {limits['media']} a card may carry. Show the ones that matter."
            ]
        )
    problems: list[str] = []
    requests: list[MediaRequest] = []
    for index, item in enumerate(items):
        where = f"media[{index}]"
        if not isinstance(item, dict):
            problems.append(
                f'{where} should be an object: {{"tag": "@mara"}} for a library entry, or {{"engine_id": "...", "path": "..."}} for an engine\'s file.'
            )
            continue
        tag, engine_id, path, kind, file = (
            item.get(field) for field in ("tag", "engine_id", "path", "kind", "file")
        )
        from_library = isinstance(tag, str) and bool(tag.strip("@ "))
        from_engine = (
            isinstance(engine_id, str)
            and isinstance(path, str)
            and bool(engine_id)
            and bool(path)
        )
        if from_library == from_engine:
            problems.append(
                f'{where} should name one file: a library entry by "tag", or an engine\'s file by "engine_id" and "path".'
            )
            continue
        if file is not None and not (from_library and isinstance(file, str) and file.strip()):
            problems.append(f'{where}.file names one of a library entry\'s files by its name, beside its "tag".')
            continue
        stem = (PurePosixPath(file).stem if file else tag.strip("@ ")) if from_library else PurePosixPath(path).stem
        name = item.get(
            "name", re.sub(r"[^a-z0-9_-]+", "-", stem.lower()).strip("-")[:48]
        )
        if not isinstance(name, str) or not MEDIA_NAME.fullmatch(name):
            problems.append(
                f"{where}.name should be a short name of lowercase letters, digits, - and _, like hero; it is {json.dumps(name)}."
            )
        elif any(name == other.name for other in requests):
            problems.append(
                f'{where}: the name "{name}" is already another file\'s; give this one a "name" of its own.'
            )
        elif kind is not None and kind not in kinds:
            problems.append(
                f"{where}.kind should be one of {', '.join(kinds)}; it is {json.dumps(kind)}."
            )
        else:
            requests.append(
                MediaRequest(
                    name,
                    tag if from_library else None,
                    engine_id if from_engine else None,
                    path if from_engine else None,
                    kind,
                    file,
                )
            )
    if problems:
        raise Invalid(
            problems[: limits["problems"]], max(0, len(problems) - limits["problems"])
        )
    return requests


def nodes_of(spec: Any) -> Iterator[dict[str, Any]]:
    """Every component of a card's tree, the root first, as the card wrote it."""
    if isinstance(spec, dict):
        yield spec
        children = spec.get("children")
        for child in children if isinstance(children, list) else []:
            yield from nodes_of(child)


def arranged(spec: dict[str, Any]) -> dict[str, Any]:
    """A checked card's tree with each picker's offer in the order and form it is shown.

    A style picker's styles are put in their order (`styles.offered`). A look
    picker's are too, behind its recommendation, which stays first since it is
    picked as the card opens; a kind of light or color becomes its frame of the
    card's scene; and `names` is added, the name of every id offered. The tree
    it was given, which is the call as the agent wrote it, is left as it was.
    """
    if spec.get("type") == STYLE_PICKER:
        return {**spec, "styles": styles.offered(spec["styles"])}
    if spec.get("type") == LOOK_PICKER:
        return _arranged_look(spec)
    children = spec.get("children")
    return {**spec, "children": [arranged(child) for child in children]} if isinstance(children, list) else spec


def _arranged_look(node: dict[str, Any]) -> dict[str, Any]:
    """A checked look picker as `arranged` describes it."""
    shown, names = dict(node), {}
    if "styles" in node:
        first = node["styles"][0]
        shown["styles"] = [first, *(one for one in styles.offered(node["styles"]) if one != first)][: styles.MOST]
        names.update({one: styles.by_id(one)["name"] for one in shown["styles"]})
    for prop, aspect in LOOK_LISTS:
        if prop in node:
            shown[prop] = looks.offered(node[prop], aspect, node.get("scene", "place"))
            names.update({one: looks.frame(one).name for one in shown[prop]})
    return {**shown, "names": names}


def may_hold_look(value: Any) -> bool:
    """Whether a locked card's values have the shape a look picker's answer has, which is asked before its card is read."""
    return isinstance(value, dict) and any(isinstance(one, dict) and one.keys() & LOOK_PARTS for one in value.values())


def look_answer(data: dict[str, Any], value: Any) -> dict[str, Any] | None:
    """What a locked card's look picker (`LOOK_PICKER`) answered, checked, or nothing for a card without one.

    The answer is `{style, light, color, own}`, each only where there is one,
    and `for`, the card's own, where it is the look of one scene and not of the film.
    `style`, `light`, and `color` are `{id, name}` with an id the libraries have,
    any of them rather than only the ones offered, and the library's own name;
    `own` is `{line}`, a style in the person's words, which takes the place of
    `style`. Only what the card asked is read, anything else is left out, and an
    answer with nothing left is nothing.
    """
    if data.get("kind") != KINDS[0] or not may_hold_look(value):
        return None
    for node in nodes_of(data.get("spec")):
        given = value.get(node.get("id")) if node.get("type") == LOOK_PICKER else None
        if not isinstance(given, dict):
            continue
        answer: dict[str, Any] = {}
        if "styles" in node:
            own = given.get("own")
            if node.get("own", True) is True and isinstance(own, dict) and isinstance(own.get("line"), str):
                answer["own"] = {"line": " ".join(own["line"].split())[:OWN_LINE]}
            elif (style := styles.by_id(_picked(given, "style"))) is not None and style["id"] == _picked(given, "style"):
                answer["style"] = {"id": style["id"], "name": style["name"]}
        for prop, aspect in LOOK_LISTS:
            frame = looks.frame(_picked(given, aspect))
            if prop in node and frame is not None and frame.aspect == aspect:
                answer[aspect] = {"id": frame.id, "name": frame.name}
        if answer:
            scene = node.get("for", looks.FILM)
            return {**answer, "for": scene} if scene != looks.FILM else answer
    return None


def _picked(answer: dict[str, Any], part: str) -> str:
    """The id a look picker's answer holds for one part, or an empty string, which no library has."""
    one = answer.get(part)
    given = one.get("id") if isinstance(one, dict) else None
    return given if isinstance(given, str) else ""


def style_answer(data: dict[str, Any], value: Any) -> dict[str, Any] | None:
    """What a locked card's style picker or look picker answered of a style, or nothing for a card without one.

    The answer is `{id, name}` for a style of the library, which may be any
    of it (the person can browse past the styles the card offered), or
    `{own: true, line}` for a style of their own. A style picker's id is as the
    page sent it, so whatever acts on it looks it up first (`styles.by_id`); an
    answer of any other shape is nothing here and reaches the agent as values
    alone. A look picker for one scene answers none: its style is that scene's
    and never becomes the project's.
    """
    if data.get("kind") != KINDS[0] or not isinstance(value, dict):
        return None
    for node in nodes_of(data.get("spec")):
        answer = value.get(node.get("id")) if node.get("type") == STYLE_PICKER else None
        if isinstance(answer, dict) and (isinstance(answer.get("id"), str) or answer.get("own") is True):
            return answer
    look = look_answer(data, value) or {}
    if "for" in look:
        return None
    if "own" in look:
        return {"own": True, **look["own"]}
    return look.get("style")


def sendable_as_shown(catalog: UiCatalog, data: dict[str, Any]) -> bool:
    """Whether pressing a card's lock-in button before anything is touched sends an answer the page accepts.

    Only a `components` card with a lock-in button has such a press: an
    `instant` card has no button, a card without `submit` sends nothing, and
    an `html` card's answer is whatever its own script last set, which is
    nothing until the person acts. The page holds the button while a
    required input is empty (`missing` in `moody/web/src/studio/ui/answer.ts`),
    required by the node's own `required` or else the catalog's default for
    it, so every required input in the tree has to start with a value that is
    not empty. A card that asks a look (`STYLE_PICKER`, `LOOK_PICKER`) is never
    sendable so: how a video looks is the person's to choose, never a countdown's.
    Conditions (`when`) are not followed: an input a condition
    hides counts as if shown, which can only withhold a card that would have
    been sendable, never pass one that would not. An input the catalog marks
    `starts_picked` opens with a choice made, so it is never empty.
    """
    if data.get("kind") != KINDS[0] or not data.get("submit") or data.get("instant"):
        return False
    if any(node.get("type") in (STYLE_PICKER, LOOK_PICKER) for node in nodes_of(data.get("spec"))):
        return False
    components = catalog.components

    def ready(node: Any) -> bool:
        if isinstance(node, list):
            return all(ready(child) for child in node)
        if not isinstance(node, dict) or node.get("type") not in components:
            return True
        props = components[node["type"]]["props"]
        required = node.get("required", props.get("required", {}).get("default", False))
        entry = components[node["type"]]
        asks = entry.get("input") and required is True and not entry.get("starts_picked")
        if asks and node.get("value") in (None, "", []):
            return False
        return all(ready(value) for key, value in node.items() if key != "type" and props.get(key, {}).get("kind") == "nodes")

    return ready(data.get("spec"))


# What a components card with a lock-in button and no input is told: it would send nothing, so it shows without one
NOTHING_TO_DECIDE = (
    "submit is set, but the card has no input, so locking it in would send nothing. A card that only shows something "
    "(a delivery, results to look at or play) leaves submit and waits out; the next steps go after your message, "
    "as ask_user."
)


def card(
    catalog: UiCatalog,
    ui_id: str,
    title: Any,
    components: Any,
    html: Any,
    submit: Any,
    waits: Any,
    height: Any,
    media: dict[str, str],
    instant: Any = False,
    approves: list[str] | None = None,
) -> tuple[dict[str, Any], dict[str, str]]:
    """A card's `ui` event without its files, and its inputs by id, once it is known to render.

    `media` is the card's files by name, each with its kind. The event
    carries `spec` for a `components` card and `html` (with `height`, the
    frame's first height in pixels) for an `html` one, `instant` for a
    card that locks on its one choice, and `approves` for one whose lock-in
    approves library entries: their tags, as the library has them, which the
    server reads once the card is locked in and the page does not.

    Raises:
        Invalid: for a card that is not exactly one of the two kinds, one the catalog does not
            allow, one over a limit, one that waits for an answer it gives no way to send, a
            components card with a lock-in button and no input to send, an instant card that is
            anything but one single choice, or a list to approve on a card whose answer cannot say so.
    """
    limits = catalog.limits
    problems: list[str] = []
    if not isinstance(title, str) or not title.strip():
        problems.append("title should say what the card is, in a few words.")
    elif len(title) > limits["title_chars"]:
        problems.append(
            f"title is {len(title)} characters; keep it under {limits['title_chars']}."
        )
    if submit is not None and (
        not isinstance(submit, str)
        or not submit.strip()
        or len(submit) > limits["submit_chars"]
    ):
        problems.append(
            f"submit should be the lock-in button's label, up to {limits['submit_chars']} characters, such as Lock in this look."
        )
    if not isinstance(instant, bool):
        problems.append("instant should be true or false.")
    elif instant and submit is not None:
        problems.append(
            "instant is true and there is a submit label, but an instant card has no lock-in button: the choice itself "
            "locks it. Give one of the two."
        )
    elif instant and html is not None:
        problems.append(
            "instant is for a components card whose one input is a single choice. An html card locks on a gesture of "
            "its own by calling moody.submit(value), under a submit label."
        )
    if waits and submit is None and instant is not True:
        problems.append(
            "waits is true but there is no submit label, so the person could never lock the card in. Give submit (or "
            "instant, for a card of one choice), or leave waits out."
        )
    if approves and (html is not None or (submit is None and instant is not True)):
        problems.append(
            "approves is for a components card the person locks in: give it a submit label and a text field for what to "
            "change, or leave approves out."
        )
    if (components is None) == (html is None):
        problems.append(
            "Give exactly one of components (a tree from the catalog) and html (a document of your own)."
        )
    if problems:
        raise Invalid(problems)
    data: dict[str, Any] = {
        "ui_id": ui_id,
        "title": title.strip(),
        "kind": KINDS[0] if html is None else KINDS[1],
        "submit": submit.strip() if submit else None,
        "waits": bool(waits),
    }
    if html is None:
        check = Check(catalog, media)
        check.run(components)
        if submit is not None and not check.inputs:
            raise Invalid([NOTHING_TO_DECIDE])
        if instant:
            refused = check.single_choice()
            if refused is not None:
                raise Invalid([refused])
            data["instant"] = True
        if approves:
            data["approves"] = approves
        return {**data, "spec": arranged(components)}, check.inputs
    if not isinstance(html, str) or not html.strip():
        raise Invalid(
            [
                "html should be the card's document: markup with its style and script inline."
            ]
        )
    size = len(html.encode())
    if size > limits["html_bytes"]:
        raise Invalid(
            [
                f"html is {size} bytes, over the {limits['html_bytes']} a card's document may be. Make it lighter: generate "
                "what it draws in script rather than writing it out, and carry pictures and sound as `media`, not inline."
            ]
        )
    if submit is not None and not any(call in html for call in BRIDGE_CALLS):
        raise Invalid(
            [
                f"The card has a submit label, but its document never calls {' or '.join(BRIDGE_CALLS)}, so there would be "
                "nothing to send back. Call moody.setState(value) whenever the person changes something."
            ]
        )
    if height is not None and (
        isinstance(height, bool)
        or not isinstance(height, int)
        or not limits["height_min"] <= height <= limits["height_max"]
    ):
        raise Invalid(
            [
                f"height should be the frame's first height in pixels, from {limits['height_min']} to {limits['height_max']}."
            ]
        )
    return {**data, "html": html, "height": height or limits["height_default"]}, {}


DESCRIPTION = (
    "Answer with an interactive card: something the person sees, plays with, and locks in, where "
    "prose or a list of options would make them imagine it. Give `components`, a tree of the catalog's components "
    "(which covers most cards with no code), or `html`, a document of your own run in a sandboxed frame (for what the "
    "catalog cannot express). With `submit`, the card has a lock-in button of that label, and pressing it sends the "
    "card's values back to you as the person's next message; `waits: true` also ends your turn until they do. For "
    "one choice among a few, `instant: true` in place of `submit` makes the choice itself lock the card: one click "
    "and it is sent. To let the person choose how a generated video looks, show a `look_picker`: a style, a light, and a "
    "palette as pictures, with yours already picked; with only the tab in question, it also answers talk of light, color, "
    "or cinematography. For a video drawn in code, show a `style_picker` of drawn styles (video_styles ids): each plays "
    "its example, and the rest of the set is behind its tabs. On either they may bring their own style. For other "
    "options judged by eye, show a `pick` of picture tiles. Music you made is a `track`: its mix, its parts, and the files to take away. `approves` "
    "lists the library tags its lock-in approves, unless the person wrote a change in a text field. Starting values are your "
    "recommendation: a card with no `approves` whose lock-in would send as it stands locks in with them after a minute "
    "unless the person touches it, so start every input on the value you would choose. A card that shows a delivery (the finished work "
    "and what was made for it) has no input and no `submit`: it is to look at and play, never to ask what next."
)
HTML_REFERENCE = (
    "The card's document or a fragment, style and script inline, in a sandboxed frame with no network, storage, or "
    "page access. It has `window.moody`: state, locked, media.<name>, `await moody.load(name)`, "
    "`moody.setState(value)` on every change, and `moody.submit(value)` to lock in at once; values are JSON. Style it with --moody-bg, -surface, -line, -fg, -muted, "
    "-lime (theirs), -lavender (yours), -font, -mono. The `cards` skill's Custom HTML says the rest."
)


def instant_inputs(catalog: UiCatalog) -> list[str]:
    """The components that can be the one input of an instant card."""
    return [name for name, entry in catalog.offered.items() if entry.get("instant")]


def properties(catalog: UiCatalog) -> dict[str, Any]:
    """The properties of `show_ui`'s input, the catalog's reference among them."""
    limits = catalog.limits
    return {
        "title": {
            "type": "string",
            "description": "What the card is, in a few words; its heading.",
        },
        "components": {"type": "object", "description": catalog.reference(brief=True)},
        "html": {"type": "string", "description": HTML_REFERENCE},
        "submit": {
            "type": "string",
            "description": "The lock-in button's label, such as Lock in this look. Left out: the card sends nothing back, "
            "unless it is instant.",
        },
        "instant": {
            "type": "boolean",
            "description": "Lock the card as soon as the person chooses, with no lock-in button. Only for a components card "
            f"whose one input is a single choice ({alternatives(instant_inputs(catalog))}, not many). Leave submit out.",
        },
        "waits": {
            "type": "boolean",
            "description": "End your turn here until the person locks the card in. Needs submit or instant.",
        },
        "approves": {
            "type": "array",
            "items": {"type": "string"},
            "description": 'Like ["@style", "@mara"].',
        },
        "media": {
            "type": "array",
            "description": f"The files the card shows, up to {limits['media']}, which components name by `name` and an html "
            'card reads from `moody.media`: {"tag": "@mara"} for a library entry\'s picture (its `kind` picks another of its '
            'files, and `file` one by its name, like {"tag": "@brand", "file": "logo-light.svg"}), or {"engine_id": "...", '
            '"path": "previews/frame.png"} for a file an engine wrote in the project\'s folder. `name` is the tag without '
            "its @, or the file's name without its ending, unless given.",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "tag": {"type": "string"},
                    "engine_id": {"type": "string"},
                    "path": {"type": "string"},
                    "file": {"type": "string"},
                    "kind": {
                        "type": "string",
                        "enum": [*catalog.data["media_kinds"], "file"],
                    },
                },
            },
        },
        "height": {
            "type": "integer",
            "description": f"An html card's first height in pixels, {limits['height_min']} to {limits['height_max']}; it then follows the document.",
        },        "public": {
            "type": "boolean",
            "description": "True where the answer has something done in the person's name that others see (publishing, "
            "posting, sending, sharing): the card then waits for them and never locks in on its own.",
        },
    }
