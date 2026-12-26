#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# Renders V31, V35, V36, V37, V38, V39, V40, V41, V42, V54, V56, V58, or V59: sh render.sh <v31|v35|v36|v37|v38|v39|v40|v41|v42|v54|v56|v58|v59> <scratch folder> [render.ts arguments]. The split-chat renderer is copied
# beside itself with this folder's ad and shaders, since it loads an ad from its own folder; the copy
# is removed afterwards. Needs `npm ci` in moody/web and moody/sprint/tools/setup.py.
set -eu
card=$1
shift
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
work=$(cd "$1" && pwd)
shift
ads="$here/../../../../marketing/ads"
copy="$ads/.sprint06-$card"
media="$work/media"
if [ "$card" = v56 ]; then
  # V56 is not a split-chat ad: one canvas, `logo/stage.html`. render.sh v56 <scratch folder> --out <mp4>
  [ "${1:-}" = --out ] || { echo 'usage: render.sh v56 <scratch folder> --out <mp4>' >&2; exit 1; }
  mkdir -p "$work/scout"
  git -C "$here" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py >"$work/scout/read_aloud.py"
  /opt/moody-tools/bin/python -I "$here/sound.py" "$work/audio" v56
  NODE_PATH="$(npm root -g)" node "$here/logo/render.ts" "$work/audio/voice/voice.words.json" "$work/frames"
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -i "$work/audio/mix.wav" \
    -c:v libx264 -crf 20 -pix_fmt yuv420p -af volume=14dB,alimiter=limit=0.8:level=false -ar 48000 -c:a aac -b:a 192k \
    -shortest -movflags +faststart "$2"
  exit 0
fi
if [ "$card" = v38 ] || [ "$card" = v59 ]; then
  # V59 is V38's card again, with its five seconds drawn after the press.
  # V38 is not a split-chat ad: it photographs the studio's own take card, served here in demo mode.
  # render.sh v38 <scratch folder> --out <mp4>
  [ "${1:-}" = --out ] || { echo 'usage: render.sh v38|v59 <scratch folder> --out <mp4>' >&2; exit 1; }
  export NODE_PATH="$(npm root -g)"
  mkdir -p "$work/scout"
  git -C "$here" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py >"$work/scout/read_aloud.py"
  /opt/moody-tools/bin/python -I "$here/sound.py" "$work/audio" "$card"
  # Vite runs as this shell's own child, so that it, and nothing else, is stopped by its id.
  out=$(realpath -m "$2")
  from=$PWD
  cd "$here/../../../../web"
  node --experimental-strip-types scripts/engines.ts
  node_modules/.bin/vite --port 5199 --strictPort >"$work/vite.log" 2>&1 &
  server=$!
  trap 'kill $server 2>/dev/null || true' EXIT
  curl -sf --retry 30 --retry-delay 1 --retry-connrefused -o /dev/null http://localhost:5199/app/
  cd "$from"
  node "$here/price/shoot.ts" "$work/shots" 'http://localhost:5199/app/?demo=take'
  picture=render.ts
  [ "$card" != v59 ] || picture=render59.ts
  node "$here/price/$picture" "$work/shots" "$work/frames"
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -i "$work/audio/mix.wav" \
    -c:v libx264 -crf 23 -pix_fmt yuv420p -af volume=14dB,alimiter=limit=0.8:level=false -ar 48000 -c:a aac -b:a 192k \
    -shortest -movflags +faststart "$out"
  exit 0
