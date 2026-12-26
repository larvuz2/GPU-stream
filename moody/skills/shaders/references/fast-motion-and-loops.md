<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Fast motion, and loops of what drifts

Two recipes for a clip. Each shader below passes `shader_check` as it stands: start from it, and put your own picture in
its `scene` or its `density`.

## A shutter, for what moves fast

**When.** Something crosses a good part of its own size between two frames: a flight down a tunnel, objects racing past, a
fast turn, a burst on a beat. Drawn at one instant a frame, it jumps from place to place as hard cut-outs and seems to
flicker. A camera's shutter stays open for part of the frame, so what moves smears along its path and one frame leads into
the next.

**How.** Write the whole picture as `vec3 scene(vec2 uv, float t)`, in linear light, with everything that moves read from
`t` and never from `iTime`. Draw it at several moments across half a frame and average them:

```glsl
// A flight down a tunnel of lit bars that surges twice a second.
const float FPS = 30.0;            // the clip's own fps
const float SHUTTER = 0.5 / FPS;   // open for half of each frame
const int SHUTTER_SAMPLES = 12;

float distanceFlown(float t) {
    float beat = floor(t * 2.0), f = fract(t * 2.0);
    return 3.2 * (beat + 1.0 - pow(1.0 - f, 3.0)) + 2.0 * t;
}

vec3 scene(vec2 uv, float t) {
    float r = max(length(uv), 0.015);
    float lane = (atan(uv.y, uv.x + 1e-5) + 0.35 * sin(t * 0.9)) / 6.28318 * 14.0;
    float depth = 0.55 / r + distanceFlown(t);
    float lit = hash12(vec2(mod(floor(lane), 14.0), floor(depth)));
    float bar = (1.0 - smoothstep(0.06, 0.12, abs(fract(lane) - 0.5))) * (1.0 - smoothstep(0.32, 0.38, abs(fract(depth) - 0.5)));
    vec3 color = mix(vec3(0.02, 0.75, 1.0), vec3(1.0, 0.06, 0.45), step(0.6, lit));
    return color * bar * step(0.35, lit) * smoothstep(0.02, 0.45, r) * 1.8 + vec3(0.006, 0.004, 0.015);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (2.0 * fragCoord - iResolution.xy) / iResolution.y;
    float jitter = interleavedGradientNoise(floor(fragCoord), iFrame);
    vec3 light = vec3(0.0);
    for (int i = 0; i < SHUTTER_SAMPLES; i++) {
        light += scene(uv, iTime + SHUTTER * ((float(i) + jitter) / float(SHUTTER_SAMPLES) - 0.5));
    }
    light /= float(SHUTTER_SAMPLES);
    fragColor = vec4(linearToSrgb(tonemapAgX(light)) + ditherTPDF(fragCoord, iFrame), 1.0);
}
```

- **Average the light, then tonemap once.** This is not the rule for antialiasing, which tonemaps each sample: a shutter
  gathers light, and a bright bar should leave a bright streak.
- **The jitter** gives each pixel its own moments, so 8 to 12 samples read as a smear with fine grain and not as a row of
  copies. Too few samples show as dots or copies along the fastest edges: add samples. A line thinner than what it moves
  between two samples still shows as a hatch: soften its edges by that distance.
- **Set `FPS` to the render's `fps`.** A longer shutter turns the picture soft; a much shorter one brings the jumps back.
- **It costs up to a scene per sample.** Measured, a flat tunnel with 12 samples took 1.8 times as long as with one, and
  raymarched balls with 8 took about 5 times. Use it throughout on a flat scene. On a raymarched one, make that part of
  the piece a scene of its own in `scenes`, or shorten the clip, since a render that needs over 5 minutes is refused.
- **Leave it out** where nothing is fast, where a hard, crisp jump is the look, and in a shader whose motion lives in a
  feedback pass: its state exists only at whole steps.
- **In a loop,** the first frame also looks a little before zero, so wrap the time inside `scene`, not before it.

## Loop the noise, not the picture

**When.** A backdrop of smoke, ink, cloud, or liquid that drifts one way and has to loop. It has no whole turns to make,
and `loop: true` dissolves the finished picture into its opening: for that second two pictures lie over each other, and the
picture turns pale.

