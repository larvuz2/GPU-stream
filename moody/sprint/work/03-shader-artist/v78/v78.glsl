// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V78: two drops race down a car window while a child behind the glass points at the small one. The drops
// are read from the tables `sim.py` computes; the child and the car are flat distance fields with a soft
// edge, seen soft through the misted glass and sharp, upside down, inside every drop. Lengths are pixels of
// a 1080x1920 frame, y down.
#include "table.glsl"

const int OURS = 0;
const int FAT = SAMPLES;
const int NEIGHBOR = 2 * SAMPLES;

vec3 at(int drop, float t)
{
    float f = clamp(t * 10.0, 0.0, float(SAMPLES - 1));
    int i = min(int(f), SAMPLES - 2);
    return mix(PATH[drop + i], PATH[drop + i + 1], f - float(i));
}

float smin(float a, float b, float k)
{
    float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
    return mix(b, a, h) - k * h * (1.0 - h);
}

float ell(vec2 p, vec2 c, vec2 r)
{
    vec2 q = p - c;
    float k0 = length(q / r);
    float k1 = length(q / (r * r));
    return k0 * (k0 - 1.0) / max(k1, 1e-5);
}

float seg(vec2 p, vec2 a, vec2 b)
{
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0));
}

void paint(inout vec3 col, vec3 ink, float d, float soft)
{
    col = mix(col, ink, 1.0 - smoothstep(-soft, soft, d));
}

float hash(vec2 p)
{
    return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453);
}

