<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Exact work on footage and sound that exist

How to change, extend, label, composite, or check picture and sound that already exist, and join
generated pieces into one deliverable, with nothing moved by a frame or a sample. It is how the
work is done, never a way around what a skill has you ask the person first (a look, a voice, a
first cut).

- **A job keeps its files in a folder of its own** under the project folder (`work/NAME/`). The
  commands below write bare names, so start each `workspace` command with `cd work/NAME &&`, and
  save each script once in `work/NAME/tools/`.
- **Three things write outside that folder unless told.** `cutroom` takes every path from the
  project folder wherever it runs, and its sheets go to `sheets/` there: give it
  `--out work/NAME/sheets`. `audio_stems` writes `stems/` in the project folder under the file's
  own name. `selkies-modal-job` knows a job by its name. Where several pieces are made at once,
  name files and jobs by piece (`NAME-window.wav`), or two pieces write over each other.
- **The scripts carry 8-bit 4:2:0 limited-range picture of even size** (`pix_fmt` `yuv420p`,
  range `tv`), which most delivery footage is. Read `pix_fmt` first. For 10 bits, 4:2:2, a full
  range (`yuvj420p`, range `pc`), or an odd size, change the pipes' `-pix_fmt`, the bytes of a
  frame, and the array type before you run them. `same.py` refuses such a picture, and
  `splice.py` and `composite.py` an odd size or a full range, rather than convert it in silence.
- Placeholders are in capitals. Every command ran on 2026-12-16 on a synthetic clip of known
  cuts, frame numbers, and sound, on FFmpeg 6.1 with Python 3.13 and on the workspace's FFmpeg 8.0
  with Python 3.14; the numbers are what they measured, and differences are named.

## Look and map first

- **Map with the built-ins.** `cutroom sheet VIDEO --every 1 --out work/NAME/sheets` writes
  contact sheets and prints `scene_cuts`, `flashes`, `black`, and the level;
  `--start S --end E --every 0.5` reads a stretch closely; `cutroom words` gives what is said and
  when. Go coarse over everything, then fine.
- **Read a file's facts once** (`SRC` the file): the first command, each stream's `start_time`
  among them, then its sound decoded from the file's time 0 and counted, and its color `TAGS`
  (the fourth command). Trust `nb_read_frames`, which counts by decoding: a container's own
  `nb_frames` said 219 for a file that decoded to 184.
- **Look, knowing who sees it.** `preview` always shows the person a card, small among your steps
  with `step: true`, so its `caption` says what it shows in their terms; `look: true` hands you the
  picture (an image, four frames of a video, a waveform), at most 1280 px wide. Tile the frames
  you want to judge into one picture and look once (the fifth command: frames `F1` to `F4`).
  `library_look(tags)` shows the person nothing, for an entry only you need to see. Judge a
  small detail (an edge, a face, a line of text) on one frame cropped and enlarged (the last
  command: `F` the frame, `CW:CH:CX:CY`). A crop of a clip's own burned-in clock or counter,
  tiled the same way, reads which frames a run returned.

```bash
ffprobe -v error -count_frames -show_entries stream=index,codec_type,codec_name,width,height,pix_fmt,color_range,color_space,color_primaries,color_transfer,r_frame_rate,avg_frame_rate,nb_read_frames,sample_rate,channels,start_time -of json SRC
ffmpeg -v error -y -i SRC -map 0:a:0 -af aresample=first_pts=0 -c:a pcm_f32le sound.wav
python3 -c "import soundfile; print(soundfile.info('sound.wav').frames)"
ffprobe -v error -select_streams v:0 -show_entries stream=color_range,color_space,color_primaries,color_transfer -of default=nw=1 SRC | sed -e s/^color_range/range/ -e s/^color_space/colorspace/ -e s/^color_transfer/color_trc/ | sort | paste -sd:
ffmpeg -v error -y -i SRC -vf "select='eq(n,F1)+eq(n,F2)+eq(n,F3)+eq(n,F4)',scale=640:-2,tile=2x2" -frames:v 1 frames.png
ffmpeg -v error -y -i SRC -vf "select='eq(n,F)',crop=CW:CH:CX:CY,scale=iw*4:ih*4:flags=neighbor" -frames:v 1 crop.png
```