**How.** Mix the noise before it is colored. Read the field at `t` and at one loop earlier, move from the first to the
second over the whole loop, and keep the strength of the mix. At the end it is exactly the field the loop began with:

```glsl
// Ink folding upward through clear water, the same at 0 and at LOOP_SECONDS.
const float LOOP_SECONDS = 6.0;
const float FIELD_MEAN = 0.0;   // 0.0 for gradientNoise and fbm, which are centered; 0.5 for valueNoise

float density(vec2 p, float t) {
    vec2 q = p * 1.25 - vec2(0.0, 0.42 * t);
    vec2 bend = vec2(gradientNoise(vec3(q, t * 0.35)), gradientNoise(vec3(q + 7.3, t * 0.35)));
    return fbm(vec3(q + 1.1 * bend, t * 0.35), 5, 2.01, 0.5);
}

float loopedDensity(vec2 p, float time) {
    float t = mod(time, LOOP_SECONDS);
    float k = smoothstep(0.0, 1.0, t / LOOP_SECONDS);
    float now = density(p, t) - FIELD_MEAN, before = density(p, t - LOOP_SECONDS) - FIELD_MEAN;
    return FIELD_MEAN + ((1.0 - k) * now + k * before) / sqrt((1.0 - k) * (1.0 - k) + k * k);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (2.0 * fragCoord - iResolution.xy) / iResolution.y * 1.6;
    float d = loopedDensity(uv, iTime), e = 0.012;
    vec2 slope = vec2(loopedDensity(uv + vec2(e, 0.0), iTime) - d, loopedDensity(uv + vec2(0.0, e), iTime) - d) / e;
    float lit = clamp(0.5 + 0.13 * dot(slope, normalize(vec2(-0.6, 0.8))), 0.0, 1.0);
    vec3 ink = mix(vec3(0.02, 0.05, 0.16), vec3(0.06, 0.36, 0.62), lit);
    vec3 color = mix(vec3(0.86, 0.84, 0.79), ink, smoothstep(-0.16, 0.16, d));
    fragColor = vec4(linearToSrgb(color) + ditherTPDF(fragCoord, iFrame), 1.0);
}
```

Render it with `seconds` equal to `LOOP_SECONDS` and **without** `loop`, which would dissolve it a second time.

- **Mix the number, then color it once**: thresholds, light, and palette all read the mixed field, so the edges stay
  edges. Two mixed colors are the dissolve again.
- **Mind the mean.** A field that sits around 0.5 and is mixed with a `FIELD_MEAN` of 0.0 rises by up to 41 percent in the
  middle of the loop, so the picture brightens or fills in, then sinks back.
- **Let it travel.** The square root holds the strength of two fields that have nothing in common. A field that hardly moves
  during a loop is still like itself, and its contrast swells (by a third in one measured): give it at least a couple of its largest cells to travel, or a
  longer loop.
- **`smoothstep`, not a straight `k`**: the change then starts and ends at rest, and the speed does not jump at the join.
- **For smoke, keep this `density`** and light it from the difference between two places: folded `fbm` gives veils and wisps.
  `billowFbm` in its place gives hard lumps that look like rock.
- **Watch the brightness.** Different parts of the noise pass through the frame, so the whole picture can grow lighter and darker once a loop, which shows behind
  text. Compare the mean brightness of several frames; where it swings by more than a third, draw smaller folds, so that more
  of them even each other out: multiplying `uv` by 1, 1.6, 2.4, and 3.2 made the brightest frame 2.0, 1.7, 1.5, and 1.2 times the darkest. A constant added to `q` gives another
  part of the noise, but that is luck: six of them gave from 1.5 to 2.3.
- **It reads the noise twice.** On a heavy field, drop an octave before giving up the loop.
- **Not for this:** an object, a creature, a camera's path, or a plume that rises from a source. Give those whole turns, or
  `loop: true`.

Look at a frame from the middle of the loop beside the first one. Some contrast is still lost there: in two clips of ink the
weakest frame kept about four fifths of the opening's, where the dissolve kept about three fifths and seven tenths.
