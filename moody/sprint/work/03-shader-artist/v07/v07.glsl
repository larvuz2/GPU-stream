// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// V07: a flight down a hexagonal neon tunnel that is the track laid out in space. Depth is time: the camera
// reaches depth SPEED * t at second t, so a gate stands where each kick will sound and each cell of wall is
// one sixteenth note of the track's bass, middle, and high levels. What is ahead is what comes next.
#include "track.glsl"

const float SPEED = 7.0;
const float BEAT = 0.46875;
const float STEP = BEAT / 4.0;
const int GATES = 16;
const int SAMPLES = 6;
const float SHUTTER = 0.5 / 30.0;
const float TAU = 6.2831853;

bool kickAt(int k) { return k < 48 || k >= 56; }

vec3 band(int cell) {
    uint v = LEVELS[cell & 255];
    return vec3(float(v & 255u), float((v >> 8) & 255u), float((v >> 16) & 255u)) / 255.0;
}

// The two colors of the passage that sounds at second `s`: cyan and violet for the opening, magenta and cyan
// for the body, two blues while the drums are away, and lime and cyan when they return.
vec3 pick(float s, vec3 opening, vec3 body, vec3 gap, vec3 back) {
    vec3 c = mix(opening, body, smoothstep(7.3, 7.7, s));
    c = mix(c, gap, smoothstep(22.3, 22.6, s));
    return mix(c, back, smoothstep(26.1, 26.3, s));
}

vec3 tint(float s) {
    return pick(s, vec3(0.0, 0.55, 1.0), vec3(1.0, 0.0, 0.32), vec3(0.08, 0.05, 1.0), vec3(0.35, 1.0, 0.0));
}

vec3 second(float s) {
    return pick(s, vec3(0.42, 0.04, 1.0), vec3(0.0, 0.62, 1.0), vec3(0.0, 0.22, 0.75), vec3(0.0, 0.72, 0.85));
}

float hexOf(vec2 p) {
    p = abs(p);
    return max(p.y, dot(p, vec2(0.8660254, 0.5)));
}

vec3 scene(vec2 uv, float t) {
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
    vec3 p = vec3(eye, cz) + rd * wall;
    float a = -1.5707963 + float(face) * 1.0471976;
    float across = dot(p.xy, vec2(-sin(a), cos(a))) / 0.57735;
    float depth = p.z - cz;
    float when = p.z / SPEED;
    int cell = int(floor(when / STEP));
    float f = fract(when / STEP);
    vec3 lv = band(cell);
    // Face 0 is the floor (bass), 3 the ceiling (highs), the four sides the middle.
    float level = face == 0 ? lv.x : face == 3 ? lv.z : lv.y;
    float soft = 0.012 + depth * 0.004;
    float span = smoothstep(level * 0.92 + soft, level * 0.92 - soft, abs(across));
    float slot = smoothstep(0.10 - soft, 0.10 + soft, f) * smoothstep(0.84 + soft, 0.84 - soft, f);
    float lane = abs(fract(across * 3.5) - 0.5);
    float bar = smoothstep(0.08 - soft * 2.0, 0.10 + soft * 2.0, lane);
    float core = exp(-pow((lane - 0.5) * 5.0, 2.0));
    vec3 hue = tint(when);
    vec3 alt = face == 0 ? hue : face == 3 ? mix(second(when), vec3(1.0), 0.35) : second(when);
    vec3 col = vec3(0.002, 0.001, 0.006) + hue * 0.004;
    // Every cell shows its frame, lit or not, so the wall reads as a wall between the notes.
    float rim = exp(-min(abs(f - 0.10), abs(f - 0.84)) / (0.012 + depth * 0.002));
    col += hue * rim * 0.07 * step(abs(across), 0.93);
    col += alt * span * slot * bar * (0.10 + 0.55 * level + 1.4 * core * level) * (0.35 + 1.1 * f * f);
    col += alt * span * rim * bar * 0.9 * level;
    float seam = 1.0 - abs(across);
    col += (hue * (exp(-seam * 46.0) * 1.5 + exp(-seam * 7.0) * 0.07) + vec3(exp(-seam * 160.0)) * 0.6) * (0.55 + 0.9 * punch);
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
        float wide = 1.0 / (thin + 0.0022 * d);
        float ring = exp(-abs(h - 0.84) * wide) + 0.22 * exp(-abs(h - 0.84) * 11.0);
        // Claps fall on the second and fourth beats from bar five on: those gates carry a second frame.
        if (k >= 16 && (k & 1) == 1) {
            ring += 0.6 * exp(-abs(hexOf(q.yx) - 0.62) * wide);
        }
        vec3 gate = mix(tint(sk), vec3(1.0), (k & 3) == 0 ? 0.35 : 0.03);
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
    col += tint(t) * 0.5 * exp(-14.0 * abs(t - 26.25)) * step(26.25, t);
    return col;
}

void mainImage(out vec4 o, in vec2 fc) {
    float j = interleavedGradientNoise(fc, iFrame);
    vec3 col = vec3(0.0);
    for (int i = 0; i < SAMPLES; i++) {
        float u = (float(i) + j) / float(SAMPLES);
        vec2 jitter = vec2(fract(u * 2.618 + j), fract(u * 3.732 + j)) - 0.5;
        vec2 uv = (2.0 * (fc + jitter) - iResolution.xy) / iResolution.x;
        col += scene(uv - vec2(-0.04, 0.05), max(iTime + SHUTTER * (u - 0.5), 0.0));
    }
    col /= float(SAMPLES);
    o = vec4(linearToSrgb(1.0 - exp(-col * 1.5)) + ditherTPDF(fc, iFrame), 1.0);
}
