#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Mixes a film again from the maker's branch: rebuilds voice and music apart (V81 gets the music of v81.py instead),
# then turns the music down under the voice. Needs `python3 moody/sprint/tools/setup.py` and the factory's `tools/setup.sh` run once.
#
#   sh moody/sprint/work/07-sound-designer/tools/room.sh V75 <empty work folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd)
card=$1
work=$(mkdir -p "$2" && cd "$2" && pwd)
case $card in
    V75) seat=05-film-maker ;;
    V88) seat=06-demo-maker ;;
    V81 | V85) seat=03-shader-artist ;;
    V87) seat=04-motion-designer ;;
    *) echo "no such card: $card" >&2; exit 1 ;;
esac
[ -d /tmp/sprint ] || git clone -q --filter=blob:none --no-checkout "$(git -C "$here" remote get-url origin)" /tmp/sprint
git -C /tmp/sprint fetch -q origin
mkdir -p "$work/fac" "$work/br/$seat" "$work/stems/$card"
git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C "$work/fac"
git -C /tmp/sprint archive "origin/claude/sprint-$seat" moody/sprint ':!moody/sprint/work/*/media' | tar x -C "$work/br/$seat"
git -C /tmp/sprint show "origin/claude/sprint-$seat:moody/sprint/work/$seat/media/$card.mp4" >"$work/film.mp4"
if [ "$card" = V81 ]; then
    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python "$here/v81.py" "$work/br/$seat/moody/sprint/work/$seat" "$work/film.mp4" "$work/$card.mp4"
    exit
fi
/opt/moody-tools/bin/python "$here/stems.py" "$work" "$card"
# knocks and horn notes that start too suddenly for the slow gain
case $card in
    V85) dips="10.0:-10" ;;
    V87) dips="11.0:-6" ;;
    *) dips="" ;;
esac
# shellcheck disable=SC2086
/opt/moody-tools/bin/python "$here/makeroom.py" "$work/film.mp4" "$work/stems/$card/bed.wav" "$work/stems/$card/voice.wav" "$work/$card.mp4" $dips
echo "$work/$card.mp4"
