# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Project styles: a style a project keeps as data in `motion/styles/NAME.json`, with an optional `NAME.py` beside it.

A project style is found where a scene's `"style"` names something that is
not a built-in (`styles.get_style` asks here), so every command, the render's
workers included, loads it the same way: the workers run in the project
folder with the parent's environment, and `styles_folder` is read from that
folder (`spec.project_root`). There is one folder, `motion/styles/` of the
project, beside the `motion/NAME` scene folders.

The JSON is a `core.Style` written as data (`FIELDS` lists its keys; a key
starting with `_` is a note and ignored, any other unknown key an error).
It starts from its `base` (a built-in or another project style: its kinds,
world, palette, fonts, settings, demo, and checks) or, without one, from
`PLAIN` (the shared kinds on a plain field, no grain, no boil, motion on
every frame), and changes what it names: the palette's roles merged over the
base's, the fonts by use, the grain, `twos`, `boil`, `drift`, the looks over
every element (`texture`, `ease`, `stagger`, `type_scale`; `looks`), a `background`
that replaces the base's world with a frame-sized field (`elements.field_of`),
and per-kind field defaults (`Style.defaults`) laid under each element of
that kind. A font may be a file in the workspace; it is confined and
registered (`core.register_font`), so its path is the role the kinds draw it
with.

The Python file is for what data cannot say. It is run as a module (its
name `motionkit_project.NAME`) and may expose `KINDS` (draw functions,
decorated with `elements.kind`, joining the style's kinds), `build_world`,
`overlay`, `problems`, `props`, `demo`, `skeleton`, and `draft`, each
replacing the base's; or `STYLE`, a whole `core.Style`, which then stands as
the base and the JSON applies over it. A file that fails to run, or a JSON
that does not read, raises `StyleError` with the whole traceback or the line
and column, since the agent reading it wrote the file and is debugging it.

Security: a style's Python file is code, run as the session's user by
every command that loads the style, so a project carrying one is not pure
data and one from elsewhere must be read before a motion command runs
there (the skill says so). It adds no principal: the session's user already
has a shell. It is run only where it really lies in the project's
`motion/styles/` folder: its canonical path, links followed, must have that
folder as its parent (`_own_file`), so a link there to a file elsewhere,
in the project or out of it, is refused rather than run; and its name is a
plain one (`NAME_PATTERN`). Listing styles (`summary_of`) reads the JSON
alone and runs no Python. Every path a style names (a font, a background
picture) passes `spec.confined` too, from the style's folder, and a
background is validated as the style loads (`BACKGROUND_KEYS`, a picture
checked to be one), so `check` never meets a traceback from it. A project
style never takes a built-in's name: a file named for one is refused with a
sentence rather than silently shadowing it, in either direction; and a
built-in never depends on the styles folder, even one that leads out of
the project.

A partial `grain` merges over the base's key by key, as the palette does;
`false`, or an `amount` of 0 that names no `specks`, is none.

Loaded styles are kept by the styles folder's listing and every file's
modification time, so a command that reads many scenes loads a style once
and an edit to any style file is seen on the next read.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import json
import re
import sys
import traceback
from pathlib import Path
from typing import Any

from . import core, elements, looks
from .core import Palette, Style
from .spec import SpecError, confined

STYLES_FOLDER = Path("motion") / "styles"
NAME_PATTERN = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}")
FIELDS = (
    "title",
    "summary",
    "base",
    "palette",
    "fonts",
    "grain",
    "twos",
    "boil",
    "drift",
    "background",
    "kinds",
    "texture",
    "ease",
    "stagger",
    "type_scale",
)
BACKGROUND_KEYS = (
    "color",
    "gradient",
    "angle",
    "picture",
    "fit",
    "tint",
    "tint_amount",
    "glow",
    "vignette",
)
HOOKS = ("build_world", "overlay", "problems", "props", "demo", "skeleton", "draft")
_loaded: dict[tuple, Style] = {}
_loading: list[str] = []


class StyleError(KeyError):
    """A project style that cannot be used, with the sentence (or the traceback) that says why."""

    def __str__(self) -> str:
        return str(self.args[0])


