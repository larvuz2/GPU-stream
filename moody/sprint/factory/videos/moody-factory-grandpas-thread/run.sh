#!/usr/bin/env bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Builds the knitter and knits the film:
#   run.sh [picture.mp4]                             the whole film at full size
#   run.sh --still 0,4,8 look.jpg [scale] [columns]  moments on one sheet
#   run.sh --clip first count each look.jpg [scale] [columns]  every `each`-th frame of a stretch on one sheet
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=${WORK:-$here/work}
mkdir -p "$work"
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-2}
if [ ! -x "$work/film" ] || [ -n "$(find "$here" -maxdepth 1 \( -name '*.h' -o -name '*.cpp' \) -newer "$work/film")" ]; then
  g++ -std=c++20 -O3 -march=native -ffast-math -fopenmp "$here/film.cpp" -o "$work/film.new" && mv "$work/film.new" "$work/film"
fi
side() { python3 -c "print(int($1 * $2 + .5))"; }
sheet() { ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s "$(side 1080 "$1")x$(side 1920 "$1")" -i - -vf "tile=${3}x$((($2 + $3 - 1) / $3)):padding=6" -frames:v 1 -q:v 2 "$4"; }
if [ "${1:-}" = --still ]; then
  scale=${4:-0.4}; IFS=, read -ra times <<<"$2"; n=${#times[@]}; columns=${5:-6}; [ "$n" -lt "$columns" ] && columns=$n
  "$work/film" "$scale" "${times[@]}" | sheet "$scale" "$n" "$columns" "$3"; exit
fi
if [ "${1:-}" = --clip ]; then
  scale=${6:-0.25}; n=$((($3 + $4 - 1) / $4)); EACH=$4 "$work/film" "$scale" from "$2" "$3" | sheet "$scale" "$n" "${7:-8}" "$5"; exit
fi
"$work/film" 1 from 0 888 | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - \
  -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset medium -crf 15 -threads 2 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart "${1:-$here/picture.mp4}"
