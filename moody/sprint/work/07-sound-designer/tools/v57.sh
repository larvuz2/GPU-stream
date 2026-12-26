#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v57.sh`: speak V57's voice again from its maker's lines, and mix it onto their draft's picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
maker=origin/claude/sprint-06-demo-maker:moody/sprint/work/06-demo-maker
git -C "$repo" show "$maker/src/table/sound.py" > "$work/sound.py"
git -C "$repo" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py > "$work/read_aloud.py"
git -C "$repo" show "$maker/media/V57.mp4" > "$work/draft.mp4"
/opt/moody-tools/bin/python "$here/v57.py" "$work" "$work/draft.mp4" "$here/../media/V57.mp4"
rm -r "$work"
