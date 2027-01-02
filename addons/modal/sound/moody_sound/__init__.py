# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The package behind `moody-sound`: sound measured, mapped to picture, and made, on a workspace.

`control` is the one format everything here meets in, the control track:
sound as numbers over time. `analyze` makes it from a recording, `mapping`
turns it into the value of something seen, and `bake` writes those values for
the program that draws. Each command is a module of `commands`, which `cli`
finds by itself.
"""
