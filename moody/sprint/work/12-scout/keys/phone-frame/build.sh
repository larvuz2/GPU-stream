#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# Render the phone-frame trial into DIR, which holds script.txt, voice.wav, voice.motion.json, and bed.flac:
#   sh build.sh DIR
# "as-is" is the words style's own draft with its music field; "phone" adds the box, and lays the music itself.
set -eu
cd "$1"
for name in as-is phone; do
  mkdir -p "motion/$name"
  cp script.txt voice.wav voice.motion.json "motion/$name/"
  ffmpeg -v error -y -i bed.flac "motion/$name/bed.wav"
  cutroom motion time "motion/$name" --voice "motion/$name/voice.wav" --script "motion/$name/script.txt" --words "motion/$name/voice.motion.json"
  cutroom motion new words --name "$name" --from "motion/$name/timing.json" --force
done
python3 - <<'PY'
import json

# The part of a 1080x1920 frame no app covers (out of the top 250, right 130, and bottom 370 pixels), kept centered by
# giving the left what the right loses; a punched phrase is zoomed about 7 percent, so its box is drawn in
PHONE = [130 / 1080, 250 / 1920, 950 / 1080, 1550 / 1920]
PUNCHED = [160 / 1080, 300 / 1920, 920 / 1080, 1500 / 1920]
for name in ("as-is", "phone"):
    path = f"motion/{name}/scene.json"
    with open(path, encoding="utf-8") as file:
        scene = json.load(file)
    if name == "phone":
        for element in scene["elements"]:
            element["box"] = PUNCHED if element.get("punch") else PHONE
    else:
        scene["music"] = {"file": "bed.wav"}
    with open(path, "w", encoding="utf-8") as file:
        json.dump(scene, file, indent=1)
PY
cutroom motion render motion/as-is --workers 2 & one=$!
cutroom motion render motion/phone --workers 2 & two=$!
wait $one; wait $two
seconds=$(ffprobe -v error -show_entries format=duration -of csv=p=0 motion/phone/phone.mp4)
ffmpeg -v error -y -i motion/phone/phone.mp4 -stream_loop -1 -i bed.flac -filter_complex "
  [0:a]asplit=2[said][key];
  [1:a]aresample=48000,atrim=0:$seconds,volume=0.3,afade=t=in:d=0.3,afade=t=out:st=$(echo "$seconds - 0.04" | bc):d=0.04[bed];
  [bed][key]sidechaincompress=threshold=0.03:ratio=4:attack=15:release=350[under];
  [said][under]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-2:LRA=11,aresample=48000[out]" \
  -map 0:v -map "[out]" -c:v copy -c:a aac -b:a 192k phone.mp4
cp motion/as-is/as-is.mp4 as-is.mp4
