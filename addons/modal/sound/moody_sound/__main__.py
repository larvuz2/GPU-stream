# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Runs the command line as `python -m moody_sound`."""

import sys

from moody_sound.cli import main

sys.exit(main())
