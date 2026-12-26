#!/usr/bin/env bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Builds the painter and paints the film:
#   run.sh [picture.mp4]                             the whole film, painted at 1.35 times its size
#   run.sh --still 0,4,8 look.jpg [scale] [columns]  moments on one sheet
#   run.sh --clip first count out.mp4 [scale]        frames in a row
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=${WORK:-$here/work}
python=${PYTHON:-/opt/moody-tools/bin/python}
mkdir -p "$work"
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-2}
if [ ! -x "$work/film" ] || [ -n "$(find "$here" -maxdepth 1 \( -name '*.h' -o -name '*.cpp' \) -newer "$work/film")" ]; then
  g++ -std=c++20 -O3 -march=native -ffast-math -fopenmp "$here/film.cpp" -o "$work/film"
fi
[ -s "$work/signs.raw" ] || "$python" - "$work/signs.raw" <<'P'
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
def font(name, size):
    return ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, check=True).stdout, size)
sheet = Image.new("L", (1024, 448 * 3), 0)
draw = ImageDraw.Draw(sheet)
draw.text((512, 150), "22 cars", font=font("Caveat Brush", 300), fill=255, anchor="mm")
draw.text((512, 352), "a test in Japan", font=font("Caveat Brush", 128), fill=255, anchor="mm")
draw.text((512, 448 + 224), "a test in Arizona", font=font("Caveat Brush", 142), fill=255, anchor="mm")
draw.text((512, 896 + 224), "moody.tools", font=font("Archivo Black", 146), fill=255, anchor="mm")
open(sys.argv[1], "wb").write(sheet.tobytes())
P
side() { python3 -c "print(int($1 * $2 + .5))"; }
if [ "${1:-}" = --still ]; then
  scale=${4:-0.4}; IFS=, read -ra times <<<"$2"; n=${#times[@]}; columns=${5:-6}; [ "$n" -lt "$columns" ] && columns=$n
  "$work/film" "$work/signs.raw" "$scale" "${times[@]}" | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s "$(side 1080 "$scale")x$(side 1920 "$scale")" -i - \
    -vf "tile=${columns}x$(((n + columns - 1) / columns)):padding=6" -frames:v 1 -q:v 2 "$3"
  exit
fi
first=0; count=921; out=${1:-$here/picture.mp4}; scale=1.35; size=1080:1920
if [ "${1:-}" = --clip ]; then first=$2; count=$3; out=$4; scale=${5:-0.5}; size="$(side 1080 "$scale"):$(side 1920 "$scale")"; fi
"$work/film" "$work/signs.raw" "$scale" from "$first" "$count" | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s "$(side 1080 "$scale")x$(side 1920 "$scale")" -r 30 -i - \
  -vf "scale=$size:flags=area:out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset medium -crf 14 -threads 2 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart "$out"
