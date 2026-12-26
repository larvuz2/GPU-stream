#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh v72.sh`: speak V72's voice again from its maker's lines, and mix it onto their draft's picture.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
maker=origin/claude/sprint-06-demo-maker:moody/sprint/work/06-demo-maker
git -C "$repo" show "$maker/src/sentence/sound.py" > "$work/sound.py"
git -C "$repo" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py > "$work/read_aloud.py"
git -C "$repo" show "$maker/media/V72.mp4" > "$work/draft.mp4"
# The maker's script writes the word times the picture is drawn to.
/opt/moody-tools/bin/python "$work/sound.py" "$work" "$work/audio"
/opt/moody-tools/bin/python "$here/v72.py" "$work" "$work/audio/words.json" "$work/draft.mp4" "$here/../media/V72.mp4"
rm -r "$work"
