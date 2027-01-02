# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The commands of `moody-sound`, one module each, found by name (`moody_sound.cli`).

A module `<name>.py` is the command `moody-sound <name>`. It has:

- `ABOUT`: one line, what the command does, as the list of commands shows it;
- a module docstring, the command's manual, printed by `--help` above the
  parameters;
- `register(parser)`: adds its parameters to an `argparse` parser of its own;
- `run(args) -> int`: does it, and returns the exit status. A mistake of the
  caller's is raised as `moody_sound.cli.Wrong`, which is printed as one line.

A module whose name starts with an underscore is a helper and no command. An
import a command may lack on some machine belongs inside `run`, so that one
missing package does not take the other commands with it.
"""
