#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v65.sh`: speak V65's lines at their maker's times and mix them, with its blinks, onto the maker's draft picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
maker=origin/claude/sprint-03-shader-artist:moody/sprint/work/03-shader-artist
git -C "$repo" show "$maker/v65/make.py" > "$work/make.py"
git -C "$repo" show "$maker/v65/sim.py" > "$work/sim.py"
git -C "$repo" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py > "$work/read_aloud.py"
git -C "$repo" show "$maker/media/V65.mp4" > "$work/draft.mp4"
/opt/moody-tools/bin/python "$here/v65.py" "$work/make.py" "$work/sim.py" "$work/read_aloud.py" "$work/draft.mp4" "$here/../media/V65.mp4"
rm -r "$work"