def shared_demo() -> tuple[dict, dict]:
    """A short scene of shared kinds only, with made-up timing: what `preview` draws for a style without a demo of its own, and what any style can draw."""
    from .timing import fake_timing

    timing = fake_timing(
        "Every team has a plan. Ours ships in three weeks, not three months. Here is how."
    )
    scene = {
        "beats": [
            {"at": "start", "title": "Hook"},
            {"at": {"word": "ours"}, "title": "Promise"},
            {"at": {"word": "here"}, "title": "Turn"},
        ],
        "elements": [
            {
                "id": "panel",
                "kind": "shape",
                "at": "start",
                "until": {"word": "ours"},
                "screen": [0.5, 0.5],
                "w": 820,
                "h": 560,
                "radius": 40,
                "fill": "sheet",
                "shadow": True,
                "arrive": "grow",
            },
            {
                "id": "plan",
                "kind": "text",
                "at": {"word": "plan"},
                "until": {"word": "ours"},
                "screen": [0.5, 0.46],
                "text": "Every team\nhas a plan",
                "size": 92,
                "align": "center",
                "color": "on-sheet",
                "font": "heavy",
                "arrive": "from-left",
            },
            {
                "id": "rule",
                "kind": "ink",
                "shape": "underline",
                "at": {"word": "plan", "off": 6},
                "until": {"word": "ours"},
                "screen": [0.5, 0.58],
                "w": 360,
                "wobble": 0,
                "weight": 10,
            },
            {
                "id": "weeks",
                "kind": "letters",
                "at": {"word": "three"},
                "until": {"word": "here"},
                "screen": [0.5, 0.42],
                "text": "3 WEEKS",
                "size": 130,
            },
            {
                "id": "not",
                "kind": "tag",
                "at": {"word": "not"},
                "until": {"word": "here"},
                "screen": [0.5, 0.58],
                "text": "NOT 3 MONTHS",
            },
            {
                "id": "dot",
                "kind": "shape",
                "shape": "circle",
                "at": {"word": "here"},
                "until": "end",
                "screen": [0.5, 0.42],
                "w": 260,
                "h": 260,
                "fill": "accent",
            },
            {
                "id": "how",
                "kind": "text",
                "at": {"word": "how"},
                "until": "end",
                "screen": [0.5, 0.6],
                "text": "Here is how",
                "size": 76,
                "upper": True,
                "tracking": 4,
                "plate": "sheet",
                "color": "on-sheet",
                "radius": 18,
                "arrive": "wipe",
            },
        ],
    }
    return scene, timing


PLAIN = Style(
    name="plain",
    title="Plain",
    summary="The shared kinds on a plain field: where a project style with no base starts.",
    palette=Palette(paper="#F4F1EA", ink="#1D1F24", accent="#E4572E", sheet="#FFFFFF"),
    demo=shared_demo,
    grain={"amount": 0.0, "specks": 0},
    twos=False,
    boil=(0.0, 0.0),
)


def styles_folder() -> Path:
    """The project's `motion/styles/` folder, canonical and inside the project folder."""
    return confined(STYLES_FOLDER)


def project_names() -> list[str]:
    """The names of the project's styles: every `NAME.json` or `NAME.py` in its styles folder with a plain name."""
    folder = styles_folder()
    if not folder.is_dir():
        return []
    return sorted(
        {
            p.stem
            for p in folder.iterdir()
            if p.suffix in (".json", ".py") and NAME_PATTERN.fullmatch(p.stem)
        }
    )


def has_style(name: str) -> bool:
    """Whether the project has a style file of this name."""
    folder = styles_folder()
    return any((folder / f"{name}{suffix}").exists() for suffix in (".json", ".py"))


