#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Renders V165 again, about 4 minutes: sh render.sh <empty work folder>
# Needs tools/setup.py, the fluidsynth and fluid-soundfont-gm packages, and mido, scipy, soundfile, and pillow for
# /opt/moody-tools. It fetches PhotoCraft 0.23.1, the release the studio installs (addons/modal/sandbox.py).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mkdir -p "$1" && cd "$1" && pwd)
repo=$(cd "$here/../../../../../.." && pwd)
py=/opt/moody-tools/bin/python
git -C "$repo" fetch -q origin claude/epic-wozniak-o4tvfa
for tool in assemble band mix read_aloud; do
  git -C "$repo" show "FETCH_HEAD:moody/sprint/factory/tools/$tool.py" >"$work/$tool.py"
done
# The sprint asks 7 dB under every spoken half second; `mix.hold` stops at 6.5.
sed -i 's/margin: float = 6.5/margin: float = 7.5/' "$work/mix.py"
NODE_PATH="$(npm root -g)"
FONT="$(fc-match -f '%{file}' 'Archivo Black')"
export NODE_PATH FONT
curl -sSfL -o "$work/photocraft.deb" https://github.com/storytold/photocraft/releases/download/v0.23.1/photocraft-0.23.1-linux-x86_64.deb
echo "baabdcdbe46df2f72ccf6ecc2e98be00fbc33dbd4c1cd9426362a89a4b95f673  $work/photocraft.deb" | sha256sum -c -
# A shell completion in the package is a link that some tar versions refuse; the program itself is what counts.
dpkg-deb -x "$work/photocraft.deb" "$work/root" || [ -x "$work/root/usr/bin/photocraft-cli" ]
$py "$here/film.py" "$work"
node "$here/render.ts" "$work" flat
$py "$here/heal.py" "$work/root/usr/bin/photocraft-cli" "$work"
node "$here/render.ts" "$work" video
$py "$work/assemble.py" "$work/film.json" --out "$here/../../media/V165.mp4"