// The child and the inside of the car at p, their edges `soft` pixels wide.
vec3 inside(vec2 p, float t, float soft)
{
    vec3 col = mix(vec3(0.10, 0.12, 0.24), vec3(0.30, 0.16, 0.14), smoothstep(100.0, 1400.0, p.y));
    // The far window and the lamps passing beyond it.
    paint(col, vec3(0.16, 0.24, 0.42), ell(p, vec2(540.0, 330.0), vec2(620.0, 270.0)), 30.0 + soft);
    for (int i = 0; i < 9; i++) {
        float fi = float(i);
        vec2 c = vec2(mod(hash(vec2(fi, 1.0)) * 1400.0 + t * (26.0 + 9.0 * fi), 1400.0) - 160.0, 150.0 + 320.0 * hash(vec2(fi, 2.0)));
        vec3 lamp = i % 3 == 0 ? vec3(1.0, 0.45, 0.25) : (i % 3 == 1 ? vec3(1.0, 0.82, 0.45) : vec3(0.55, 0.75, 1.0));
        col += lamp * 0.55 * (1.0 - smoothstep(20.0, 52.0 + soft, length(p - c)));
    }
    paint(col, vec3(0.28, 0.12, 0.16), ell(p, vec2(150.0, 1180.0), vec2(330.0, 660.0)), soft);

    float won = smoothstep(15.0, 15.35, t);
    float gasp = smoothstep(2.6, 2.75, t) * (1.0 - smoothstep(3.5, 3.9, t));
    float worry = smoothstep(4.4, 5.2, t) * (1.0 - smoothstep(10.4, 10.9, t));
    float hope = smoothstep(12.0, 12.6, t);
    vec3 ours = at(OURS, t);
    float hop = won * abs(sin((t - 15.0) * 7.0)) * 26.0 * exp(-0.5 * max(t - 15.0, 0.0));
    vec2 head = vec2(315.0 + 0.06 * (ours.x - 665.0), 600.0 + 0.2 * (ours.y - 560.0) - hop);
    vec2 q = p - head;

    // Coat, neck, hair behind.
    paint(col, vec3(0.93, 0.66, 0.12), ell(p, head + vec2(10.0, 640.0), vec2(350.0, 390.0)), soft);
    paint(col, vec3(0.80, 0.52, 0.10), seg(p, head + vec2(10.0, 330.0), head + vec2(10.0, 620.0)) - 8.0, soft);
    paint(col, vec3(0.20, 0.09, 0.07), ell(q, vec2(0.0, -30.0), vec2(285.0, 295.0)), soft);
    paint(col, vec3(0.90, 0.60, 0.47), ell(q, vec2(-238.0, 45.0), vec2(48.0, 64.0)), soft);
    paint(col, vec3(0.90, 0.60, 0.47), ell(q, vec2(238.0, 45.0), vec2(48.0, 64.0)), soft);
    paint(col, vec3(0.97, 0.72, 0.57), ell(q, vec2(0.0, 30.0), vec2(235.0, 250.0)), soft);
    // Fringe.
    float fringe = max(ell(q, vec2(0.0, -30.0), vec2(262.0, 272.0)), q.y + 105.0 - 34.0 * sin(q.x * 0.028) - 0.10 * q.x);
    paint(col, vec3(0.24, 0.11, 0.08), fringe, soft);
    for (int s = -1; s <= 1; s += 2) {
        float fs = float(s);
        paint(col, vec3(0.98, 0.50, 0.45) * 1.0, ell(q, vec2(148.0 * fs, 105.0), vec2(52.0, 34.0)), 24.0 + soft);
        vec2 eye = vec2(94.0 * fs, 12.0);
        vec2 look = normalize(ours.xy - (head + eye)) * 17.0;
        float wide = 1.0 + 0.22 * gasp + 0.12 * hope;
        float blink = 1.0 - 0.9 * max(0.0, 1.0 - abs(mod(t + 0.9, 4.3) - 0.1) * 12.0);
        if (won < 0.5) {
            paint(col, vec3(0.99, 0.96, 0.93), ell(q, eye, vec2(58.0, 66.0 * wide * blink)), soft);
            float iris = max(length(q - eye - look) - 36.0, ell(q, eye, vec2(58.0, 66.0 * wide * blink)));
            paint(col, vec3(0.17, 0.09, 0.08), iris, soft);
            paint(col, vec3(1.0), length(q - eye - look - vec2(-13.0, -14.0)) - 11.0 * blink, soft);
        } else {
            paint(col, vec3(0.20, 0.09, 0.07), max(abs(length(q - eye - vec2(0.0, 26.0)) - 46.0) - 10.0, q.y - eye.y - 4.0), soft);
        }
        vec2 brow = eye + vec2(0.0, -98.0 - 20.0 * gasp);
        float tilt = -20.0 * worry * fs + 26.0 * gasp * fs;
        paint(col, vec3(0.20, 0.09, 0.07), seg(q, brow + vec2(-46.0, -tilt), brow + vec2(46.0, tilt)) - 10.0, soft);
    }
    paint(col, vec3(0.90, 0.58, 0.46), ell(q, vec2(0.0, 92.0), vec2(24.0, 18.0)), soft);
    vec2 m = vec2(0.0, 165.0);
    if (won > 0.0) {
        paint(col, vec3(0.42, 0.08, 0.10), max(ell(q, m - vec2(0.0, 14.0), vec2(100.0, 82.0) * won), m.y - 14.0 - q.y), soft);
    } else if (gasp > 0.05) {
        paint(col, vec3(0.42, 0.08, 0.10), ell(q, m + vec2(0.0, 10.0), vec2(34.0, 46.0) * gasp), soft);
    } else {
        float curve = mix(0.0042, -0.0030, worry) + 0.002 * hope;
        float mouth = seg(vec2(q.x, q.y - m.y + curve * (q.x * q.x - 1800.0)), vec2(-52.0, 0.0), vec2(52.0, 0.0)) - 9.0;
        paint(col, vec3(0.55, 0.16, 0.16), mouth, soft);
    }

    // The arm, and a finger on the glass beside the road of the drop it is rooting for, from the side and never
    // higher than the chin; both fists up when it wins.
    vec2 tip = vec2(ours.x - ours.z - 24.0, max(ours.y + 50.0, head.y + 370.0));
    vec2 shoulder = head + vec2(-230.0, 500.0);
    tip = mix(tip, head + vec2(-290.0, -30.0 + 40.0 * sin(t * 14.0) * exp(-(t - 15.0))), won);
    vec2 wrist = tip + mix(vec2(-165.0, 55.0), vec2(10.0, 120.0), won);
    paint(col, vec3(0.55, 0.33, 0.05), seg(p, shoulder, wrist) - 71.0, soft);
    paint(col, vec3(0.90, 0.60, 0.11), seg(p, shoulder, wrist) - 62.0, soft);
    float palm = length(p - wrist) - 58.0;
    float hand = smin(palm, seg(p, wrist, tip) - 25.0, 14.0);
    hand = smin(hand, seg(p, wrist + vec2(-8.0, -30.0), wrist + vec2(8.0, -76.0)) - 22.0, 10.0);
    paint(col, vec3(0.34, 0.11, 0.09), hand - 11.0, soft);
    paint(col, vec3(0.99, 0.75, 0.60), hand, soft);
    // The three fingers curled under the pointing one.
    for (int f = 0; f < 3; f++) {
        float k = float(f);
        vec2 knuckle = wrist + vec2(46.0 - 24.0 * k, 16.0 + 17.0 * k);
        float curl = seg(p, knuckle, knuckle + vec2(22.0, -4.0)) - 14.0;
        paint(col, vec3(0.34, 0.11, 0.09), curl - 6.0, soft);
        paint(col, vec3(0.95, 0.69, 0.55), curl, soft);
    }
    // The cuff of the sleeve.
    vec2 arm = normalize(wrist - shoulder);
    paint(col, vec3(0.78, 0.50, 0.09), seg(p, wrist - arm * 80.0, wrist - arm * 62.0) - 61.0, soft);
    // The other arm rests at the child's side until it goes up.
    {
        vec2 other = head + vec2(295.0, -170.0 - 40.0 * sin(t * 14.0) * exp(-(t - 15.0)));
        paint(col, vec3(0.86, 0.57, 0.10), seg(p, head + vec2(230.0, 500.0), mix(vec2(head.x + 300.0, 1500.0), other + vec2(0.0, 90.0), won)) - 62.0, soft);
        paint(col, vec3(0.99, 0.75, 0.60), length(p - mix(vec2(head.x + 300.0, 1500.0), other, won)) - 66.0, soft);
    }
    return col;
}