def project_style(name: str, builtins: dict[str, Style]) -> Style | None:
    """The project style of a name, loaded once while its files are unchanged; nothing where the project has none.

    Raises `StyleError` for a built-in's name, a cycle of bases, a path
    that leads out of the project, or a file that does not load.
    """
    if not NAME_PATTERN.fullmatch(name):
        return None
    try:
        present = has_style(name)
    except SpecError as e:
        raise StyleError(e.problems[0]) from None
    if not present:
        return None
    if name in builtins:
        raise StyleError(
            f'{STYLES_FOLDER / name}.json: {name!r} is the name of a built-in style; a project style takes a name of its own (rename the file and the scenes\' "style")'
        )
    folder = styles_folder()
    key = (
        str(folder),
        name,
        tuple(
            sorted(
                (p.name, p.stat().st_mtime_ns) for p in folder.iterdir() if p.is_file()
            )
        ),
    )
    if key in _loaded:
        return _loaded[key]
    if name in _loading:
        raise StyleError(
            f"{STYLES_FOLDER / name}.json: its bases lead back to it ({' -> '.join([*_loading, name])})"
        )
    _loading.append(name)
    try:
        style = load_style(name, folder, builtins)
    except SpecError as e:
        raise StyleError(f"{STYLES_FOLDER / name}: {e}") from None
    finally:
        _loading.pop()
    _loaded[key] = style
    return style


def _own_file(folder: Path, file_name: str) -> Path:
    """A style file of the styles folder, canonical; `StyleError` where it is a link that resolves anywhere but that folder.

    `confined` alone keeps a path inside the project; a style's code must
    also really be in `motion/styles/`, so a link there to a file elsewhere
    in the project (an uploaded folder, a scene's) is refused rather than run.
    """
    path = confined(folder / file_name)
    if (folder / file_name).exists() and path.parent != folder:
        raise StyleError(
            f"{STYLES_FOLDER / file_name}: a link to {path}; a style's files are kept in {STYLES_FOLDER} itself, not linked from elsewhere"
        )
    return path


def summary_of(name: str) -> tuple[str, str, bool]:
    """A project style's title, summary, and whether it carries code, from its JSON alone: listing styles runs no style's Python.

    Raises `StyleError` where the JSON does not read.
    """
    folder = styles_folder()
    json_path = _own_file(folder, f"{name}.json")
    data = _read(json_path) if json_path.exists() else {}
    title = data.get("title") if isinstance(data.get("title"), str) else _title(name)
    summary = data.get("summary") if isinstance(data.get("summary"), str) else ""
    return title, summary, (folder / f"{name}.py").exists()


def _title(name: str) -> str:
    """The title a style without one is shown under: its name in words."""
    return name.replace("-", " ").replace("_", " ").title()


def _module(name: str, path: Path) -> Any:
    """Run a style's Python file as a module; `StyleError` with its whole traceback where it fails."""
    module_name = f"motionkit_project.{name}"
    found = importlib.util.spec_from_file_location(module_name, path)
    if found is None or found.loader is None:
        raise StyleError(f"{path}: not a Python file Python can load")
    module = importlib.util.module_from_spec(found)
    sys.modules[module_name] = module
    try:
        found.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise StyleError(
            f"{path} failed to load:\n{traceback.format_exc().rstrip()}"
        ) from None
    return module


