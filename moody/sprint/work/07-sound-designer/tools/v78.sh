#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v78.sh`: speak V78's lines, and mix them with its bed onto its maker's picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
maker=origin/claude/sprint-03-shader-artist:moody/sprint/work/03-shader-artist
git -C "$here" show "$maker/v78/make.py" > "$work/make.py"
git -C "$here" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py > "$work/read_aloud.py"
git -C "$here" show "$maker/media/V78.mp4" > "$work/draft.mp4"
/opt/moody-tools/bin/python "$here/v78.py" "$work/make.py" "$work/read_aloud.py" "$here/../media/V78-bed.flac" \
    "$work/draft.mp4" "$here/../media/V78.mp4"
python3 "$here/deliver.py" V78 03-shader-artist "sh moody/sprint/work/07-sound-designer/tools/v78.sh" \
    "Music and effects: synthesized in code by the Sound designer (media/V78-bed and tools/v78.py)"
rm -r "${work:?}"
