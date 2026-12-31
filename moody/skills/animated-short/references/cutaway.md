<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Cutaway and x-ray explainers

A thing shown from the inside: a living animal through glass skin, a machine with its casing
cut away, a building sliced open, a product exploded into its parts and put back together. The
viewer learns by seeing what is normally hidden, so the inside is the hero and everything else
is quiet around it.

## The look, in words

- **Subject**: clean semi-gloss 3D, like a museum model come alive. A see-through shell (pale
  glass, a soft x-ray glow, or a cut plane with a flat colored face) and the inside parts in
  clear, distinct colors, each named with its hex value.
- **Backdrop**: one quiet field with no floor, a smooth gradient in one hue (deep water
  `#06283D` to `#020B14`, a studio cyan `#38BDF8`, a graphite `#14161A`), a few soft
  out-of-focus specks at most.
- **Light**: a rim along the top of the subject in a cool tint, soft fill from below; nothing
  dramatic that hides a part.
- **Frame**: the subject in side view or three-quarter view, filling the width, with empty
  space above and below for callouts.

## Accuracy first

An explainer that shows the wrong inside teaches the wrong thing. Before the hero keyframe,
check what the inside really holds (the `research` subagent for anything you are not sure of),
and name each part in the prompt with where it sits: "five curved gill arches behind the head",
"a large liver filling most of the belly". Look at the keyframe for each one; where the model
drew what the subject does not have (a rib cage in a shark, a bony skull where the skull is
cartilage), say so in the prompt first and make it again.

## Making it

The inside is what pays, so it is seen within three seconds: the first frame already shows it, as
the shark's does, or the shell clears, the casing lifts, or the cut opens at once, on a sound. In a
piece longer than one shot, one part then does something every five to eight seconds (a valve snaps,
a gear catches, the heart races), and the question it opened with ("how does it never sink?") is
answered last.

- **One shot of up to 30 seconds**: from its first frame, the hero keyframe. The subject swims,
  breathes, turns its gears, or opens in place while the camera travels with it.
- **An exploded product, apart then together**: from its first and last frames, the parts
  floating apart and the finished object, the same camera and backdrop in both.
- **Several views of one subject**: from references (the subject's cutout, a turnaround, the
  hero for the look), each view a timed beat, or each a take of its own cut in the Cut Room.

## The worked example: a living x-ray shark, 6 seconds

Made with these calls, in this order: the hero keyframe (twice; the first faced the wrong way),
one cutout to check the shark held its glass skin alone, a 480p draft, and the 720p final, then
callouts drawn over it.

The hero keyframe:

```text
Vertical 3D educational cutaway render, one living x-ray shot. A single large shark in exact side view swims
across the middle of the frame with its head on the RIGHT side of the frame and its tail on the LEFT, its whole
body from snout to tail tip inside the frame with clear empty space above and below it. Its skin is a thin
translucent glass shell in pale cyan, so the inside is plainly seen: the cartilage skeleton glowing soft white
#F4F8FF (the jaws with rows of teeth, the skull as a smooth rounded cartilage case with no bony eye socket, the
long spine of vertebrae running without a break up into the upper lobe of the tail, five curved gill arches behind
the head, the rays inside the fins), a large liver in warm amber #F2A541 filling most of the belly, a small red
heart #E0484F low behind the gills, the stomach as a pale sac beneath the spine. Backdrop: open water, a smooth
gradient from deep teal #06283D at the top to near-black #020B14 at the bottom, a few soft out-of-focus specks, no
seabed, nothing else in frame. A cool cyan rim light #7FE3FF along the top of the body, soft fill from below.
Clean, clinical, semi-gloss 3D shaders, the shark in sharp focus. No text, no letters, no labels, no arrows, no
lines, no logos, no watermark.
```

The take, from its first frame, 6 seconds, drafted at 480p and finished at 720p:

```text
The video opens exactly on the start picture and keeps its look for all six seconds.
0-2 s: The glass shark swims steadily forward, head right, its tail sweeping slowly from side to side; the five
gill arches behind its head flex as water passes through them.
2-4 s: With each tail stroke the spine bends in a gentle wave from head to tail; the jaw parts slightly and closes;
the pectoral fins tilt a little.
4-6 s: The same steady swim; a few soft specks drift past from right to left, showing it moves through the water.
Where: the shark stays in the middle of the frame in side view, at the same size, from the first frame to the last.
Camera: one move only: the camera travels alongside the shark at its speed, so the shark holds its place in the
frame. No zoom, no cut.
Look: as the start picture: translucent pale-cyan glass skin, the cartilage skeleton glowing soft white, the amber
liver, the small red heart, deep teal water fading to black below, a cyan rim light on the back.
Sound: a deep underwater hush and a soft slow whoosh with each tail stroke. No music, no voice.
Constraints: one continuous shot with no cuts. The skeleton and the organs stay inside the body and keep their
shapes and colors. The shark does not turn toward or away from the camera. No text, no labels, no lines, no
subtitles, no logos, no watermark.
```