def _read(path: Path) -> dict:
    """A style's JSON as a dict; `StyleError` with the line and column where it does not read."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise StyleError(
            f"{path}: line {e.lineno}, column {e.colno}: {e.msg}"
        ) from None
    if not isinstance(data, dict):
        raise StyleError(
            f'{path}: not an object; a style is {{"title": ..., "palette": {{...}}, ...}}'
        )
    return data


def load_style(name: str, folder: Path, builtins: dict[str, Style]) -> Style:
    """Build a project style from its files: the base, then the Python file's parts, then the JSON's fields."""
    from . import styles

    json_path = _own_file(folder, f"{name}.json")
    py_path = _own_file(folder, f"{name}.py")
    data = _read(json_path) if json_path.exists() else {}
    where = json_path if json_path.exists() else py_path
    unknown = [k for k in data if not k.startswith("_") and k not in FIELDS]
    if unknown:
        raise StyleError(
            f"{where}: unknown field {unknown[0]!r}; a style's fields are {', '.join(FIELDS)} (a key starting with _ is a note)"
        )
    module = _module(name, py_path) if py_path.exists() else None
    if module is not None and isinstance(getattr(module, "STYLE", None), Style):
        base = module.STYLE
    elif data.get("base"):
        try:
            base = styles.get_style(str(data["base"]))
        except KeyError as e:
            raise StyleError(f"{where}: base: {e.args[0]}") from None
    else:
        base = PLAIN
    problems: list[str] = []

    def field_(key: str, check: Any, default: Any) -> Any:
        """A JSON field read by `check`, which raises `ValueError` with a sentence; the default, and a problem, where it does not read."""
        if key not in data:
            return default
        try:
            return check(data[key])
        except (ValueError, TypeError) as e:
            problems.append(f"{key}: {e}")
            return default

    palette = completed(
        field_("palette", lambda v: base.palette.extend(**_roles(v)), base.palette)
    )
    fonts = field_("fonts", lambda v: {**base.fonts, **_fonts(v, folder)}, base.fonts)
    grain = field_("grain", lambda v: _merged_grain(v, base.grain), base.grain)
    twos = field_("twos", _bool, base.twos)
    boil = field_("boil", _boil, base.boil)
    drift = field_("drift", lambda v: _number(v, 0, 0.2), base.drift)
    texture = field_("texture", looks.texture_spec, base.texture)
    ease = field_("ease", _ease, base.ease)
    stagger = field_("stagger", lambda v: int(_number(v, 0, 60)), base.stagger)
    type_scale = field_("type_scale", lambda v: _number(v, 0.5, 2.5), base.type_scale)
    kinds = {**base.kinds}
    hooks: dict[str, Any] = {}
    if module is not None:
        extra = getattr(module, "KINDS", {})
        if not isinstance(extra, dict) or not all(
            callable(fn) for fn in extra.values()
        ):
            problems.append("KINDS: a dict of kind names to draw functions")
        else:
            kinds.update(extra)
        hooks = {
            h: getattr(module, h) for h in HOOKS if callable(getattr(module, h, None))
        }
    background = field_("background", lambda v: _background(v, palette, folder), None)
    if background is None and isinstance(base.build_world, _FieldWorld):
        background = base.build_world.repainted(palette)
    if background is not None:
        hooks.setdefault("build_world", background)
    title = field_("title", _text, _title(name))
    summary = field_("summary", _text, "")
    style = dataclasses.replace(
        base,
        name=name,
        title=title,
        summary=summary,
        palette=palette,
        fonts=fonts,
        grain=grain,
        twos=twos,
        boil=boil,
        drift=drift,
        texture=texture,
        ease=ease,
        stagger=stagger,
        type_scale=type_scale,
        kinds=kinds,
        **hooks,
    )
    style.defaults = field_(
        "kinds", lambda v: _defaults(v, style, base.defaults), dict(base.defaults)
    )
    if problems:
        raise StyleError(f"{where}:\n" + "\n".join(f"  {p}" for p in problems))
    return style


def completed(palette: Palette) -> Palette:
    """A palette with the roles the shared kinds read filled in where it lacks them: `sheet` from `paper`, and `on-sheet` as whichever of `ink` and `paper` reads better on the sheet."""
    roles: dict[str, Any] = {}
    sheet = palette.get("sheet", "paper")
    if "sheet" not in palette:
        roles["sheet"] = sheet
    if "on-sheet" not in palette:
        ink, paper = palette.get("ink"), palette.get("paper")
        roles["on-sheet"] = (
            ink if core.contrast(ink, sheet) >= core.contrast(paper, sheet) else paper
        )
    return palette.extend(**roles) if roles else palette


def _text(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{value!r} is not text")
    return value


def _ease(value: Any) -> str | None:
    if value is None:
        return None
    if value not in looks.EASE_NAMES:
        raise ValueError(
            f"{value!r} is not an easing; the easings are {', '.join(looks.EASE_NAMES)}"
        )
    return str(value)


def _bool(value: Any) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{value!r} is not true or false")
    return value


def _number(value: Any, low: float, high: float) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not low <= value <= high
    ):
        raise ValueError(f"{value!r} is not a number from {low:g} to {high:g}")
    return float(value)


def _roles(value: Any) -> dict[str, str]:
    """A palette's roles, each `#RRGGBB`."""
    if not isinstance(value, dict):
        raise ValueError('a palette is {"paper": "#F4F1EA", "ink": "#1D1F24", ...}')
    for role, color in value.items():
        try:
            core.hex_rgb(color if isinstance(color, str) else "")
        except ValueError:
            raise ValueError(
                f"{role}: {color!r} is not a color such as #F3EEE3"
            ) from None
    return dict(value)


