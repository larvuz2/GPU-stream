#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v06.sh`: mix V06's loop onto its maker's draft picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
git -C "$repo" show origin/claude/sprint-03-shader-artist:moody/sprint/work/03-shader-artist/media/V06.mp4 > "$work/draft.mp4"
/opt/moody-tools/bin/python "$here/v06.py" "$work/draft.mp4" "$here/../media/V06.mp4"
rm -r "$work"
