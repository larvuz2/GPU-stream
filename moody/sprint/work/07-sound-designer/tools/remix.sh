#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh remix.sh V01`, `V02`, `V03`, `V05`, `V29`, `V33`, `V49`, `V51`, `V52`, `V07`, `V12`, `V25`, `V26`, `V27`, `V28`, `V30`, `V35`, `V36`, `V37`, `V38`, `V39`, `V40`, `V41`, `V42`, `V31`, `V54`, `V55`, `V32`, `V08`, `V58`: mix the card again from its maker's branch, laid out as in their tree so that
# their script finds `say.py`. The draft's picture is copied. Needs setup.py run and the maker's branch fetched (the Scout's too for V12 and V51).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
python=/opt/moody-tools/bin/python
case "$1" in
    V55) seat=05-film-maker; source=v55/make.py ;;
    V32) seat=05-film-maker; source=v32/make.py ;;
    V08) seat=03-shader-artist; source=v08/make.py ;;
    V01) seat=03-shader-artist; source=v01/make.py ;;
    V05) seat=03-shader-artist; source=v05/make.py ;;
    V29) seat=05-film-maker; source=v29/make.py ;;
    V33) seat=05-film-maker; source=v33/make.py ;;
    V52) seat=03-shader-artist; source=v52/make.py ;;
    V49) seat=05-film-maker; source=v49/make.py ;;
    V51) seat=03-shader-artist; source=v51/make.py ;;
    V02) seat=03-shader-artist; source=v02/make.py ;;
    V07) seat=03-shader-artist; source=v07/make.py ;;
    V25) seat=05-film-maker; source=v25/make.py ;;
    V26) seat=05-film-maker; source=v26/room.py ;;
    V31|V35|V36|V37|V38|V39|V40|V41|V42|V54|V58) seat=06-demo-maker; source=src/sound.py ;;
    V03) seat=03-shader-artist; source=v03/make.py ;;
    V27) seat=05-film-maker; source=v27/make.py ;;
    V28) seat=05-film-maker; source=v28/make.py ;;
    V12) seat=03-shader-artist; source=v12/script.txt ;;
    V30) seat=05-film-maker; source=v30/make.py ;;
    *) echo "unknown card: $1" >&2; exit 1 ;;
esac
from="origin/claude/sprint-$seat"
dir="moody/sprint/work/$seat"
mkdir -p "$work/$dir/$(dirname "$source")" "$work/moody/sprint/tools"
git -C "$repo" show "$from:$dir/$source" > "$work/$dir/$source"
git -C "$repo" show "$from:$dir/media/$1.mp4" > "$work/draft.mp4"
cp "$repo/moody/sprint/tools/say.py" "$work/moody/sprint/tools/"
if [ "$1" = V39 ] || [ "$1" = V58 ]; then
    mkdir -p "$work/$dir/src/scenes"
    git -C "$repo" show "$from:$dir/src/scenes/notes.json" > "$work/$dir/src/scenes/notes.json"
fi
if [ "$1" = V28 ]; then
    git -C "$repo" show "$from:$dir/v28/run.py" > "$work/$dir/v28/run.py"
    git -C "$repo" show "$from:$dir/v28/camera.py" > "$work/$dir/v28/camera.py"
fi
if [ "$1" = V12 ] || [ "$1" = V51 ]; then
    git -C "$repo" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py > "$work/read_aloud.py"
fi
if [ "$1" = V08 ]; then
    git -C "$repo" show "$from:$dir/v08/table.py" > "$work/$dir/v08/table.py"
fi
out="$here/../media/$1.mp4"
case "$1" in
    V55) "$python" "$here/v55.py" "$work/draft.mp4" "$out" ;;
    V32) "$python" "$here/v32.py" "$work/draft.mp4" "$out" ;;
    V08) "$python" "$here/v08.py" "$work/$dir/v08" "$work/draft.mp4" "$out" ;;
    V01) "$python" "$here/v01.py" "$repo" "$work/$dir/$source" "$work/draft.mp4" "$out" ;;
    V02) "$python" "$here/v02.py" "$work/$dir/$source" "$work/draft.mp4" "$out" ;;
    V07) "$python" "$here/mix.py" --video "$work/draft.mp4" --track "$here/../media/V07-track.flac" --out "$out" --fade-out 0 ;;
    V25) "$python" "$here/mix.py" --video "$work/draft.mp4" --track "$here/../media/V25-track.flac" --out "$out" ;;
    V26) "$python" "$here/v26.py" "$work/$dir/$source" "$work/draft.mp4" "$out" ;;
    V03) "$python" "$here/v03.py" "$work/$dir/$source" "$work/draft.mp4" "$out" ;;
    V27) "$python" "$here/v27.py" "$work/draft.mp4" "$out" ;;
    V12) "$python" "$here/v12.py" "$work/$dir/$source" "$work/read_aloud.py" "$work/draft.mp4" "$out" ;;
    V51) "$python" "$here/v51.py" "$work/$dir/$source" "$work/read_aloud.py" "$work/draft.mp4" "$out" ;;
    V05|V29|V33|V49|V52) "$python" "$here/$(echo "$1" | tr V v).py" "$work/draft.mp4" "$out" ;;
    V30) "$python" "$here/v30.py" "$work/draft.mp4" "$out" ;;
    V28) "$python" "$here/v28.py" "$work/$dir/v28" "$work/draft.mp4" "$out" ;;
    *) "$python" "$here/split.py" "$1" "$work/$dir/$source" "$work/draft.mp4" "$out" ;;
esac
rm -r "$work"