def _fonts(value: Any, folder: Path) -> dict[str, str]:
    """Fonts by use: each a built-in role, or a font file confined to the workspace and registered under its path."""
    if not isinstance(value, dict):
        raise ValueError('fonts are {"title": "heavy", "body": "fonts/Inter.ttf", ...}')
    out = {}
    for use, font in value.items():
        if use not in core.FONT_USES:
            raise ValueError(
                f"{use!r} is not a use; the uses are {', '.join(core.FONT_USES)}"
            )
        if not isinstance(font, str):
            raise ValueError(f"{use}: {font!r} is not a font role or file")
        if font in core.FONT_FILES:
            out[use] = font
            continue
        if Path(font).suffix.lower() not in core.FONT_SUFFIXES:
            raise ValueError(
                f"{use}: {font!r} is neither a font role ({', '.join(core.FONT_FILES)}) nor a .ttf, .otf, or .ttc file"
            )
        path = confined(font, folder)
        if not path.is_file():
            raise ValueError(f"{use}: {path} not found")
        out[use] = core.register_font(path)
    return out


def _grain(value: Any) -> dict[str, Any]:
    """The grain settings; `false` is none."""
    if value is False:
        return {"amount": 0.0, "specks": 0}
    if not isinstance(value, dict):
        raise ValueError(
            'grain is false or {"amount": 0.035, "specks": 220, "dark": false, "seed": 7}'
        )
    out: dict[str, Any] = {}
    for key, low, high in (("amount", 0, 0.5), ("specks", 0, 5000), ("seed", 0, 2**31)):
        if key in value:
            out[key] = _number(value[key], low, high)
    if "dark" in value:
        out["dark"] = _bool(value["dark"])
    unknown = set(value) - {"amount", "specks", "seed", "dark"}
    if unknown:
        raise ValueError(
            f"unknown grain field {sorted(unknown)[0]!r}; they are amount, specks, dark, seed"
        )
    return out


def _merged_grain(value: Any, inherited: dict[str, Any]) -> dict[str, Any]:
    """The grain a style's `grain` field gives over its base's: merged key by key, as the palette is; `false`, or an `amount` of 0 that names no `specks`, is none."""
    own = _grain(value)
    if value is False or (own.get("amount") == 0 and "specks" not in own):
        return {**inherited, "amount": 0.0, "specks": 0}
    return {**inherited, **own}


def _boil(value: Any) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("boil is [px, degrees], such as [1.5, 0.4]")
    return _number(value[0], 0, 20), _number(value[1], 0, 10)


