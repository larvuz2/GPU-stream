# Animated short examples

One shot of an animated short, made with the animated short skill (`moody/skills/animated-short`): a
living x-ray of a swimming shark with callout lines, the cutaway kind its `references/cutaway.md`
describes. The rendered video is in `moody/web/public/media/animated-short/`, at 720x1280 for the web,
with a poster (`NAME-poster.webp`); this folder keeps what it was made from:

- `run.json`: every step in the order made, with the model, the exact prompt and settings, how long it
  took, the seed where the model reports one, and the file it saved: two hero keyframes (the second
  turns the shark to face right and fixes its skull and spine), a cutout of the shark, a 480p draft of
  the motion, the 720p final, the callouts drawn over it, and the poster.
- `inputs/`: the request each model call was sent, as sent; `file:NAME` stands for the local picture
  that was uploaded with it.

The keyframes, the cutout, and the takes are not kept here, so the shot cannot be rebuilt from this
folder alone: the calls make them again, though not frame for frame.

| Folder | Subject | Length |
| --- | --- | --- |
| `xray-shark` | A shark seen through glass skin: its cartilage skeleton, gill arches, liver, and heart, with three callouts | 6.0 s |

## What the picture and the sound are made of

The shark and the water are generated: no footage, photographs, or stock images. The look was fixed in a
still (`fal-ai/nano-banana-pro`), and the motion and its underwater sound were made from that still
(`bytedance/seedance-2.5/image-to-video`, sound on, no music or voice). The callouts, a 2 px white line
drawn on over half a second and a label faded in after it, were drawn over the take with Pillow and
FFmpeg by the script in the skill's `references/cutaway.md`. The web copy raises the take's quiet sound by
10.5 dB, to -16.4 LUFS integrated, near the other examples.

## Facts

The three callouts are textbook shark anatomy: a shark's skeleton is cartilage, not bone; most sharks,
the kind drawn here among them, have five gill arches on each side; and a large oily liver, most of the
belly, keeps a shark from sinking, since it has no swim bladder.
