#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v24.sh`: speak V24's voice again as its maker's `remake.sh` does, and mix it onto their draft's picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
from=origin/claude/sprint-04-motion-designer:moody/sprint/work/04-motion-designer
for file in motion/V24/script.txt motion/V24/pause pause.py read_aloud.py; do
    git -C "$repo" show "$from/$file" > "$work/$(basename "$file")"
done
git -C "$repo" show "$from/media/V24.mp4" > "$work/draft.mp4"
/opt/moody-tools/bin/python "$work/read_aloud.py" "$work/script.txt" --out "$work/voice" --voice bm_george --speed 1.12 --gap 0.14
/opt/moody-tools/bin/python "$work/pause.py" "$work"
/opt/moody-tools/bin/python "$here/v24.py" "$work" "$work/draft.mp4" "$here/../media/V24.mp4"
rm -r "$work"
