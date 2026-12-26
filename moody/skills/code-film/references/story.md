<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A story of your own, and a vertical film

Read this when the film is for a phone, is longer than six seconds, or tells something the study
does not: someone arrives, something goes wrong, it ends. The look stays the study's
([adapting.md](adapting.md)); the clock, the camera, and the actor are yours.

## Vertical is drawn, not cropped

`cutroom codefilm` draws 16:9 (unless its `render` lists a `--height`), but a study's own program takes a width and a height. Of 24
studies tried at random 23 built, and all 23 drew one frame at 288 by 512 as a whole vertical picture. Proof
yours before you count on it. Draw it with `draw.py` below; a crop of a wide film loses its sides.

In most of those the camera was fitted to the **width**: a vertical frame showed the same things across,
small, with new space above and below them. Three things follow, and one still shows all:

1. **The subject is a thin band.** Lengthen the lens by 1.6 to 1.9 times, or bring the camera closer,
   until the subject fills at least half the width in its main moment.
2. **The foot of the frame is empty.** Move the horizon down to about two thirds of the height, or raise the camera
   a little, so the ground is a third of the picture and holds a reflection, a shadow, or the path.
3. **The set ends in sight**: a wall's top edge, a bare floor, flat sky. It was plain in about a third of the 23. Continue it, or frame it out.

