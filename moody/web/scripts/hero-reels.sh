#!/usr/bin/env bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

# Pack the studio gallery's portraits into one muted H.264 stream. The order below
# is the tile order in StudioStage.tsx. The code-film samples are covered by
# public/media/styles/NOTICE. Regenerate from moody/web with bash scripts/hero-reels.sh.
set -euo pipefail
cd "$(dirname "$0")/../public/media"
inputs=()
graph=''
tiles=''
index=0

# Start each excerpt at a different beat so cuts don't coincide across the wall.
clip() {
  inputs+=(-stream_loop -1 -ss "$2" -threads 1 -i "$1.mp4")
  graph+="[${index}:v]fps=18,scale=162:288:force_original_aspect_ratio=increase,crop=162:288,setsar=1[v$index];"
  tiles+="[v$index]"
  index=$((index + 1))
}

clip minifilm/the-brass-token 1
clip animated-short/xray-shark 1.6
clip motion/theater-cat-mayor 3
clip motion/shadow-hachiko 2
clip motion/board-mary-celeste 2
clip motion/map-around-the-world 1
clip motion/words-half-of-you 2
clip styles/clips/cf-519 1.3
clip styles/clips/cf-299 2.4
clip styles/clips/cf-147 3.1
clip styles/clips/cf-482 2
clip styles/clips/cf-444 0.8
clip styles/clips/cf-155 3.3
clip styles/clips/cf-564 1.8
clip styles/clips/cf-383 3.2
clip styles/clips/cf-380 1.1
clip styles/clips/cf-48 2.6
clip styles/clips/cf-165 1.4
clip styles/clips/cf-365 1
clip styles/clips/cf-230 4.3
clip styles/clips/cf-513 2.7
clip styles/clips/cf-22 0.5
clip styles/clips/cf-73 3.6
clip styles/clips/cf-609 2.1

ffmpeg -loglevel error -y "${inputs[@]}" -filter_complex_threads 3 \
  -filter_complex "${graph}${tiles}xstack=inputs=$index:grid=6x4" \
  -t 12 -an -pix_fmt yuv420p -c:v libx264 -crf 25 -threads 4 -movflags +faststart landing/studio-reels.mp4
ffmpeg -loglevel error -y -i landing/studio-reels.mp4 -frames:v 1 -quality 84 landing/studio-reels.webp
# Narrow screens draw the tiles far smaller, so they fetch small copies.
ffmpeg -loglevel error -y -i landing/studio-reels.webp -vf scale=648:768:flags=lanczos -quality 80 landing/studio-reels-small.webp
ffmpeg -loglevel error -y -i landing/studio-reels.mp4 -vf scale=648:768:flags=lanczos \
  -c:v libx264 -crf 30 -preset slower -movflags +faststart landing/studio-reels-small.mp4
