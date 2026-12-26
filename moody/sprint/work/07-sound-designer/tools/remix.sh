#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh remix.sh V01`, `V02`, `V03`, `V07`, `V25`, `V26`, `V27`, `V28`, `V35`, `V36`, `V37`, `V38`, `V39`, or `V41`: mix the card again from its maker's branch, laid out as in their tree so that
# their script finds `say.py`. The draft's picture is copied. Needs setup.py run and the maker's branch fetched.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
python=/opt/moody-tools/bin/python
case "$1" in
    V01) seat=03-shader-artist; source=v01/make.py ;;
    V02) seat=03-shader-artist; source=v02/make.py ;;
    V07) seat=03-shader-artist; source=v07/make.py ;;
    V25) seat=05-film-maker; source=v25/make.py ;;
    V26) seat=05-film-maker; source=v26/room.py ;;
    V35|V36|V37|V38|V39|V41) seat=06-demo-maker; source=src/sound.py ;;
    V03) seat=03-shader-artist; source=v03/make.py ;;
    V27) seat=05-film-maker; source=v27/make.py ;;
    V28) seat=05-film-maker; source=v28/make.py ;;
    *) echo "unknown card: $1" >&2; exit 1 ;;
esac
from="origin/claude/sprint-$seat"
dir="moody/sprint/work/$seat"
mkdir -p "$work/$dir/$(dirname "$source")" "$work/moody/sprint/tools"
git -C "$repo" show "$from:$dir/$source" > "$work/$dir/$source"
git -C "$repo" show "$from:$dir/media/$1.mp4" > "$work/draft.mp4"
cp "$repo/moody/sprint/tools/say.py" "$work/moody/sprint/tools/"
if [ "$1" = V39 ]; then
    mkdir -p "$work/$dir/src/scenes"
    git -C "$repo" show "$from:$dir/src/scenes/notes.json" > "$work/$dir/src/scenes/notes.json"
fi
if [ "$1" = V28 ]; then
    git -C "$repo" show "$from:$dir/v28/run.py" > "$work/$dir/v28/run.py"
    git -C "$repo" show "$from:$dir/v28/camera.py" > "$work/$dir/v28/camera.py"
fi
out="$here/../media/$1.mp4"
case "$1" in
    V01) "$python" "$here/v01.py" "$repo" "$work/$dir/$source" "$work/draft.mp4" "$out" ;;
    V02) "$python" "$here/v02.py" "$work/$dir/$source" "$work/draft.mp4" "$out" ;;
    V07) "$python" "$here/mix.py" --video "$work/draft.mp4" --track "$here/../media/V07-track.flac" --out "$out" --fade-out 0 ;;
    V25) "$python" "$here/mix.py" --video "$work/draft.mp4" --track "$here/../media/V25-track.flac" --out "$out" ;;
    V26) "$python" "$here/v26.py" "$work/$dir/$source" "$work/draft.mp4" "$out" ;;
    V03) "$python" "$here/v03.py" "$work/$dir/$source" "$work/draft.mp4" "$out" ;;
    V27) "$python" "$here/v27.py" "$work/draft.mp4" "$out" ;;
    V28) "$python" "$here/v28.py" "$work/$dir/v28" "$work/draft.mp4" "$out" ;;
    *) "$python" "$here/split.py" "$1" "$work/$dir/$source" "$work/draft.mp4" "$out" ;;
esac
rm -r "$work"
