#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v70.sh`: speak V70's voice and build its maker's bed again, and mix them onto their draft's picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
mkdir "$work/V70"
maker=origin/claude/sprint-04-motion-designer:moody/sprint/work/04-motion-designer
for name in script.txt pause speed voice-name bed.py; do git -C "$here" show "$maker/motion/V70/$name" > "$work/V70/$name"; done
for name in pause.py read_aloud.py; do git -C "$here" show "$maker/$name" > "$work/$name"; done
git -C "$here" show "$maker/media/V70.mp4" > "$work/draft.mp4"
/opt/moody-tools/bin/python "$work/read_aloud.py" "$work/V70/script.txt" --out "$work/V70/voice" \
    --voice "$(cat "$work/V70/voice-name")" --speed "$(cat "$work/V70/speed")" --gap 0.14
/opt/moody-tools/bin/python "$work/pause.py" "$work/V70"
/opt/moody-tools/bin/python "$work/V70/bed.py"
/opt/moody-tools/bin/python "$here/v70.py" "$work/V70/voice.wav" "$work/V70/bed.wav" "$work/draft.mp4" "$here/../media/V70.mp4"
python3 "$here/deliver.py" V70 04-motion-designer "sh moody/sprint/work/07-sound-designer/tools/v70.sh"
# The mix’s own credit is added to the .json by hand; keep it.
rm -r "${work:?}"
