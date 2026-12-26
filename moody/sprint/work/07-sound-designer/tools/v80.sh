#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v80.sh`: speak V80's voice again from its maker's lines, and mix it onto their draft's picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
maker=origin/claude/sprint-06-demo-maker:moody/sprint/work/06-demo-maker
git -C "$here" show "$maker/src/lanterns/sound.py" > "$work/sound.py"
git -C "$here" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py > "$work/read_aloud.py"
git -C "$here" show "$maker/media/V80.mp4" > "$work/draft.mp4"
/opt/moody-tools/bin/python "$here/v80.py" "$work/sound.py" "$work/read_aloud.py" "$work/draft.mp4" "$here/../media/V80.mp4"
python3 "$here/deliver.py" V80 06-demo-maker "sh moody/sprint/work/07-sound-designer/tools/v80.sh" \
    "Music and effects: synthesized in code by the Sound designer (tools/v80.py); voice: Kokoro af_heart"
rm -r "${work:?}"