def _background(value: Any, palette: Palette, folder: Path) -> Any:
    """A `build_world` drawing a frame-sized field (`elements.field_of`); a picture's path is confined from the styles folder."""
    spec = {"color": value} if isinstance(value, str) else value
    if not isinstance(spec, dict):
        raise ValueError(
            'a background is a role, or {"color"|"gradient"|"picture": ..., ...}'
        )
    unknown = [k for k in spec if k not in BACKGROUND_KEYS]
    if unknown:
        raise ValueError(
            f"unknown background field {unknown[0]!r}; they are {', '.join(BACKGROUND_KEYS)}"
        )
    roles = ", ".join(palette.roles)
    for key in ("color", "tint", "glow"):
        if spec.get(key) is not None and (
            not isinstance(spec[key], str) or spec[key] not in palette
        ):
            raise ValueError(
                f"{key}: {spec[key]!r} is not a role of the palette ({roles})"
            )
    gradient = spec.get("gradient")
    if gradient is not None:
        if not isinstance(gradient, list) or len(gradient) < 2:
            raise ValueError(
                f'gradient: {gradient!r} is not a list of two roles or more, such as ["paper", "sheet"]'
            )
        for role in gradient:
            if not isinstance(role, str) or role not in palette:
                raise ValueError(
                    f"gradient: {role!r} is not a role of the palette ({roles})"
                )
    for key, low, high in (
        ("angle", -360, 360),
        ("vignette", 0, 1),
        ("tint_amount", 0, 1),
    ):
        if key in spec:
            spec = {**spec, key: _number(spec[key], low, high)}
    if spec.get("fit", "cover") not in ("cover", "contain"):
        raise ValueError(f"fit: {spec['fit']!r} is not cover or contain")
    picture = None
    if spec.get("picture") is not None:
        if not isinstance(spec["picture"], str):
            raise ValueError(f"picture: {spec['picture']!r} is not a file name")
        try:
            picture = confined(spec["picture"], folder)
        except SpecError as e:
            raise ValueError(e.problems[0]) from None
        if not picture.is_file():
            raise ValueError(f"picture: {picture} not found")
        problem = core.picture_problem(picture)
        if problem:
            raise ValueError(f"picture: {problem}")

    return _FieldWorld(spec, picture, palette)


class _FieldWorld:
    """A `build_world` drawing the field `spec` describes in `palette`'s colors.

    It keeps its `spec` and `picture`, so a style based on this one that
    names no background of its own draws the same field in its own palette
    (`project_style`), as a base's kinds draw in the derived colors.
    """

    def __init__(self, spec: dict[str, Any], picture: Path | None, palette: Palette):
        self.spec, self.picture, self.palette = spec, picture, palette

    def __call__(self, scene: dict, size: tuple[int, int]) -> core.World:
        """The style's background as a field the size of the frame, which the camera does not move."""
        world = core.PlainWorld(size, self.palette.get("paper"))
        world.field = elements.field_of(
            self.spec, self.palette, size, lambda _: elements.load_piece(self.picture)
        )
        return world

    def repainted(self, palette: Palette) -> _FieldWorld:
        """The same field in another palette."""
        return _FieldWorld(self.spec, self.picture, palette)


def _defaults(value: Any, style: Style, inherited: dict[str, dict]) -> dict[str, dict]:
    """Per-kind field defaults, each kind one the style takes, merged over the base's."""
    if not isinstance(value, dict):
        raise ValueError(
            'kinds are {"text": {"arrive": "fade", "font": "display"}, ...}'
        )
    known = elements.kinds_for(style)
    out = {k: dict(v) for k, v in inherited.items()}
    for kind_name, fields in value.items():
        if kind_name not in known:
            raise ValueError(
                f"{kind_name!r} is not a kind of this style; it takes {', '.join(sorted(known))}"
            )
        if not isinstance(fields, dict):
            raise ValueError(
                f'{kind_name}: field defaults are an object, such as {{"arrive": "fade"}}'
            )
        out[kind_name] = {**out.get(kind_name, {}), **fields}
    return out


def describe(style: Style) -> dict[str, Any]:
    """A style as it resolved, for `cutroom motion style show`: its colors, fonts with their files, settings, and kinds."""
    return {
        "name": style.name,
        "title": style.title,
        "summary": style.summary,
        "palette": {role: style.palette.hex(role) for role in style.palette.roles},
        "fonts": {
            use: f"{style.font_role(use)} ({core.font_path(style.font_role(use))})"
            for use in core.FONT_USES
        },
        "grain": style.grain,
        "twos": style.twos,
        "boil": list(style.boil),
        "drift": style.drift,
        "texture": style.texture,
        "ease": style.ease,
        "stagger": style.stagger,
        "type_scale": style.type_scale,
        "world": "its own"
        if style.build_world is not None
        else "a plain field in paper",
        "kinds": {"own": sorted(style.kinds), "shared": sorted(elements.SHARED)},
        "kind defaults": style.defaults,
        "demo": style.demo is not None,
        "own checks": style.problems is not None,
        "overlay": style.overlay is not None,
    }