fi
trap 'rm -rf "$copy"' EXIT
mkdir -p "$copy/ads" "$copy/shaders" "$media/keys" "$media/clips"
cp -r "$ads"/split-chat/*.ts "$ads"/split-chat/*.json "$ads"/split-chat/*.html "$ads"/split-chat/src "$copy/"
cp "$here"/ads/*.ts "$copy/ads/"
cp "$here"/shaders/*.glsl "$copy/shaders/"
# V40's cards are a kind of their own, added to the copy alone.
[ "$card" != v40 ] || patch -s -d "$copy" -p1 <"$here/v40.patch"
# V54's chat ends in the studio's file cards, an entry of its own added to the copy alone.
[ "$card" != v54 ] || patch -s -d "$copy" -p1 <"$here/v54.patch"
# Lines to read stay out of the bottom 370 and right 130 pixels; V35 and V36's hook stays clear of the lighthouse.
printf '.ad-composer .composer { margin-bottom: 62px; }\n.ad-panel .message-user { margin-right: 26px; }\n' >>"$copy/src/ad.css"
case $card in v35 | v36) printf '.ad-hook { justify-content: flex-start; left: 36px; }\n' >>"$copy/src/ad.css" ;; esac
# V54's file cards stay above the bottom 370 pixels once the composer has gone.
[ "$card" != v54 ] || printf '.ad-composer { min-height: 148px; }\n' >>"$copy/src/ad.css"
# V31's step names sit on dark pills: a soft shadow smears on its beige ground.
[ "$card" != v31 ] || printf '.ad-label > div::before { display: none; }\n.ad-label p { display: inline-block; padding: 3px 11px; border-radius: 999px; background: rgb(8 8 8 / 0.78); text-shadow: none; }\n' >>"$copy/src/ad.css"
# V39's panel is short, so its composer sits lower and the asked line stays whole.
# V40's cover stands small enough to leave the song's card above it.
[ "$card" != v40 ] || printf '.ad-card .ui-card img { max-height: 150px; width: auto; margin-inline: auto; }\n' >>"$copy/src/ad.css"
[ "$card" != v39 ] || printf '.ad-composer .composer { margin-bottom: 0; }\n' >>"$copy/src/ad.css"
if [ "$card" = v40 ] || [ "$card" = v42 ] || [ "$card" = v54 ] || [ "$card" = v31 ] || [ "$card" = v58 ]; then
  # Word times come from the Scout's reader, which lives on that seat's branch.
  mkdir -p "$work/scout"
  git -C "$here" show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py >"$work/scout/read_aloud.py"
fi
/opt/moody-tools/bin/python -I "$here/sound.py" "$work/audio" "$card"
cd "$copy"
# clip <name> <seconds>: renders a shader's clip once.
clip() { [ -f "$media/clips/$1.mp4" ] || node shade.ts "shaders/$1.glsl" --seconds "$2" --out "$media/clips/$1.mp4" --scale 1; }
if [ "$card" = v31 ]; then
  # The chair's film, four processes side by side (about 20 minutes).
  for k in 0 1 2 3; do
    /opt/moody-tools/bin/python -I "$here/chair/chair.py" "$work/frames" $(seq $k 4 449) $(seq $((9000 + k)) 4 9062) >"$work/chair$k.log" &
  done
  wait
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -vf scale=1080:1920:flags=lanczos \
    -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/chair.mp4"
  ffmpeg -v error -y -framerate 30 -start_number 9000 -i "$work/frames/f%04d.png" -vf scale=1080:1920:flags=lanczos \
    -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/card.mp4"
elif [ "$card" = v35 ]; then
  for look in paper ink neon; do
    node shade.ts "shaders/$look.glsl" --still 1.5 --out "$media/keys/look_$look.jpg" --scale 0.4
  done
  clip paper 18.5
  clip ink 6
  clip neon 7.5
elif [ "$card" = v40 ]; then
  # V04's shader and the Sound designer's track "Weight", each read from its seat's branch. The shader's
  # center is raised so that the film stands above the chat; its clip starts at the track's 9.8 s, on a drum hit.
  scene=origin/claude/sprint-03-shader-artist:moody/sprint/work/03-shader-artist/v04
  git -C "$here" show "$scene/v04.glsl" | sed 's/vec2 CENTER = vec2(512.0, 840.0);/vec2 CENTER = vec2(512.0, 600.0);/' >shaders/v04.glsl
  git -C "$here" show "$scene/track.glsl" >shaders/track.glsl
  git -C "$here" show origin/claude/sprint-07-sound-designer:moody/sprint/work/07-sound-designer/media/V04-track.flac >"$work/audio/song.flac"
  cp "$work/audio/song.flac" "$media/keys/song.flac"
  [ -f "$media/clips/song.mp4" ] || node shade.ts shaders/v04.glsl --from 9.8 --seconds 19 --out "$media/clips/song.mp4" --scale 1
  # The cover is a square of the same shader's last shape, with the piece's name.
  node shade.ts shaders/v04.glsl --still 27.5 --out "$work/shape.png" --scale 1
  /opt/moody-tools/bin/python -I "$here/cover.py" "$work/shape.png" "$media/keys/cover.jpg"
elif [ "$card" = v36 ]; then
  clip paper 9
  clip snow 17.5
elif [ "$card" = v39 ]; then
  NODE_PATH=$(npm root -g) node "$here/scenes/shoot.ts" "$work/frames" 18.4
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/synth.mp4"
elif [ "$card" = v58 ]; then
  NODE_PATH=$(npm root -g) node "$here/scenes/shoot.ts" "$work/frames" 18.4 keys
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/keys.mp4"
elif [ "$card" = v42 ]; then
  # The studio's own game program, played on a stopped clock; needs `npm ci` in moody/web. The film is
  # recorded once per scratch folder.
  if [ ! -f "$media/clips/hero.mp4" ]; then
    node "$here/game/build.ts" "$work/game"
    NODE_PATH=$(npm root -g) node "$here/game/shoot.ts" "$work/game/program.js" "$work/frames" 14.2
    pad='pad=1080:1920:0:0:color=0x15131f'
    ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -vf "$pad" -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/game.mp4"
    ffmpeg -v error -y -loop 1 -framerate 30 -i "$work/frames/f0400.png" -t 4 -vf "$pad" -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/hero.mp4"
  fi
elif [ "$card" = v41 ]; then
  # CADCraft 0.20.1, the release the studio installs (addons/modal/sandbox.py), checked against its hash.
  cad="$work/cadcraft"
  if [ ! -x "$cad/root/usr/bin/cadcraft-cli" ]; then
    mkdir -p "$cad/root"
    curl -sSfL -o "$cad/cadcraft.deb" https://github.com/storytold/cadcraft/releases/download/v0.20.1/cadcraft-0.20.1-linux-x86_64.deb
    echo "8e6ad1f487d6cd44dbcb73cd88ef1efb52252a2071094f2c23a468a641a06faa  $cad/cadcraft.deb" | sha256sum -c -
    dpkg-deb -x "$cad/cadcraft.deb" "$cad/root"
  fi
  /opt/moody-tools/bin/python -I "$here/floorplan/make.py" "$cad/root/usr/bin/cadcraft-cli" "$here/../media/V41-drawing" "$work/layers"
  NODE_PATH=$(npm root -g) node "$here/floorplan/shoot.ts" "$work/layers" "$work/frames" 15.6
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/plan.mp4"
  ffmpeg -v error -y -loop 1 -framerate 30 -i "$work/frames/still.png" -t 4 -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/hero.mp4"
elif [ "$card" = v54 ]; then
  # The lamp's film, four processes side by side (about 26 minutes), and the two files the chat hands over.
  for k in 0 1 2 3; do
    /opt/moody-tools/bin/python -I "$here/lamp/lamp.py" frames "$work/frames" $(seq $k 4 485) >"$work/lamp$k.log" &
  done
  wait
  /opt/moody-tools/bin/python -I "$here/lamp/lamp.py" files "$media/keys"
  # The film is moved up to clear the chat, and its lower edge fades to the panel's black so that the end card,
  # which shows the whole frame, has no seam.
  /opt/moody-tools/bin/python -I -c 'import sys; from PIL import Image
shade = Image.new("RGBA", (1080, 1920), (8, 8, 8, 0))
alpha = Image.new("L", (1, 1920), 0)
for y in range(1920):
    alpha.putpixel((0, y), round(255 * min(1, max(0, (y - 800) / 255))))
shade.putalpha(alpha.resize((1080, 1920)))
shade.save(sys.argv[1])' "$work/fade.png"
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -i "$work/fade.png" -frames:v 486 -filter_complex \
    '[0]scale=1080:1920:flags=lanczos,crop=1080:1830:0:90,pad=1080:1920:0:0:color=0x080808[film];[film][1]overlay' \
    -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/lamp.mp4"
else
  /opt/moody-tools/bin/python -I "$here/scenes/table.py" "$work/frames" 9000
  /opt/moody-tools/bin/python -I "$here/scenes/table.py" "$work/frames"
  ffmpeg -v error -y -framerate 30 -i "$work/frames/f%04d.png" -frames:v 378 \
    -vf scale=1080:1920:flags=lanczos -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/table.mp4"
  ffmpeg -v error -y -loop 1 -framerate 30 -i "$work/frames/f9000.png" -t 4 \
    -vf scale=1080:1920:flags=lanczos -c:v libx264 -crf 14 -pix_fmt yuv420p "$media/clips/hero.mp4"
fi
node render.ts --ad "$card" --media "$media" "$@"
