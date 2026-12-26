#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v53.sh`: speak V53's voice again as its maker's `remake.sh` does, and mix it onto their draft's picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
from=origin/claude/sprint-04-motion-designer:moody/sprint/work/04-motion-designer
for file in motion/V53/script.txt read_aloud.py; do
    git -C "$repo" show "$from/$file" > "$work/$(basename "$file")"
done
git -C "$repo" show "$from/media/V53.mp4" > "$work/draft.mp4"
/opt/moody-tools/bin/python "$work/read_aloud.py" "$work/script.txt" --out "$work/voice" --voice bm_george --speed 1.08 --gap 0.14
/opt/moody-tools/bin/python "$here/v53.py" "$work" "$work/draft.mp4" "$here/../media/V53.mp4"
rm -r "$work"
