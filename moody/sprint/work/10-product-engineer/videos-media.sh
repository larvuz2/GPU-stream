#!/usr/bin/env bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

# Makes the videos and posters `videos-page.patch` shows, from the sprint's branches: the files the calendar's first three
# days post, at 720x1280, and their covers.
#
#   moody/sprint/work/10-product-engineer/videos-media.sh moody/web/public/media/seen
#
# Needs `gh` signed in, and an ffmpeg with libx264 and libwebp. When days 1 to 3 change, change the list and the page.
set -euo pipefail

out=${1:?usage: videos-media.sh OUT_DIR}
repo=repos/larvuz2/gpu-stream/contents/moody/sprint/work
sources=$(mktemp -d)
trap 'rm -rf "$sources"' EXIT
mkdir -p "$out"

# Card, name on the site, the seat and file that hold the posted cut, and the quality (`crf`):
# three with fine detail take a higher one, which halves the city's 9.2 MB and shows no difference side by side.
films=(
  "V53 church 07-sound-designer V53.mp4 26"
  "V60 umbrella 07-sound-designer V60.mp4 29"
  "V51 soap-bubble 07-sound-designer V51.mp4 26"
  "V24 egg 07-sound-designer V24.mp4 26"
  "V27 taxi 07-sound-designer V27.mp4 26"
  "V01 black-hole 07-sound-designer V01.mp4 26"
  "V13 island 07-sound-designer V13.mp4 30"
  "V32 night-train 07-sound-designer V32.mp4 26"
  "V05 city 07-sound-designer V05.mp4 31"
)

# fetch SEAT FILE TO: one file of a seat's media folder.
fetch() {
  gh api -H 'Accept: application/vnd.github.raw' "$repo/$1/media/$2?ref=claude/sprint-$1" > "$3"
}

# make_film CARD NAME SEAT FILE CRF: one film and its poster.
make_film() {
  fetch "$3" "$4" "$sources/$1.mp4"
  fetch 08-editor "$1-cover.jpg" "$sources/$1.jpg"
  ffmpeg -v error -y -i "$sources/$1.mp4" -vf scale=720:1280 -c:v libx264 -crf "$5" -preset slow -c:a aac -b:a 128k \
    -movflags +faststart "$out/$2.mp4"
  ffmpeg -v error -y -i "$sources/$1.jpg" -vf scale=720:1280 -c:v libwebp -quality 80 "$out/$2-poster.webp"
}

export -f fetch make_film
export repo sources out
printf '%s\n' "${films[@]}" | xargs -P 3 -L 1 bash -euo pipefail -c 'make_film "$@"' _
ls -l "$out"
