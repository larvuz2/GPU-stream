#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# `sh narrated.sh V13`, V14 to V19, or V43: mix a narrated card again from the Motion designer's draft, whose picture is kept and whose
# sound is replaced by the rebuilt voice, the bed, and the cues that `<card>.py`, or else `story.py`, writes from the voice's
# word times.
# Needs `python3 moody/sprint/tools/setup.py` and a fetched origin/claude/sprint-04-motion-designer.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
card="$1"
script=$(echo "$card" | tr V v).py
from="${2:-origin/claude/sprint-04-motion-designer}"
python=/opt/moody-tools/bin/python
dir=moody/sprint/work/04-motion-designer
git -C "$repo" show "$from:$dir/media/$card.mp4" > "$work/draft.mp4"
for file in script.txt speed voice-name; do git -C "$repo" show "$from:$dir/motion/$card/$file" > "$work/$file"; done
speak="$repo/moody/sprint/tools/say.py"
if git -C "$repo" cat-file -e "$from:$dir/motion/$card/read-aloud" 2>/dev/null; then
    git -C "$repo" show "$from:$dir/read_aloud.py" > "$work/read_aloud.py"
    speak="$work/read_aloud.py"
fi
"$python" "$speak" "$work/script.txt" --out "$work/voice" \
    --voice "$(cat "$work/voice-name")" --speed "$(cat "$work/speed")" --gap 0.14
if git -C "$repo" cat-file -e "$from:$dir/motion/$card/pause" 2>/dev/null; then
    git -C "$repo" show "$from:$dir/motion/$card/pause" > "$work/pause"
    git -C "$repo" show "$from:$dir/pause.py" > "$work/pause.py"
    "$python" "$work/pause.py" "$work"
fi
if [ -f "$here/$script" ]; then
    "$python" "$here/$script" "$work/voice.motion.json" "$work"
else
    "$python" "$here/story.py" "$card" "$work/voice.motion.json" "$work"
fi
"$python" "$here/mix.py" --video "$work/draft.mp4" --track "$work/bed.flac" --voice "$work/voice.wav" \
    --cues "$work/cues.json" --fade-out 0.12 --out "$here/../media/$card.mp4"
rm -r "$work"