In the wet street (503) that is one line of `city.hpp`: `horiz=.534f, lens=.796f, eyeY=.63f` became `horiz=.66f, lens=1.45f,
eyeY=.9f`, and the tram went from a fifth of the width to two thirds. In other studies look for `focal`,
`fov`, `aim(`, `eye`, or `view(` (style 4's takes the width of the world it shows). Constants fitted to the frame (`.28f*H`) can need the same shift: look for a light or fog that
stops at a straight line.

For a feed at 1080 by 1920, words and faces keep out of the top 250, the right 130, and the bottom 370 pixels.

## A program of your own over the study's

Take the study whole and give it another `main`. Nothing it draws has to be copied:

```cpp
// story.cpp, in the study's folder: takes WIDTH HEIGHT FIRST COUNT, writes packed RGB frames
#define main study_main
#include "main.cpp"          // the file of src/<unit>/ that holds main: studio.cpp or run.cpp in others
#undef main
#include <initializer_list>

// The value at second t of a track of {second, value} marks. It runs through a mark without stopping, and rests where
// two marks in a row have the same value or the track turns round.
float key(float t, std::initializer_list<std::pair<float, float>> marks) {
    auto m = marks.begin();
    int last = int(marks.size()) - 1, i = 0;
    if (last < 1 || t <= m[0].first) return m[0].second;
    if (t >= m[last].first) return m[last].second;
    while (t > m[i + 1].first) i++;
    auto pace = [&](int k) { return (m[k + 1].second - m[k].second) / (m[k + 1].first - m[k].first); };
    auto through = [&](int k) {
        if (k == 0 || k == last) return pace(k ? k - 1 : 0);
        float before = pace(k - 1), after = pace(k);
        return before * after <= 0 ? 0.f : 2 * before * after / (before + after);
    };
    float span = m[i + 1].first - m[i].first, u = (t - m[i].first) / span, v = 1 - u;
    return v * v * (1 + 2 * u) * m[i].second + u * u * (3 - 2 * u) * m[i + 1].second
         + span * u * v * (v * through(i) - u * through(i + 1));
}

int main(int argc, char** argv) {
    if (argc != 5) return 2;
    int width = atoi(argv[1]), height = atoi(argv[2]), first = atoi(argv[3]), count = atoi(argv[4]);
    Night street(width, height);
    for (int i = first; i < first + count; i++) {
        float t = i / 24.f;                                    // the film's clock, as long as you like
        street.expose(int(key(t, {{0, 20}, {3, 70}, {5, 76}, {8, 143}})));    // the study's frame at that second
    }
}
```

The names of the study's own class and calls are in its `main`. As it stands this makes the tram
come, wait at the light, and go: a new story from the old acting. To act something new, give the study's
draw function your `t` and write the subject as a function of it.

- **Everything is a function of `t`.** Frames are drawn out of order on several cores, so nothing may
  remember the last frame. Seed what is random by the thing's number, never by the frame.
- **Before the camera travels, look for what was worked out once for where it stood.** 503 finds its wet road in
  `buildAsphalt` for a camera at `x = z = 0`: move the eye and the road stays behind. Work it out again for
  each frame, or keep the camera and move the subject.
- **Something you can see through blends only with what is drawn already**, and hides what is drawn after. 503 lays its
  road after everything else, so a clear wave over it came out as a dark blob: draw such a thing after the ground.
- **A `tube` or a `loft` can be open at its ends** (style 4's are): close what shows with a ball.
- **Change a copy.** `cp -r src/126 src/tall` before editing a header, and build with `-I src/tall`.

## The story, before the code

Write the beats as a table of seconds, then turn each row into marks. The right column is what a reviewer sent vertical films back for:

| Second | It needs | What went wrong without it |
|---|---|---|
| 0 to 1 | the actor already moving, large and lit | a slow camera over a still set; an actor small and far away |
| every 2 to 3 | one new thing a viewer could name | five seconds in which only windows went dark |
| two thirds in | the turn: what they did not expect | one place for twelve seconds, unchanged |
| the last 2 | a hold on the result, still moving | a cut on the action |

- **Keep its face in the picture while it waits or decides.** A viewer follows the wait in the eyes: a look up, a blink, a tilt of the head. In
  a blind comparison the robot that faced us through a red light was clearly preferred to one that waited with its back to us. Then
  check that what it looks at still faces it, too.
- **One actor, five shapes or so, one bright color nothing else has.** It has to read as itself on a sheet 216
  pixels wide. Eyes and a tilt of the head act more than legs do.
- **Give the actor its own light.** In a dark look add a third of its own color to its shading, and
  a lamp near it; otherwise it is the darkest thing in the frame.
- **What is seen high and near has its reflection below the frame.** Move it, or paint its light into the wet ground by hand.
- **Signs made of words** come with some studies (503's neon): redraw them as shapes where the film has no lettering.
- **It touches the ground**: its shadow, its reflection, and its light move with it. In a mirror look draw it in both
  the picture and the reflection.
- **Weight**: ease into a stop, dip after it, and wait two or three frames before it reacts.

## Draw it

```python
"""Draw a study's program, or a story of your own, at any size: python3 draw.py FILM.mp4 WIDTH HEIGHT FIRST COUNT -- PROGRAM [TAKE]"""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

film, *numbers = sys.argv[1:sys.argv.index("--")]
program = [os.path.abspath(sys.argv[sys.argv.index("--") + 1]), *sys.argv[sys.argv.index("--") + 2:]]
width, height, first, count = map(int, numbers)
RUN = max(1, min(12, count // os.cpu_count()))
CODE = ("-vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709 "
        "-c:v libx264 -threads 1 -preset fast -crf 17 -g 24").split()
raw = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-framerate", "24", "-i", "-"]
with tempfile.TemporaryDirectory() as folder:
    def part(start):
        frames, path = min(RUN, first + count - start), f"{folder}/{start:05d}.mp4"
        draw = subprocess.Popen([*program, str(width), str(height), str(start), str(frames)], cwd=os.path.dirname(program[0]), stdout=subprocess.PIPE)
        subprocess.run([*raw, *CODE, path], stdin=draw.stdout, check=True)
        if draw.wait():
            sys.exit(f"The program failed at frame {start}.")
        return path
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        parts = list(pool.map(part, range(first, first + count, RUN)))
    with open(f"{folder}/parts.txt", "w") as names:
        names.writelines(f"file '{path}'\n" for path in parts)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{folder}/parts.txt", "-c", "copy", film], check=True)
cover = film[:-4] + ".jpg"                     # the middle frame; name a better one with -ss
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(count / 48), "-i", film, "-frames:v", "1", "-q:v", "2", cover], check=True)
ten = "+".join(f"eq(n,{i * (count - 1) // 9})" for i in range(10))           # ten moments, the first and the last frame among them
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", film, "-vf", f"select='{ten}',scale=216:-2,tile=5x2", "-frames:v", "1", "-fps_mode", "vfr", film[:-4] + "-sheet.jpg"], check=True)
opening = subprocess.run(["ffmpeg", "-v", "error", "-i", film, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
if sum(opening) / len(opening) < 24:
    sys.exit(f"{film} opens at {sum(opening) / len(opening):.0f} of 255, near black: light its first frame.")
```

From the study's folder, in this order:

```text
cp -r src/126 src/tall                                             the copy whose headers you change
clang++ -O3 -std=c++20 -I src/tall story.cpp -o src/tall/story
python3 draw.py story.mp4 288 512 0 192 -- src/tall/story          the whole film, small, and story-sheet.jpg
python3 draw.py film.mp4 1088 1920 0 192 -- src/tall/story         the film (some studies want a width in 32s)
bash src/126/build.sh                                              the study itself, if you want it vertical:
python3 draw.py study.mp4 288 512 0 144 -- src/126/render c        its take is the letter
```

The small film first, always: 192 frames took 12 seconds on 4 cores for the wet street, where one frame at 1088 by 1920 takes about 8
seconds of a core. Read its sheet for the beats before anything is made larger: can you tell the story from ten small pictures? At four cores that is
over six minutes for the full size, so run it as a job (`selkies-modal-job start film -- python3 draw.py ...`). `draw.py` takes every core, and puts no limit on the file's size.

Where a frame is slow, first look for what is drawn again and again though it stands still: laying the still street's mist once, fewer
shutter passes, and `-march=native -ffast-math` at the build (on the machine that draws) took one film's frame from about 8 seconds to about 1.5.
Compare a still before and after. The edit makes the film
exactly 1080 wide: `cutroom edit NAME size 1080x1920`, then `cutroom edit NAME set 1 --fill`.
