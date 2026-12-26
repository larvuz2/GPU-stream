#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V95 again, a few minutes: sh render.sh <empty work folder>
# Needs `python3 moody/sprint/tools/setup.py` run once, and in /opt/moody-tools the packages mido, scipy,
# soundfile, and pillow. CADCraft 0.20.1, the release the studio installs, is fetched and checked here.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mkdir -p "$1" && cd "$1" && pwd)
repo=$(cd "$here/../../../../../.." && pwd)
mkdir -p "$work/root"
curl -sSfL -o "$work/cadcraft.deb" https://github.com/storytold/cadcraft/releases/download/v0.20.1/cadcraft-0.20.1-linux-x86_64.deb
echo "8e6ad1f487d6cd44dbcb73cd88ef1efb52252a2071094f2c23a468a641a06faa  $work/cadcraft.deb" | sha256sum -c -
dpkg-deb -x "$work/cadcraft.deb" "$work/root"
git -C "$repo" fetch -q origin claude/epic-wozniak-o4tvfa
for tool in assemble band mix; do
  git -C "$repo" show "FETCH_HEAD:moody/sprint/factory/tools/$tool.py" >"$work/$tool.py"
done
git -C "$repo" fetch -q origin claude/sprint-12-scout
git -C "$repo" show FETCH_HEAD:moody/sprint/work/12-scout/tools/read_aloud.py >"$work/read_aloud.py"
/opt/moody-tools/bin/python -I "$here/part.py" "$work/root/usr/bin/cadcraft-cli" "$work"
/opt/moody-tools/bin/python "$here/film.py" "$work"
NODE_PATH=$(npm root -g) node --experimental-strip-types "$here/render.ts" "$work"
/opt/moody-tools/bin/python "$work/assemble.py" "$work/film.json" --out "$here/../../media/V95.mp4"