## Count in frames and samples, never in seconds

A rate is a fraction: read `r_frame_rate` (`24000/1001`), never its decimal, since a time written
with two decimals lands on a neighboring frame. Frame `n` starts at `n × den / num` seconds;
samples per frame (`SPF`) are `sample_rate × den / num`: 2,002 at 48 kHz and 24000/1001, 1,920 at
25, and 1,601.6 at 30000/1001, each boundary `round(n × 1601.6)`. A window of frames `A` to `B`
has samples `A × SPF` to `(B + 1) × SPF`. A decoded AAC track came back 576 samples longer than
what was encoded, so a piece's length is its frame count, never its sound's.

The arithmetic holds when sound and picture both start at 0. The decode above anchors the sound
there (`aresample=first_pts=0`, which left a sound that starts at 0 bit-identical): a copy whose
sound started 0.056 s in lost that gap in a plain decode, 2,688 samples and more than a frame,
and kept it as silence in this one. Where the picture's own `start_time` is not 0, add it × the
sample rate to every sample number (arithmetic; no such file was measured here).

## Cut exactly, keep every step lossless, encode once

Cut the picture by frame number into FFV1, the sound by sample from the decoded `sound.wav`
(`S0`, `S1` as above), and a model's input (the third command, below) by frame number too:

```bash
ffmpeg -v error -y -i SRC -vf "select='between(n,A,B)',setpts=N/FRAME_RATE/TB" -fps_mode passthrough -an -c:v ffv1 -level 3 window.mkv
ffmpeg -v error -y -i sound.wav -af "atrim=start_sample=S0:end_sample=S1,asetpts=PTS-STARTPTS" -c:a pcm_f32le window.wav
ffmpeg -v error -y -i SRC -vf "select='between(n,A,E)',setpts=N/FRAME_RATE/TB,setparams=TAGS" -fps_mode passthrough -an -c:v libx264 -preset slow -crf 10 -threads 2 -pix_fmt yuv420p -movflags +faststart model-input.mp4
```

The window came back as frames 131 to 312, plane for plane the source's, with its tags, and its
sound bit-identical to the same NumPy slice. Never cut with `-c copy`, which starts on a keyframe:
`-ss` before `-i` gave 219 frames that decoded to 184, and after `-i` it started 13 frames late.
Intermediates stay FFV1 and WAV; the only lossy encodes are a model's input and the final file.

**Color tags travel with the picture.** Tags say how a file's YUV is read (range, matrix,
primaries, transfer), and FFmpeg 7 and later convert between frames whose tags differ; 6.1 did not.
Read the source's `TAGS` first; an `unknown` is chosen once (`bt709` above 576 lines, `smpte170m`
at or under, `tv` range) and noted. The cut keeps the tags; a step that writes frames from a pipe
names them with `setparams=TAGS`, which changes no pixel, and every encode has it in front. On the
workspace's FFmpeg 8.0, an encode that named color only on its output, from a master piped
untagged, moved the picture (Y 3.2 levels brighter, 2.5 mean difference here, 3.7 to 13 on other
material) and wrote half its tags; 6.1 changed nothing, so it hid this. With `setparams`: 0.15.

## What a model gets, and what comes back

A model is for what code cannot draw: a change code makes exactly (a flat color, a crop, a
speed, a label) is made in code, the same on every frame. A model takes library tags, never
paths. `engine_import` writes an entry's media to
`library/TAG/NN-NAME` in the project folder (the tag without `@`; every media the entry holds,
numbered from the oldest, so keep one run to an entry) and answers with the paths.