A new cutaway keeps this shape and adds what the standard asks around the subject: something
drifting in front of it and behind it at its own pace, and light moving over the shell (the
`cinematic` skill's `references/shot-writing.md`).

What came back: the shark held its place and its look for all six seconds, with gentle motion
in the tail, the gills, and the jaw. What the model still got wrong: the spine runs into the
lower lobe of the tail rather than the upper, and the gill arches read a little like ribs.

## Callouts

Thin white lines from a part to a short plain label, drawn in code over the final, never by
the model. A cutaway's subject holds its place, so the lines can stay where they are; where the
subject travels, make the take hold it in place, or keep callouts to the moments it rests.

1. **Find the points.** Take the final's first frame with `video_frame(tag="@shark-draft",
   at="first", save_to=...)` and read where each part is in it, in pixels of the delivery size:
   set the script's `W` and `H` to it (1080x1920 for a vertical 1080p final; the numbers below are
   for 720x1280). Check them on a later frame the same way.
2. **Three labels at most**, two or three words each, in the empty space above and below the
   subject, never over it. Each callout draws its line on, then its label fades in, a second
   after the one before.
3. **Draw them on your workspace** (`workspace`), from the library's file of the final, with
   this script saved as `callouts.py` in the project folder; edit `CALLOUTS` for the piece:

```python
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont

source, target = sys.argv[1:3]
W, H, FPS = 720, 1280, 24
try:
    FONT = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 27)
except OSError:
    FONT = ImageFont.load_default(size=27)
# start second, the path from the part outward (the first point is the part), the label, the side the label sits on
CALLOUTS = [
    (0.4, [(282, 629), (282, 452), (60, 452)], "Cartilage skeleton", "left"),
    (1.4, [(481, 639), (481, 452), (660, 452)], "Five gill arches", "right"),
    (2.4, [(362, 688), (362, 872), (120, 872)], "Oily liver", "left"),
]
DRAW, FADE = 0.5, 0.3


def partial(points, share):
    lengths = [abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(points, points[1:])]
    left, out = share * sum(lengths), [points[0]]
    for (a, b), length in zip(zip(points, points[1:]), lengths):
        if left >= length:
            out.append(b)
            left -= length
            continue
        t = left / length if length else 0
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        break
    return out


def overlay(second):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for start, points, label, side in CALLOUTS:
        if second < start:
            continue
        x, y = points[0]
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(255, 255, 255, 235), width=2)
        line = partial(points, min(1.0, (second - start) / DRAW))
        draw.line([(px + 1, py + 1) for px, py in line], fill=(0, 0, 0, 90), width=2)
        draw.line(line, fill=(255, 255, 255, 235), width=2)
        alpha = max(0.0, min(1.0, (second - start - DRAW) / FADE))
        if alpha > 0:
            end_x, end_y = points[-1]
            box = draw.textbbox((0, 0), label, font=FONT)
            left = end_x if side == "left" else end_x - (box[2] - box[0])
            draw.text((left + 1, end_y - 37), label, font=FONT, fill=(0, 0, 0, int(110 * alpha)))
            draw.text((left, end_y - 38), label, font=FONT, fill=(255, 255, 255, int(255 * alpha)))
    return layer


fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
decode = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", source, "-vf", fit, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
encode = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", source, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", target], stdin=subprocess.PIPE)
frame = 0
while chunk := decode.stdout.read(W * H * 3):
    picture = Image.frombytes("RGB", (W, H), chunk).convert("RGBA")
    picture.alpha_composite(overlay(frame / FPS))
    encode.stdin.write(picture.convert("RGB").tobytes())
    frame += 1
encode.stdin.close()
encode.wait()
```

```text
engine_import(engine_id="workspace", tags=["@shark-draft"])
workspace("f=$(ls library/shark-draft/* | tail -1) && mkdir -p exports && python3 callouts.py \"$f\" exports/shark-callouts.mp4")
library_keep(engine_id="workspace", path="exports/shark-callouts.mp4",
  save_to={"section": "Finals", "name": "Shark x-ray, with callouts", "tag": "@shark-callouts"})
show_ui(title="Shark x-ray, with callouts", components={"type": "video", "src": "final"}, media=[{"name": "final", "engine_id": "workspace", "path": "exports/shark-callouts.mp4"}])
```

It fits the take to exactly `W` by `H` on the way, keeps its sound, and opens on the clean first
frame, since the first line starts at 0.4 seconds. Six seconds took about 7 seconds to draw.