// The child as our drop shows it, upside down: only hair, face, and coat. `u` is the place in the drop, in radii.
vec3 little(vec2 u)
{
    vec2 q = -u;
    float soft = 0.05;
    vec3 col = mix(vec3(0.20, 0.28, 0.50), vec3(0.42, 0.55, 0.80), smoothstep(-1.0, 1.0, q.y));
    paint(col, vec3(0.98, 0.72, 0.14), ell(q, vec2(0.0, 0.86), vec2(0.74, 0.52)), soft);
    paint(col, vec3(0.24, 0.11, 0.08), ell(q, vec2(0.0, -0.08), vec2(0.50, 0.50)), soft);
    float face = ell(q, vec2(0.0, 0.02), vec2(0.40, 0.42));
    paint(col, vec3(0.99, 0.76, 0.61), max(face, -0.20 - q.y), soft);
    return col;
}

// One running drop: a circle that draws out a tail upward as it speeds up.
float runner(vec2 p, vec3 now, vec3 before)
{
    if (now.z < 1.0) return 1e4;
    float speed = clamp((now.y - before.y) * 0.02, 0.0, 1.0);
    vec2 q = p - now.xy;
    q.x *= 1.0 + 0.12 * smoothstep(0.0, 1.0, speed);
    float d = length(q * vec2(1.0, q.y < 0.0 ? 1.0 - 0.34 * speed : 1.06)) - now.z;
    return d + 2.5 * sin(atan(q.y, q.x) * 3.0 + now.z);
}

