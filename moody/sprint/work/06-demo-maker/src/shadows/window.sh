#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Photographs Blender's window on the block: xvfb-run -s "-screen 0 1600x1200x24" sh window.sh <block.obj> <window.png>
set -eu
blender --factory-startup --window-geometry 0 0 1600 1200 --python "$(dirname "$0")/window.py" -- "$1" >/dev/null 2>&1 &
open=$!
sleep 25
import -window root "$2"
kill "$open"
