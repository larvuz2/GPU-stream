// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// V07: a flight down a hexagonal neon tunnel that is the track laid out in space. Depth is time: the camera
// reaches depth SPEED * t at second t, so a gate stands where each kick will sound and each cell of wall is
// one sixteenth note of the track's bass, middle, and high levels. What is ahead is what comes next. From bar
// seven to bar eleven the walls open into a hall. Nothing is jittered: cells, lanes, seams, and rings are
// each averaged over their pixel and the shutter in closed form, so a paused frame has no grain.
#include "track.glsl"

const float SPEED = 7.0;
const float BEAT = 0.46875;
const float STEP = BEAT / 4.0;
const int GATES = 16;
const float SHUTTER = 0.5 / 30.0;
const float HALL = 2.5;
const float OPENS = 11.25 * SPEED;
const float CLOSES = 18.75 * SPEED;
const float TAU = 6.2831853;

bool kickAt(int k) { return k < 48 || k >= 56; }

vec3 band(int cell) {
    uint v = LEVELS[cell & 255];
    return vec3(float(v & 255u), float((v >> 8) & 255u), float((v >> 16) & 255u)) / 255.0;
}

// The two colors of the passage that sounds at second `s`: cyan and violet for the opening, magenta and cyan
// for the body, orange and gold in the hall, two blues while the drums are away, and lime and cyan when they return.
vec3 pick(float s, vec3 opening, vec3 body, vec3 hall, vec3 gap, vec3 back) {
    vec3 c = mix(opening, body, smoothstep(7.3, 7.7, s));
    c = mix(c, gap, smoothstep(22.3, 22.6, s));
    if (s > 11.25 && s < 18.75) c = hall;
    return mix(c, back, smoothstep(26.1, 26.3, s));
}

vec3 tint(float s) {
    return pick(s, vec3(0.0, 0.55, 1.0), vec3(1.0, 0.0, 0.32), vec3(1.0, 0.24, 0.0), vec3(0.08, 0.05, 1.0), vec3(0.35, 1.0, 0.0));
}

vec3 second(float s) {
    return pick(s, vec3(0.42, 0.04, 1.0), vec3(0.0, 0.62, 1.0), vec3(1.0, 0.6, 0.02), vec3(0.0, 0.22, 0.75), vec3(0.0, 0.72, 0.85));
}

float hexOf(vec2 p) {
    p = abs(p);
    return max(p.y, dot(p, vec2(0.8660254, 0.5)));
}

// The share of a window `w` wide around `x` that lies in [a, b] of every unit: a box pattern, antialiased.
float upTo(float x, float a, float b) { return floor(x) * (b - a) + clamp(fract(x) - a, 0.0, b - a); }
float cover(float x, float a, float b, float w) { return (upTo(x + 0.5 * w, a, b) - upTo(x - 0.5 * w, a, b)) / w; }