// How wet the glass is at p from a drop's run so far: the distance to its track, and the track's half width.
vec2 track(vec2 p, int drop, float t, float width)
{
    vec2 best = vec2(1e4, 0.0);
    if (p.x < 520.0 || p.x > 1080.0 || p.y < 480.0 || p.y > 1520.0) return best;
    int last = int(clamp(t * 10.0, 0.0, float(SAMPLES - 1)));
    for (int i = 0; i < last; i += 2) {
        vec3 a = PATH[drop + i], b = PATH[drop + min(i + 2, last)];
        if (p.y < a.y - 90.0 || p.y > b.y + 90.0) continue;
        if (a.z < 1.0 || b.z < 1.0) continue;
        float w = b.z * width;
        float d = seg(p, a.xy, b.xy);
        if (d - w < best.x - best.y) best = vec2(d, w);
    }
    vec3 a = PATH[drop + last - last % 2], b = at(drop, t);
    if (b.z >= 1.0) {
        float d = seg(p, a.xy, b.xy);
        if (d - b.z * width < best.x - best.y) best = vec2(d, b.z * width);
    }
    return best;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord)
{
    float t = iTime;
    vec2 s = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;

    // The camera opens on the race, goes close for the swallow, comes back, and leans in for the pass.
    vec3 ours = at(OURS, t);
    float close = smoothstep(1.4, 2.4, t) * (1.0 - smoothstep(3.4, 4.4, t));
    float lean = smoothstep(12.2, 13.6, t) * (1.0 - smoothstep(14.1, 14.8, t));
    float zoom = mix(1.14, 2.3, close) + 0.34 * lean;
    vec2 aim = mix(vec2(630.0, 960.0), ours.xy + vec2(-30.0, 30.0), close);
    aim = mix(aim, vec2(810.0, 1080.0), lean);
    vec2 p = aim + (s - vec2(540.0, 960.0)) / zoom;
    float px = 1080.0 / iResolution.x / zoom;

    // Misted glass over the inside of the car.
    vec2 tf = track(p, FAT, t, 0.52);
    vec2 to = track(p, OURS, t, 0.36);
    float wob = 3.0 * sin(p.y * 0.07) + 2.0 * sin(p.y * 0.19);
    float wet = max(1.0 - smoothstep(tf.y - 6.0, tf.y + 4.0, tf.x + wob), 1.0 - smoothstep(to.y - 5.0, to.y + 3.0, to.x + wob));
    vec3 col = inside(p, t, mix(13.0, 2.5, wet));
    float grain = hash(floor(p * 0.5));
    col = mix(col, vec3(0.44, 0.52, 0.66), (0.16 + 0.05 * grain) * (1.0 - wet));
    // A track is a clear road with a dark lip and a bright one.
    col = mix(col, col * 0.80 + vec3(0.05, 0.10, 0.20), 0.75 * wet);
    for (int k = 0; k < 2; k++) {
        vec2 w = k == 0 ? tf : to;
        float edge = w.x + wob - w.y;
        col *= 1.0 - 0.35 * exp(-abs(edge - 1.0) / 3.0);
        col += vec3(0.55, 0.70, 0.95) * 0.28 * exp(-abs(edge + 6.0) / 3.0);
    }

    // Small drops standing on the glass, wiped where something has run.
    float d = 1e4;
    float radius = 1.0;
    for (int layer = 0; layer < 2; layer++) {
        float cell = layer == 0 ? 165.0 : 71.0;
        vec2 id = floor(p / cell) + float(layer) * 17.0;
        float h = hash(id);
        if (h > (layer == 0 ? 0.62 : 0.70) && wet < 0.2) {
            vec2 c = (floor(p / cell) + 0.5 + 0.66 * (vec2(hash(id + 3.1), hash(id + 7.7)) - 0.5)) * cell;
            float r = cell * (0.04 + 0.11 * hash(id + 1.3) * hash(id + 2.9));
            float dd = length((p - c) * vec2(1.0, 0.92)) - r;
            if (dd < d) { d = dd; radius = r; }
        }
    }
    // Beads the fat one leaves behind it.
    for (int i = 46; i < 106; i += 6) {
        if (float(i) * 0.1 > t - 0.3) break;
        vec3 a = PATH[FAT + i];
        float r = 5.0 + 5.0 * hash(vec2(float(i), 4.0));
        float dd = length(p - a.xy - vec2(18.0 * (hash(vec2(float(i), 5.0)) - 0.5), -a.z * 0.7)) - r;
        if (dd < d) { d = dd; radius = r; }
    }
    vec3 oursWas = at(OURS, t - 0.15);
    vec3 nb = at(NEIGHBOR, t), nbWas = at(NEIGHBOR, t - 0.15);
    vec3 fat = at(FAT, t), fatWas = at(FAT, t - 0.15);
    // Ours trembles after the swallow.
    float after = max(t - 2.75, 0.0);
    vec3 shaken = vec3(ours.xy, ours.z * (1.0 + 0.12 * sin(after * 24.0) * exp(-4.0 * after) * step(2.75, t)));
    float a = runner(p, shaken, oursWas);
    float b = runner(p, nb, nbWas);
    float c = runner(p, fat, fatWas);
    float mine = smin(a, b, 30.0);
    if (mine < d) { d = mine; radius = max(ours.z, 40.0); }
    if (c < d) { d = c; radius = fat.z; }

    // The drop as a lens: what is behind it, upside down and sharp, a dark rim, and the sky's glint.
    if (d < px) {
        float e = 1.5;
        vec2 n;
        vec2 px1 = p + vec2(e, 0.0), py1 = p + vec2(0.0, e);
        float gx = min(smin(runner(px1, shaken, oursWas), runner(px1, nb, nbWas), 30.0), runner(px1, fat, fatWas));
        float gy = min(smin(runner(py1, shaken, oursWas), runner(py1, nb, nbWas), 30.0), runner(py1, fat, fatWas));
        float g0 = min(mine, c);
        if (g0 <= d + 0.01) {
            n = vec2(gx - g0, gy - g0) / e;
        } else {
            float cell = radius / 0.125;
            n = normalize(fract(p / cell) - 0.5 + 1e-4);
        }
        float depth = clamp(-d / radius, 0.0, 1.0);
        float slope = 1.0 - depth;
        vec3 lens = mine <= c && d >= mine - 0.01
            ? little((p - ours.xy) / max(ours.z, 1.0))
            : inside(p - n * (slope * radius * 4.2 + 14.0) + vec2(0.0, 40.0), t, 2.0) * 1.18 + 0.05;
        lens *= 1.0 - 0.70 * smoothstep(0.62, 1.0, slope);
        lens += vec3(0.75, 0.88, 1.0) * 0.55 * smoothstep(0.45, 0.85, slope) * smoothstep(0.3, 0.95, n.y);
        lens += vec3(1.0) * smoothstep(0.93, 0.99, dot(n, vec2(-0.55, -0.83))) * smoothstep(0.30, 0.45, slope) * (1.0 - smoothstep(0.62, 0.75, slope));
        col = mix(col, lens, (1.0 - smoothstep(-px, px, d)) * (min(mine, c) <= d + 0.01 ? 1.0 : 0.78));
    } else {
        col *= 1.0 - 0.22 * (1.0 - smoothstep(0.0, 0.22 * radius, d));
    }
    // Ours carries a warm ring, so the eye never loses it.
    float ring = abs(a - 11.0) - 3.2;
    col = mix(col, vec3(1.0, 0.84, 0.30), 0.9 * (1.0 - smoothstep(-px, px, ring)));

    // The rubber seal at the foot of the window, the finish, and the door under it.
    float seal = p.y - FINISH - 58.0;
    if (seal > -18.0) {
        col = mix(col, vec3(0.04, 0.045, 0.06), smoothstep(-18.0, -15.0, seal));
        col = mix(col, vec3(0.62, 0.10, 0.11) * (1.0 - 0.45 * smoothstep(60.0, 500.0, seal)), smoothstep(30.0, 33.0, seal));
        col += 0.22 * exp(-abs(seal - 4.0) / 5.0);
        vec2 cell = floor(p / 57.0);
        if (seal > 44.0 && hash(cell) > 0.55) {
            vec2 c = (cell + 0.3 + 0.4 * vec2(hash(cell + 2.0), hash(cell + 5.0))) * 57.0;
            float br = 3.0 + 8.0 * hash(cell + 8.0) * hash(cell + 4.0);
            vec2 q = p - c;
            col *= 1.0 - 0.30 * (1.0 - smoothstep(-px, px, length(q - vec2(2.0, 3.0)) - br));
            col += 0.45 * (1.0 - smoothstep(0.0, br * 0.5, length(q + vec2(br * 0.35))));
        }
        for (int i = 0; i < 16; i++) {
            float fi = float(i);
            float age = fract(t * 0.3 + hash(vec2(fi, 9.0)));
            col += 0.25 * exp(-length((p - vec2(68.0 * fi + 30.0, FINISH + 62.0)) * vec2(1.0, 2.6)) / 6.0) * (1.0 - age);
        }
    }
    // The splash at the line.
    float u = t - 14.95;
    if (u > 0.0 && u < 1.4) {
        for (int i = 0; i < 14; i++) {
            float fi = float(i);
            float ang = -3.14159 * (0.08 + 0.84 * fi / 13.0);
            vec2 v = vec2(cos(ang), sin(ang)) * (240.0 + 190.0 * hash(vec2(fi, 11.0)));
            vec2 c = vec2(900.0, FINISH + 30.0) + v * u + vec2(0.0, 420.0 * u * u);
            float dd = length(p - c) - 13.0 * (1.0 - u / 1.4);
            col = mix(col, vec3(1.0, 0.92, 0.62), 1.0 - smoothstep(-px, px, dd));
        }
    }
    // Rain still falling past, outside.
    vec2 rp = vec2(p.x + p.y * 0.12, p.y - t * 2300.0);
    vec2 rid = floor(rp / vec2(38.0, 420.0));
    if (hash(rid) > 0.82) col += 0.09 * (1.0 - smoothstep(0.8, 2.4, abs(mod(rp.x, 38.0) - 19.0))) * sin(3.14159 * fract(rp.y / 420.0));
    col *= 1.0 - 0.25 * smoothstep(0.55, 1.15, length((s - vec2(540.0, 900.0)) / vec2(760.0, 1180.0)));
    col += (hash(s + fract(t)) - 0.5) / 255.0;
    fragColor = vec4(col, 1.0);
}