```text
library_keep(engine_id="workspace", path="work/NAME/model-input.mp4", save_to={"section": "Inputs", "name": "Shot 3 in", "tag": "@shot3-in"})
fal_run(endpoint="ENDPOINT", input={...}, references={"FIELD": ["@shot3-in"]}, save_to={"section": "Runs", "name": "Shot 3 run 1", "tag": "@shot3-r1"})
engine_import(engine_id="workspace", tags=["@shot3-r1"])
```

`ENDPOINT` comes from `fal_models`; `fal_model` names `FIELD`, lengths, sizes, rates, and
reference counts. In `generate_image` and `generate_video` you write tags in the prompt and the
tool names them to the model; `fal_run` sends `input` as written, its prompt naming inputs the
endpoint's way, as `fal_model` shows. `media_edit` with `instruction_edit` runs one model on 2 to
10 seconds; any other endpoint is `fal_run` ("Good current choices" in
[generation.md](generation.md) notes which video-edit endpoints kept time when measured).

- **The input starts on a cut.** Where the shot goes on, it runs a few frames past the last frame
  you need (`E`), so the frames you keep are not its last; where the next frame is another shot,
  it ends on the cut, and its last frame may come back missing or doubled. At CRF 10 it read
  59 dB against the lossless window. Send only the shots that need the change: every shot sent
  is a shot the model can redraw.
- **The result is probed, never assumed**: size, rate, and count can differ (183 frames at 24 fps
  for 182). Scale it as you read it; map it by frame index once `offsets.py` measured it.
- **References**: crops of the real material (the crop command, kept with `library_keep`; a whole
  frame is `video_frame`, whose `at` is in seconds: the middle of frame `n`,
  `(n + 0.5) × den / num`), then style frames, each named for what it controls. A result the
  person approved is the reference for the next piece, so pieces made apart look alike. **One
  change per prompt, then everything that stays**: camera, timing, every cut, faces, background,
  light, and what is in step with the sound.
- **A model is chosen by measuring**: on one clip, models ranged from every frame in place to
  changed timing and faces. The job's first run is always measured, and a run that failed its
  check is never made again as it was; running several models to compare is proposed to the
  person in a line first.

## Check every run before you build on it

`offsets.py` reads the Y plane of both files at 160x90, prints each one's cuts, and per shot how
many frames late the run is and the mean difference at -1, 0, and +1 against the source (`X:Y:W:H`
an optional region, as fractions). It holds every frame it read (58 KB each): give it a window
and its run, not a whole film. A file given as both prints that file's cuts.

```python
# python3 offsets.py SOURCE RUN [X:Y:W:H]: both files' cuts, and per shot how many frames late RUN is
import collections, itertools, subprocess, sys
import numpy as np
FAR = 6                # frames searched either way: a shot that reads +FAR or -FAR may be further off
def frames(path, box):
    crop = "crop=iw*{2}:ih*{3}:iw*{0}:ih*{1},".format(*box.split(":")) if box else ""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", crop + "scale=160:90:flags=area",
                          "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    while len(b := p.stdout.read(160 * 135)) == 160 * 135:
        yield np.frombuffer(b, np.uint8)[:160 * 90].astype(np.float32)      # Y only: never read through gray
def cuts(f):           # a new shot: a change three times the local median, and above 2 levels
    d = np.array([0.0] + [np.abs(y - x).mean() for x, y in zip(f, f[1:])])
    return [i for i in range(1, len(d)) if d[i] > 2 and d[i] > 3 * np.median(d[max(1, i - 8):i + 9])]
src, run = (list(frames(path, (sys.argv[3:] or [""])[0])) for path in sys.argv[1:3])
if not src or not run:
    sys.exit(f"source {len(src)} frames, run {len(run)} frames: nothing to compare")
print(f"source {len(src)} frames, cuts {cuts(src)}; run {len(run)} frames, cuts {cuts(run)}")
bounds = [0] + cuts(src) + [len(run)]
for a, b in zip(bounds, bounds[1:]):
    per, mad = [], {k: [] for k in (-1, 0, 1)}
    for j in range(a, min(b, len(run))):
        near = sorted(range(-FAR, FAR + 1), key=abs)                         # 0 first: a tie is no shift
        diff = {k: np.abs(run[j] - src[j - k]).mean() for k in near if 0 <= j - k < len(src)}
        still = max(diff.values()) - min(diff.values()) < 0.1               # nothing moves: no shift can be told
        per.append("still" if still else min(diff, key=diff.get))           # k > 0: k frames late; k < 0: early
        for k in mad:
            mad[k] += [diff[k]] if k in diff and a + 3 <= j < b - 3 else []
    summary = "  ".join(f"at {k:+d}: diff {np.mean(v):.2f}" for k, v in mad.items() if v)
    late = dict(collections.Counter(per)) or "nothing, the run ends before this shot"
    print(f"frames {a}-{b - 1}: late by {late}  {summary}")
    spans = [(k, len(list(g))) for k, g in itertools.groupby(per)]
    if 1 < len(spans) <= 8:                                                  # the shift changes inside the shot: where
        first = itertools.accumulate([a] + [n for _, n in spans])
        print("  " + ", ".join(f"from frame {f}: {k}" for f, (k, _) in zip(first, spans)))
```