vec3 scene(vec2 uv, float t, float px) {
    float beat = t / BEAT;
    int last = int(floor(beat));
    while (last > 0 && !kickAt(last)) last--;
    float punch = exp(-9.0 * max(t - float(last) * BEAT, 0.0));
    float cz = SPEED * t;

    float roll = 0.5 * sin(t * TAU / 15.0) + 1.0472 * smoothstep(24.375, 26.25, t);
    float c = cos(roll), s = sin(roll);
    vec2 eye = vec2(0.13 * sin(t * 1.3), 0.09 * cos(t * 0.9) - 0.04);
    vec3 rd = normalize(vec3(mat2(c, s, -s, c) * uv, 1.12 - 0.09 * punch));

    float wall = 1e4;
    int face = 0;
    for (int i = 0; i < 6; i++) {
        float a = -1.5707963 + float(i) * 1.0471976;
        vec2 n = vec2(cos(a), sin(a));
        float toward = dot(rd.xy, n);
        if (toward > 1e-4) {
            float d = (1.0 - dot(eye, n)) / toward;
            if (d < wall) { wall = d; face = i; }
        }
    }
    // The hall is the same hexagon, HALL times as wide, between two depths; its far end is a wall with the
    // tunnel's mouth in it.
    float radius = 1.0;
    bool cap = false;
    float zn = cz + rd.z * wall;
    bool inside = cz > OPENS && cz < CLOSES;
    if (inside || (cz <= OPENS && zn > OPENS)) {
        float far = 1e4;
        int side = 0;
        for (int i = 0; i < 6; i++) {
            float a = -1.5707963 + float(i) * 1.0471976;
            vec2 n = vec2(cos(a), sin(a));
            float toward = dot(rd.xy, n);
            if (toward > 1e-4) {
                float d = (HALL - dot(eye, n)) / toward;
                if (d < far) { far = d; side = i; }
            }
        }
        float end = (CLOSES - cz) / rd.z;
        if (far < end) {
            wall = far; face = side; radius = HALL;
        } else if (hexOf(eye + rd.xy * end) > 1.0) {
            wall = end; cap = true;
        }
    }
    vec3 p = vec3(eye, cz) + rd * wall;
    float a = -1.5707963 + float(face) * 1.0471976;
    float across = dot(p.xy, vec2(-sin(a), cos(a))) / (0.57735 * radius);
    float depth = p.z - cz;
    float when = p.z / SPEED;
    int cell = int(floor(when / STEP));
    float f = fract(when / STEP);
    vec3 lv = band(cell);
    // Face 0 is the floor (bass), 3 the ceiling (highs), the four sides the middle.
    float level = face == 0 ? lv.x : face == 3 ? lv.z : lv.y;
    float fz = depth * px / max(length(rd.xy) / rd.z * 1.12, 0.02) / (SPEED * STEP) + SHUTTER / STEP;
    float fa = depth * px / (1.12 * 0.57735 * radius);
    float soft = 0.006 + fa;
    float span = smoothstep(level * 0.92 + soft, level * 0.92 - soft, abs(across));
    float slot = cover(f, 0.10, 0.84, fz);
    float lanes = radius > 1.0 ? 2.0 : 3.5;
    float x = across * lanes;
    float bar = cover(x, 0.59, 1.41, max(lanes * fa, 0.02));
    float core = mix(exp(-pow((abs(fract(x) - 0.5) - 0.5) * 5.0, 2.0)), 0.35, clamp(2.0 * lanes * fa, 0.0, 1.0));
    vec3 hue = tint(when);
    vec3 alt = face == 0 ? hue : face == 3 ? mix(second(when), vec3(1.0), 0.35) : second(when);
    vec3 col = vec3(0.002, 0.001, 0.006) + hue * 0.004;
    // Every cell shows its frame, lit or not, so the wall reads as a wall between the notes.
    float thick = 0.012 + depth * 0.002;
    float edge = thick + 0.7 * fz;
    float rim = (exp(-abs(f - 0.10) / edge) + exp(-abs(f - 0.84) / edge)) * thick / edge;
    float ramp = mix(f * f, 0.45, clamp(fz, 0.0, 1.0));
    col += hue * rim * 0.07 * step(abs(across), 0.93);
    col += alt * span * slot * bar * (0.10 + 0.55 * level + 1.4 * core * level) * (0.35 + 1.1 * ramp);
    col += alt * span * rim * bar * 0.9 * level;
    float seam = 1.0 - abs(across);
    float fine = 1.0 / (1.0 / 160.0 + fa);
    col += (hue * (exp(-seam * min(fine, 46.0)) * 1.5 + exp(-seam * 7.0) * 0.07) + vec3(exp(-seam * fine)) * 0.6 * fine / 160.0) * (0.55 + 0.9 * punch);
    if (radius > 1.0) {
        // A rib stands on every beat, so the hall has a size the eye can count.
        float beats = p.z / (SPEED * BEAT);
        float rib = abs(fract(beats + 0.5) - 0.5) * SPEED * BEAT;
        float wide = 0.05 + 0.5 * fz * SPEED * STEP;
        col = col * 1.5 + hue * exp(-rib / wide) * (0.05 / wide) * (0.9 + punch) * exp(-depth * 0.04);
    }
    // The lip where the hall begins.
    col += vec3(1.0, 0.75, 0.45) * exp(-abs(p.z - OPENS) * 5.0) * exp(-depth * 0.03);
    if (cap) {
        // The end of the hall: dark, with the mouth of the tunnel drawn in the passage's light.
        float h = hexOf(p.xy);
        col = hue * (0.012 + 1.6 * exp(-(h - 1.0) * 22.0) + 0.5 * exp(-abs(h - HALL) * 30.0));
    }
    col *= exp(-depth * 0.055);

    int first = int(ceil(cz / (SPEED * BEAT)));
    for (int i = 0; i < GATES; i++) {
        int k = first + i;
        if (!kickAt(k)) continue;
        float sk = float(k) * BEAT;
        float d = (SPEED * sk - cz) / rd.z;
        if (d <= 0.0 || d > wall) continue;
        vec2 q = eye + rd.xy * d;
        bool drop = k == 56;
        float h = hexOf(q);
        float thin = drop ? 0.030 : 0.012;
        thin += 0.0022 * d;
        float blurred = thin + 0.3 * h * SPEED * SHUTTER / max(d, 0.5) + 0.6 * d * px;
        float wide = 1.0 / blurred;
        float ring = exp(-abs(h - 0.84) * wide) * sqrt(thin * wide) + 0.22 * exp(-abs(h - 0.84) * 11.0);
        // Claps fall on the second and fourth beats from bar five on: those gates carry a second frame.
        if (k >= 16 && (k & 1) == 1) {
            ring += 0.6 * exp(-abs(hexOf(q.yx) - 0.62) * wide);
        }
        vec3 gate = mix(tint(sk), vec3(1.0), drop ? 0.85 : (k & 3) == 0 ? 0.35 : 0.03);
        gate += vec3(0.6) * exp(-abs(h - 0.84) * wide * 3.0);
        col += gate * ring * (drop ? 4.0 : 1.5) * exp(-d * 0.045) * smoothstep(0.0, 0.5, d);
    }

    float axis = length(rd.xy);
    float ahead = t + 4.0;
    col += tint(ahead) * (0.05 / (1.0 + 130.0 * axis * axis)) * (1.0 + 2.0 * punch);
    // Past the gap the return of the drums burns as a point at the end of the road.
    float far = (SPEED * 26.25 - cz) / SPEED;
    if (far > 0.0 && t > 19.0) {
        col += vec3(0.6, 1.0, 0.25) * (0.0016 / (axis * axis + 0.0012)) * smoothstep(19.0, 22.5, t) * smoothstep(0.0, 1.0, far);
    }
    return col;
}

void mainImage(out vec4 o, in vec2 fc) {
    // Four samples on a turned grid, the same in every frame.
    vec2 grid[4] = vec2[4](vec2(-0.375, -0.125), vec2(0.125, -0.375), vec2(0.375, 0.125), vec2(-0.125, 0.375));
    float px = 2.0 / iResolution.x;
    vec3 col = vec3(0.0);
    for (int i = 0; i < 4; i++) {
        vec2 uv = (2.0 * (fc + grid[i]) - iResolution.xy) / iResolution.x;
        col += scene(uv - vec2(-0.04, 0.05), iTime, px);
    }
    col /= 4.0;
    o = vec4(linearToSrgb(1.0 - exp(-col * 1.5)) + ditherTPDF(fc, iFrame), 1.0);
}
