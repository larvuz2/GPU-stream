# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The motion styles, found by looking: every module in this folder that exposes `STYLE` is a built-in, and a project adds its own.

No style is listed by hand anywhere, so a style is added by adding its file.
A module that fails to import is reported by `failed()` (and by
`cutroom motion styles`) rather than taking the others down with it, since
the styles are written separately and one broken file should not stop a
render in another.

A name that is not a built-in is looked for among the project's styles
(`motion/styles/NAME.json` and `NAME.py`, `project.project_style`), so a
scene names a project style the way it names a built-in, and every command
and worker resolves it through `get_style`. A project file named for a
built-in is refused there, never used in its place nor ignored.
"""

from __future__ import annotations

import importlib
import pkgutil
import traceback
from typing import Any

_styles: dict[str, Any] | None = None
_failed: dict[str, str] = {}


def _discover() -> dict[str, Any]:
    """Import every style module once and keep the ones that expose `STYLE`, by the style's name."""
    global _styles
    if _styles is not None:
        return _styles
    found: dict[str, Any] = {}
    for info in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        if info.name.startswith("_"):
            continue
        try:
            module = importlib.import_module(f"{__name__}.{info.name}")
        except Exception:
            _failed[info.name] = traceback.format_exc(limit=3).strip().splitlines()[-1]
            continue
        style = getattr(module, "STYLE", None)
        if style is not None:
            found[style.name] = style
    _styles = found
    return found


def all_styles() -> dict[str, Any]:
    """Every style that loaded, by name."""
    return dict(_discover())


def get_style(name: str) -> Any:
    """A style by name, built-in or the project's; `KeyError` with the names there are where it is unknown.

    A project style that does not load, or one named for a built-in, raises
    `project.StyleError` (a `KeyError`) saying why, its traceback included.
    """
    from .. import project

    from ..spec import OutsideProject

    styles = _discover()
    if name in styles:
        try:
            shadowed = project.has_style(name)
        except OutsideProject:
            # A built-in never depends on the project's styles folder, even one that leads out of the project
            shadowed = False
        if shadowed:
            project.project_style(name, styles)
        return styles[name]
    found = project.project_style(name, styles)
    if found is not None:
        return found
    broken = f" ({name} failed to load: {_failed[name]})" if name in _failed else ""
    try:
        own = project.project_names()
    except OutsideProject as e:
        raise KeyError(f"unknown style {name!r}; {e.problems[0]}") from None
    mine = f"; the project's styles are {', '.join(own)}" if own else ""
    raise KeyError(f"unknown style {name!r}{broken}; the built-in styles are {', '.join(sorted(styles)) or 'none'}{mine}")


def builtin_styles() -> dict[str, Any]:
    """The built-in styles that loaded, by name."""
    return dict(_discover())


def failed() -> dict[str, str]:
    """The style modules that did not import, each with the last line of its error."""
    _discover()
    return dict(_failed)