Every shot must read `late by {0: ...}` and the cuts must equal the source's. A negative number
is early, and the number is the `offset` `splice.py` takes to put that run back in step. `still`
counts frames where nothing moves, so no shift can be told (a still picture against itself read
`{'still': 60}`); a shot that reads 6 either way is at the edge of the search and may be further
off. A run with a frame repeated read what its burned-in numbers said (`{0: 62, 1: 1}`, then
`{1: 54}`), and where the shift changes inside a shot a second line says from which frame
(`from frame 66: 0, from frame 128: 1`). A region the change must not touch differed by 0.4 to
1.7 (of 255), the edit by 9 to 46.

- **Trust the count, and measure where the picture moves.** On a background that barely moved,
  from a model that redrew its grain, the means at -1, 0, and +1 read 2.2, 2.0, and 2.0, while
  the count still read the run one frame late (`{1: 94}`). Where the count scatters, crop to
  what moves (`X:Y:W:H`), or match the moving thing's position frame by frame.
- **Tune thresholds on the material** and confirm by looking: a cut between two dark shots
  scored 0.051 on FFmpeg's scene score (0.049 for motion; `cutroom sheet` uses 0.3), while this
  rule found every cut at ratios 3 to 6. Inside a small crop it also calls a blinking detail a
  cut.
- **Cap the attempts**: change the prompt or the input between runs, and after about three runs
  of one clip, change the approach (another model, a shorter input, one shot at a time, a mask)
  rather than run it again.

## Take the best of several runs, shot by shot

Join whole frames of runs and the source only at hard cuts: inside a shot two runs differ in
texture, and the join shows. The spec is JSON: `width`, `height`, `rate`, `tags` (the source's
`TAGS`), and `shots`. `offset` reads an input that many frames later (negative: earlier), which
puts a run that is late or early back in step; `hold` repeats the last frame of an input one
frame short, and a shorter one is refused. Shots from two runs and the source gave 182 frames in
order, the same cuts, the source's shot bit-identical. The master it writes has no sound.

