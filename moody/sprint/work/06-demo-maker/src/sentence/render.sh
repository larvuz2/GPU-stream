#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# Renders V72: sh render.sh <scratch folder> <out.mp4>. About a minute; needs moody/sprint/tools/setup.py.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1/scout"
# Word times come from the Scout's reader, which lives on that seat's branch.
git -C "$here" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py >"$1/scout/read_aloud.py"
/opt/moody-tools/bin/python -I "$here/sound.py" "$1/scout" "$1/audio"
NODE_PATH=$(npm root -g) node "$here/render.ts" "$1/audio/words.json" "$1/audio/mix.wav" "$2"
