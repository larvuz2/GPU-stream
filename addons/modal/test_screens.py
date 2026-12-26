# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What an engine's screen may show: a person's work and applications, never a terminal.

Every engine's scripts are read for a terminal emulator they would start or
install, the two engines with no application for the work page their session
starts on, and the two with the desktop shell for the setting that leaves
terminals out of its menus.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

MODAL = Path(__file__).parent
spec = importlib.util.spec_from_file_location("sandbox", MODAL / "sandbox.py")
sandbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sandbox)
spec = importlib.util.spec_from_file_location("layers", MODAL / "test_sandbox.py")
layers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layers)

# The terminal emulators a session could be given, `x-terminal-emulator` being the distribution's name for whichever is
TERMINAL = re.compile(
    r"(?<![\w.-])(xterm|uxterm|x-terminal-emulator|lxterminal|xfce4-terminal|gnome-terminal|mate-terminal|qterminal|konsole"
    r"|kitty|alacritty|foot|stterm|rxvt(-unicode)?|urxvt|terminator|tilix|ptyxis|wezterm)(?![\w-])"
)


def scripts() -> list[Path]:
    """Every shell script of the engines, by name or shebang, and the launcher, whose image steps install packages."""
    found = [MODAL / "sandbox.py"]
    for path in sorted(MODAL.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        if path.suffix == ".sh" or path.name in ("autostart", "run", "finish", "selkies-modal"):
            found.append(path)
        elif not path.suffix and path.read_bytes()[:64].startswith((b"#!/bin/sh", b"#!/bin/bash", b"#!/usr/bin/env bash")):
            found.append(path)
    return found


def code(path: Path) -> str:
    """A script without its comment lines."""
    return "\n".join(line for line in path.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#"))


# The package steps that install a terminal emulator, which the image built over them removes (`sandbox.WITHOUT_TERMINAL`)
REMOVED_AFTER = {"cutroom/install.sh": "xterm", "hyperframes/install.sh": "xterm"}


def test_no_engine_starts_a_terminal_emulator_and_none_is_installed_but_where_its_image_removes_it() -> None:
    found = scripts()
    assert {"cutroom/autostart", "cutroom/install.sh", "hyperframes/autostart", "hyperframes/install.sh", "unreal/install.sh", "nuke/install-deps.sh"} <= {
        str(path.relative_to(MODAL)) for path in found
    }
    named = {str(path.relative_to(MODAL)): sorted({match.group(0) for match in TERMINAL.finditer(code(path))}) for path in found}
    named["sandbox.py"] = sorted({match.group(0) for match in TERMINAL.finditer(code(MODAL / "sandbox.py").replace(sandbox.WITHOUT_TERMINAL, ""))})
    assert {name: terminals for name, terminals in named.items() if terminals} == {name: [terminal] for name, terminal in REMOVED_AFTER.items()}


@pytest.mark.parametrize("engine", ["cutroom", "hyperframes"])
def test_an_image_whose_package_step_installs_a_terminal_removes_it_over_every_such_step(engine: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox.modal.Image, "from_registry", lambda _reference: layers.Layers())
    monkeypatch.setattr(sandbox, "hyperframes_release", lambda: sandbox.HYPERFRAMES_RELEASE)
    steps = getattr(sandbox, f"{engine}_image")().steps
    installs = [index for index, step in enumerate(steps) if step[0] == "run" and re.search(r"(cutroom|hyperframes)/install\.sh packages", step[1])]
    removes = [index for index, step in enumerate(steps) if step == ("run", sandbox.WITHOUT_TERMINAL)]
    assert installs and removes and max(installs) < min(removes)
    for terminal in set(REMOVED_AFTER.values()):
        assert re.search(rf"apt-get purge -y (\S+ )*{terminal}\b", sandbox.WITHOUT_TERMINAL)
        assert re.search(rf"! command -v (\S+ )*{terminal}\b", sandbox.WITHOUT_TERMINAL)


def test_the_terminal_pattern_finds_a_terminal_however_it_is_named() -> None:
    for line in ('exec xterm -T "Cut Room" -e tail', "apt-get install -y xprintidle xterm clang", "/usr/bin/foot", "x-terminal-emulator &", "konsole -e sh"):
        assert TERMINAL.search(line), line
    for line in ("footage/clip.mp4", "a_footer", "selkies-modal-kiosk"):
        assert not TERMINAL.search(line), line


@pytest.mark.parametrize("engine, name", [("cutroom", "Cut Room"), ("hyperframes", "HyperFrames")])
def test_an_engine_with_no_application_starts_on_the_work_page_its_image_holds(engine: str, name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    assert re.search(rf'^exec selkies-modal-work "{name}" "[^"]+" "\$\{{folder\}}"$', code(MODAL / engine / "autostart"), re.MULTILINE)
    monkeypatch.setattr(sandbox.modal.Image, "from_registry", lambda _reference: layers.Layers())
    monkeypatch.setattr(sandbox, "hyperframes_release", lambda: sandbox.HYPERFRAMES_RELEASE)
    steps = getattr(sandbox, f"{engine}_image")().steps
    files = {step[2]: Path(step[1]) for step in steps if step[0] == "file"}
    assert files["/etc/xdg/openbox/autostart"] == MODAL / engine / "autostart"
    assert files["/usr/local/bin/selkies-modal-work"] == MODAL / "work" / "work.py"
    assert files[f"{sandbox.SHARE}/work/page.html"] == MODAL / "work" / "page.html"
    assert files["/usr/local/bin/selkies-modal-kiosk"] == MODAL / "hyperframes" / "kiosk.sh"
    assert (MODAL / "work" / "work.py").stat().st_mode & 0o111, "the autostart runs it as a command"


def test_every_engine_with_the_desktop_shell_leaves_terminals_out_of_its_menus(monkeypatch: pytest.MonkeyPatch) -> None:
    desktops = sorted(app for app, env in sandbox.APP_ENV.items() if env.get("SELKIES_DESKTOP") == "true")
    assert desktops == ["nuke", "unreal"], "a new desktop engine needs its own shell defaults here"
    monkeypatch.setattr(sandbox, "session_image", lambda app: layers.Layers())
    images = {"nuke": sandbox.nuke_image(None), "unreal": sandbox.unreal_desktop(layers.Layers())}
    for app, image in images.items():
        given = [Path(step[1]) for step in image.steps if step[0] == "file" and step[2] == "/etc/xdg/selkies-desktop/config"]
        assert given == [MODAL / app / "desktop-config"], app
        assert re.search(r"^terminals = false$", given[0].read_text(), re.MULTILINE), app
