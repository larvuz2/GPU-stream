#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# Renders V73: sh render.sh <scratch folder> <out.mp4>. About 20 minutes on 4 cores; needs
# moody/sprint/tools/setup.py and `origin/claude/sprint-12-scout` fetched.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1/scout" "$1/frames"
# Word times come from the Scout's reader, which lives on that seat's branch.
git -C "$here" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py >"$1/scout/read_aloud.py"
python=/opt/moody-tools/bin/python
"$python" -I "$here/sound.py" "$1/scout" "$1/audio"
jobs=
for k in 0 1 2 3; do
  "$python" -I "$here/film.py" "$1/audio/words.json" "$1/frames" "$k" 4 >"$1/render$k.log" 2>&1 &
  jobs="$jobs $!"
done
for job in $jobs; do wait "$job"; done
"$python" -I "$here/post.py" "$1/frames" "$1/audio" "$2"
