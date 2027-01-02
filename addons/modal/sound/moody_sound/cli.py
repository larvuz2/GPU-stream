# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The command line of `moody-sound`: finds the commands, and runs the one named.

Every module of `moody_sound.commands` is a command of its name, by the
contract that package's docstring states, so a command is added by adding its
file. One that cannot be imported is listed with the reason and fails only
when it is called.
"""

from __future__ import annotations

import argparse
import importlib
import inspect
import pkgutil
import sys
from collections.abc import Sequence
from types import ModuleType

from moody_sound import commands


class Wrong(Exception):
    """A mistake of the caller's, said in one line that names the way out."""


def found() -> dict[str, ModuleType | Exception]:
    """Each command by its name, or why its module could not be imported."""
    out: dict[str, ModuleType | Exception] = {}
    for made in sorted(pkgutil.iter_modules(commands.__path__), key=lambda made: made.name):
        if made.name.startswith("_"):
            continue
        try:
            out[made.name] = importlib.import_module(f"{commands.__name__}.{made.name}")
        except Exception as problem:
            out[made.name] = problem
    return out


def listing(known: dict[str, ModuleType | Exception]) -> str:
    """Every command with its line."""
    width = max((len(name) for name in known), default=0)
    lines = ["usage: moody-sound COMMAND [ARGUMENTS...]   (moody-sound COMMAND --help for one command)"]
    for name, made in known.items():
        about = f"unavailable here: {made}" if isinstance(made, Exception) else made.ABOUT
        lines.append(f"  {name:{width}s}  {about}")
    return "\n".join(lines)


def parser_for(name: str, module: ModuleType) -> argparse.ArgumentParser:
    """A command's own parser, its manual above its parameters."""
    parser = argparse.ArgumentParser(
        prog=f"moody-sound {name}",
        description=inspect.getdoc(module) or module.ABOUT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    module.register(parser)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Runs one command and returns its exit status: 0 done, 1 refused or failed, 2 called wrongly."""
    words = list(sys.argv[1:] if argv is None else argv)
    known = found()
    if not words or words[0] in ("-h", "--help", "help"):
        print(listing(known))
        return 0
    name, rest = words[0], words[1:]
    module = known.get(name)
    if module is None:
        print(f"moody-sound: no command named {name}", file=sys.stderr)
        print(listing(known), file=sys.stderr)
        return 2
    if isinstance(module, Exception):
        print(f"moody-sound {name}: unavailable here: {module}", file=sys.stderr)
        return 1
    args = parser_for(name, module).parse_args(rest)
    try:
        return module.run(args)
    except BrokenPipeError:
        return 0
    except Wrong as problem:
        said = str(problem)
    except UnicodeDecodeError as problem:
        said = f"a file is not UTF-8 text, at byte {problem.start}: {problem.object[max(0, problem.start - 20) : problem.start + 10]!r}"
    except OSError as problem:
        said = f"{problem.filename}: {problem.strerror}" if problem.filename is not None else str(problem)
    print(f"ERROR: {said}", file=sys.stderr)
    return 1