```python
# python3 splice.py SPEC.json OUT.mkv: a picture assembled shot by shot from several inputs, frame by frame
import json, subprocess, sys
spec = json.load(open(sys.argv[1]))
W, H, rate, tags = spec["width"], spec["height"], spec["rate"], spec["tags"]   # tags: the source's, for setparams
if W % 2 or H % 2 or "range=pc" in tags:
    sys.exit("splice.py carries 8-bit 4:2:0 limited-range frames of even size: change its pipes for anything else")
def frames(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={W}:{H}:flags=lanczos", "-fps_mode",
                          "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    try:
        while len(b := p.stdout.read(W * H * 3 // 2)) == W * H * 3 // 2:
            yield b
    finally:
        p.kill()
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}",
                        "-r", rate, "-i", "-", "-vf", f"setparams={tags}", "-c:v", "ffv1", "-level", "3", sys.argv[2]],
                       stdin=subprocess.PIPE)
for shot in spec["shots"]:     # {"input", "first", "last", "offset": frames later in that input (negative: earlier), "hold": true}
    lo, hi = shot["first"] + shot.get("offset", 0), shot["last"] + shot.get("offset", 0)
    n, last = 0, b""
    for k, b in zip(range(hi + 1), frames(shot["input"])):                # one frame held at a time
        if k >= lo:
            enc.stdin.write(b)
            n, last = n + 1, b
    short = hi - lo + 1 - n
    if short and not (shot.get("hold") and short == 1 and last):
        enc.kill()
        sys.exit(f"{shot['input']} is {short} frames short for frames {shot['first']}-{shot['last']}: the output is not whole")
    enc.stdin.write(last * short)
enc.stdin.close(), sys.exit(enc.wait())
```

## Generated pixels only where they are needed

Everything outside the change stays the original: a feathered mask (a gray PNG, 0 where the
original stays) lays the generated region over it, and a small face can be generated on an
enlarged crop and scaled back. `composite.py` streams a frame at a time, sound muxed in (`SOUND`
`-` writes the picture alone, for a stretch that is spliced afterwards): every sample where the
mask was 0 came out identical, the sound too. It peaked at 53 MB on 6.1 and 233 MB on the
workspace, where numpy and cv2 alone load 223 MB: count 250 MB a script.

```python
# python3 composite.py ORIGINAL OTHER ALPHA RATE TAGS SOUND OUT.mkv [START FRAMES]: OTHER over ORIGINAL where ALPHA says
import glob, subprocess, sys
import cv2, numpy as np
orig, other, alpha_in, rate, tags, sound, out = sys.argv[1:8]
start, ramp = map(int, (sys.argv[8:10] + ["0", "0"])[:2])           # OTHER shows from frame START, fading in over FRAMES
alphas = sorted(glob.glob(alpha_in + "/*.png")) or [alpha_in]     # a folder holds one alpha picture per frame
def alpha(n):          # 0 keeps the original exactly: a gray mask, or a card's own alpha
    a = cv2.imread(alphas[min(n, len(alphas) - 1)], cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    return a[..., 3] if a.ndim == 3 else a
H, W = alpha(0).shape
if W % 2 or H % 2 or "range=pc" in tags:
    sys.exit("composite.py carries 8-bit 4:2:0 limited-range frames of even size: change its pipes for anything else")
matrix = "bt709" if "colorspace=bt709" in tags else "bt601"
def frames(path):
    still = path.endswith(".png")      # a picture is RGB: it becomes YUV by the footage's matrix, or its colors shift
    scale = f"scale={W}:{H}:flags=lanczos" + f":out_color_matrix={matrix}:out_range=tv" * still
    p = subprocess.Popen(["ffmpeg", "-v", "error", *["-loop", "1"] * still, "-i", path, "-vf", scale, "-fps_mode",
                          "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    try:
        while len(b := p.stdout.read(W * H * 3 // 2)) == W * H * 3 // 2:
            yield np.frombuffer(b, np.uint8)
    finally:
        p.kill()
track = [] if sound == "-" else ["-i", sound, "-map", "0:v", "-map", "1:a", "-c:a", "copy"]    # SOUND "-": picture alone
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}",
                        "-r", rate, "-i", "-", *track, "-vf", f"setparams={tags}", "-c:v", "ffv1", "-level", "3", out],
                       stdin=subprocess.PIPE)
for n, (o, g) in enumerate(zip(frames(orig), frames(other))):
    a = alpha(n) * (0.0 if n < start else min(1.0, (n - start + 1) / ramp) if ramp else 1.0)
    half = cv2.resize(a, (W // 2, H // 2), interpolation=cv2.INTER_AREA).ravel()      # the chroma planes' alpha
    al = np.concatenate([a.ravel(), half, half])                                       # Y, U, V
    enc.stdin.write(np.where(al > 0, np.rint(o + al * (g.astype(np.float32) - o)), o).astype(np.uint8).tobytes())
enc.stdin.close(), sys.exit(enc.wait())
```

- **A mask for something that moves** is a folder of PNGs, one per frame, made from the source:
  a key on its color, or the difference between the run and the source, grown a few pixels and
  blurred. Where neither separates it, look for a matting model with `fal_models`. Under such a
  mask everything around the change is the source, so runs may be joined inside a shot: put a
  run back in step with `splice.py` first (its `offset`; one frame of another run fills a frame
  a run lost), then composite that.
- **Labels, cards, and wipes are drawn, never generated**: a model draws them differently on
  every frame. A card is a transparent PNG drawn with Pillow (`ImageDraw.rounded_rectangle`,
  `.text`; on the workspace's Pillow 11.3 too), given as `OTHER` and `ALPHA`. `START` is the
  frame it appears on and `FRAMES` its fade in: with `FRAMES` 12 its opacity rose by 1/12 a
  frame, and nothing outside it changed. To end it on a frame, composite that stretch alone and
  splice. A wipe is a folder of gray PNGs, one per frame, eased by `u * u * (3 - 2 * u)`. A
  styled sign or a logo is a picture, the person's own or one `generate_image` made, laid on
  the same way. A picture is RGB, and `composite.py` turns it to YUV by the footage's matrix
  (BT.709 where `TAGS` say so, else BT.601): with no matrix named, a red of (230, 30, 40) came
  back (247, 50, 38) on BT.709 footage and a green of (20, 200, 60) came back (7, 175, 56);
  with it, every color returned within 1.

**Pipe the source's own pixel format.** The untouched clip through a pipe and back, on both
FFmpegs: `yuv420p` identical; `yuv444p` 0.008 mean difference; `rgb24` 1.66 (dark scenes 0.95
levels darker), 0.66 and still 1.00 darker with BT.709 named both ways, and 0.007 only with
`flags=bicubic+accurate_rnd+full_chroma_int` added to both `scale`s. On new footage, run the
untouched round trip once (the first command under the final encode, `PIXFMT` the pipe's) and
compare it with `same.py`: 480 of 480 frames identical.

## One final encode, with the original sound

Sound meant to stay is cut from the original by samples, the piece's frames × `SPF` of them
(what a decode holds past that is the codec's padding), and encoded once, at the end (`SOUND`
below, a WAV, or the master itself where it carries the sound).
Where new sound replaces a stretch, fade each side of each join in NumPy (sine-squared over 240
samples): the largest step fell from 0.26 to 0.05, and every sample outside the fades stayed
identical. `audio_stems` splits a recording into dialogue and effects, and music with
`music: true`. The final encode carries the tags, puts its index first, names threads, and ends
on its frames (`SECONDS` = `FRAMES × den / num`): picture and sound ended 0.1 ms apart.

```bash
ffmpeg -v error -i SRC -f rawvideo -pix_fmt PIXFMT - | ffmpeg -v error -y -f rawvideo -pix_fmt PIXFMT -s SIZE -r RATE -i - -vf setparams=TAGS -pix_fmt yuv420p -c:v ffv1 -level 3 roundtrip.mkv
ffmpeg -v error -y -i LOSSLESS -i SOUND -map 0:v -map 1:a -vf setparams=TAGS -c:v libx264 -preset slow -crf 14 -threads 2 -pix_fmt yuv420p -frames:v FRAMES -t SECONDS -c:a aac -b:a 320k -ar 48000 -movflags +faststart final.mp4
```

## Check by measurement, then by eye, then check the checker

- **Facts against a spec**: the facts command, then
  `cutroom check FINISHED --size WxH --fps RATE --any-length`, which also wants sound, listens
  for swearing, takes a rate within one of `RATE` (the exact rate is the facts command's), and
  holds loudness to a post's -17 to -13 LUFS: a piece that keeps its source's sound can fail
  that line honestly. `cutroom inspect FINISHED --size WxH --fps RATE` prints scene changes,
  freezes, black, and quiet stretches as JSON.
- **Picture against its master**: `same.py ONE TWO` compares both by index at `ONE`'s size, and
  says so when nothing was compared or the lengths differ. The final read 0.15 mean difference,
  Y shift -0.01, and 55 dB on both FFmpegs.
- **Against the source**: `offsets.py SOURCE FINISHED X:Y:W:H` on a region the edit left alone
  and something moves in: the same cuts, and 0 clearly the best (0.06 to 0.21 against 1.0 to 3.1
  at -1 and +1).
- **Sound**: `lag.py` says per second how many samples late the finished sound is and how alike
  (`r`): the final read `+0` with `r` from 0.9998, a planted lag of 37 `+37`. Then look, with
  `cutroom sheet FINISHED --at ...` around each join, and crops.

```python
# python3 same.py ONE TWO: two pictures compared plane for plane, frame by frame by index, at ONE's size
import itertools, subprocess, sys
import numpy as np
def size(path):        # refuse what the pipe would convert without a word: 10 bits, 4:2:2, full range, an odd size
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,pix_fmt,color_range", "-of", "default=nw=1", path], capture_output=True, text=True).stdout
    f = dict(line.split("=", 1) for line in out.split())
    if f.get("pix_fmt") != "yuv420p" or f.get("color_range") == "pc" or int(f["width"]) % 2 or int(f["height"]) % 2:
        sys.exit(f"{path}: {f or 'no picture'}. same.py reads 8-bit 4:2:0 limited range of even size: change its pipe first")
    return int(f["width"]), int(f["height"])
(w, h), _ = size(sys.argv[1]), size(sys.argv[2])
def frames(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}", "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    while len(b := p.stdout.read(w * h * 3 // 2)) == w * h * 3 // 2:
        yield np.frombuffer(b, np.uint8).astype(np.int32)
n, same, sq, ab, dy = [0, 0], 0, 0.0, 0.0, 0.0
for a, b in itertools.zip_longest(frames(sys.argv[1]), frames(sys.argv[2])):
    n[0], n[1] = n[0] + (a is not None), n[1] + (b is not None)
    if a is not None and b is not None:
        d = b - a
        same, sq, ab, dy = same + (not d.any()), sq + (d * d).mean(), ab + np.abs(d).mean(), dy + d[:w * h].mean()
k = min(n)
if not k:
    sys.exit(f"frames {n[0]} and {n[1]}: nothing was compared")
psnr = "inf" if sq == 0 else f"{10 * np.log10(255 ** 2 * k / sq):.2f}"
print(f"frames {n[0]} and {n[1]}, identical {same}, mean |diff| {ab / k:.3f}, Y shift {dy / k:+.3f}, PSNR {psnr} dB")
sys.exit("the two differ in length" if n[0] != n[1] else 0)
```

```python
# python3 lag.py SOURCE FINISHED [SECONDS] [MOST]: per stretch, how many samples late the finished sound is
import subprocess, sys
import numpy as np
from scipy import signal
a, b = (np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-ac", "1", "-ar", "48000",
          "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32) for path in sys.argv[1:3])
step, most = int(48000 * float((sys.argv[3:] or [1])[0])), int((sys.argv[4:] or [4800])[0])
print(f"{len(a)} source samples, {len(b)} finished samples")
for s in range(most, min(len(a), len(b)) - step - most + 1, step):
    lag = int(np.argmax(signal.correlate(b[s - most:s + step + most], a[s:s + step], mode="valid", method="fft"))) - most
    r = np.corrcoef(a[s:s + step], b[s + lag:s + lag + step])[0, 1]
    print(f"{s / 48000:7.2f} s  late by {lag:+d} samples  r {r:.4f}" + "  AT THE EDGE OF THE SEARCH" * (abs(lag) == most))
```

**Never measure through a conversion, and confirm a failure by hand.** Checkers are code, and
these read wrong on pictures and sound that were right:

- Reading frames as `-pix_fmt gray` converts, on 8.0 by the tags too: `offsets.py` read that way
  put the finished file up to three frames late, differing by 1.4 to 4.8 where the truth was
  under 0.25, until it read the Y plane.
- `psnr` read two copies of the same frames, one tagged and one not, at 40.6 dB on 8.0 (6.1:
  `inf`), and passed an encode that had moved the picture, its own conversion undoing the
  encode's. Compare planes by index with `same.py`, and give `psnr` the same `setparams=TAGS` on
  both inputs. (Sameness and timing are measured on the planes; what color a thing is, you read
  in RGB.)
- `lag.py` told to search 16 samples on a file 37 late reported -16 to +16, and now marks a lag
  at the edge of its search. On sound that repeats (a steady tone, a loop) every shift by a
  whole period matches: a tone against its own encode, in step, read `-3200`, `+1600`, and
  `+4800` with `r 1.0000`. Check such sound where it starts or ends: over that second, the
  shift with the smallest mean difference between the two is the lag (a copy made 144 samples
  late read 144 there, and an encode in step read 0).

## Notes, and saying what is not perfect

Keep `notes.md` in the job's folder from the first step: windows chosen and rejected and why, runs
(input, model, settings, result, verdict), measurements, and what is weak and where; beside each
run a `RUN.json` with its input's SHA-256, the model, the prompt, and the settings. Before a
generation, look for that file: when all of them match, the run exists, and is not made again.
Tell the person what is not perfect and when, in their terms ("at 0:07 the hand blurs").

## Splitting the job across subagents

"Delegating to subagents" in the studio skill holds the rules. A piece that needs the shell, the
models, and looking together goes to the `maker` subagent, one per piece, its brief giving its
folder and tags, the inputs exactly, the shared spec file (format, rate, size, `TAGS`, naming,
windows by frame number), done as numbers, and its generation runs; it keeps `notes.md` and
reports what it made, measured, ran, left weak, and could not do. Measure what returns yourself,
by another route than the worker's (where it used `same.py`, a count of the frames, `psnr` with
`setparams=TAGS` on both inputs, and your own look at each join): one script run twice shares
its mistakes.

The makers share your one workspace, which is small. `nproc` and `free` report the host (18 CPUs
there), not the workspace: give a tool its threads (x264 `-threads 2`, as here), run a heavy
render as a job (`selkies-modal-job start NAME -- COMMAND`), one at a time, and run about two
makers at once, the rest in a second wave.

## Delivering

A finished piece reaches the person as the studio skill's "Keeping the person informed" says, a
card and then a short paragraph; keep each deliverable with `library_keep`. One file of several is
stored as it is (`zip -0 -q -j OUT.zip FILES`): deflating saved 2.2 %. A file over the deployment's
limit, which `library_keep`'s refusal names, is not kept: say so, keep the master in the project
folder, and offer what fits (`cutroom fit MASTER OUT --mb N` encodes a video again to a size:
0.5 MB asked gave 460 KB; or parts cut at shots).

## People and brands

A real person's face or voice is changed (lip sync, dubbing, a voice changed, a face replaced)
only once the person said permission was given, whichever tool or command would do it. Lip sync,
dubbing, and a voice change go through `media_edit`, which holds that word as `confirmed: true`,
never through `fal_run` or a command of your own; a voice made from a person's recording is
`own-voice.md`'s. A real brand's mark is never drawn from memory: use the person's material, or
invent one and say so.
